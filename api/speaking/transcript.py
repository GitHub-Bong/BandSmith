"""
SRT parsing and speech statistics calculation.

This module provides functions to parse SRT (SubRip Subtitle) files and extract
transcript segments along with speech statistics such as word counts, fillers,
pauses, and speaking rate.
"""

import re
from typing import Dict, List

# Common filler words (case-insensitive matching)
# This list is not exhaustive and can be expanded based on observed patterns
FILLER_WORDS = ["um", "uh", "erm", "you know", "like", "well", "so", "actually", "basically"]


def parse_srt_timecode(timecode: str) -> float:
    """
    Parse SRT timecode (HH:MM:SS,mmm) to seconds (float).
    
    Args:
        timecode: Timecode string in format "HH:MM:SS,mmm" or "HH:MM:SS.mmm"
    
    Returns:
        Time in seconds as float
    
    Raises:
        ValueError: If timecode format is invalid
    """
    # Handle both comma and period as millisecond separator
    timecode = timecode.replace(',', '.')
    
    # Match HH:MM:SS.mmm format
    match = re.match(r'(\d{2}):(\d{2}):(\d{2})\.(\d{3})', timecode)
    if not match:
        raise ValueError(f"Invalid timecode format: {timecode}")
    
    hours, minutes, seconds, milliseconds = map(int, match.groups())
    total_seconds = hours * 3600 + minutes * 60 + seconds + milliseconds / 1000.0
    return total_seconds


def parse_srt_to_transcript_json(srt_text: str, pause_threshold: float = 1.0) -> Dict:
    """
    Parse SRT text into transcript JSON with segments and statistics.
    
    The output structure:
    {
        "segments": [
            { "index": int, "start": float, "end": float, "text": string },
            ...
        ],
        "full_transcript_raw": "string",
        "stats": {
            "duration_seconds": float,
            "word_count_total": int,
            "word_count_proper": int,
            "words_per_minute": float,
            "filler_count": int,
            "fillers_breakdown": { "<filler>": int, ... },
            "pause_longest_seconds": float,
            "pause_over_threshold_count": int
        }
    }
    
    Args:
        srt_text: Raw SRT file content as string
        pause_threshold: Minimum gap (in seconds) to count as a pause (default: 1.0)
    
    Returns:
        Dictionary with segments, full_transcript_raw, and stats
    """
    # Initialize empty structure
    result = {
        "segments": [],
        "full_transcript_raw": "",
        "stats": {
            "duration_seconds": 0.0,
            "word_count_total": 0,
            "word_count_proper": 0,
            "words_per_minute": 0.0,
            "filler_count": 0,
            "fillers_breakdown": {},
            "pause_longest_seconds": 0.0,
            "pause_over_threshold_count": 0
        }
    }
    
    if not srt_text or not srt_text.strip():
        return result
    
    # Parse SRT blocks
    # SRT format:
    # <index>
    # HH:MM:SS,mmm --> HH:MM:SS,mmm
    # text line 1
    # text line 2
    # (blank line)
    
    # Split by double newlines to get blocks
    blocks = re.split(r'\n\s*\n', srt_text.strip())
    
    segments = []
    all_text_parts = []
    
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        
        lines = [line.strip() for line in block.split('\n') if line.strip()]
        if len(lines) < 2:
            continue
        
        # First line should be index (optional, we'll use sequence number if missing)
        # Second line should be timecode
        timecode_line = None
        text_lines = []
        
        for i, line in enumerate(lines):
            # Check if line matches timecode pattern
            if re.match(r'\d{2}:\d{2}:\d{2}[,.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,.]\d{3}', line):
                timecode_line = line
                text_lines = lines[i+1:]
                break
        
        if not timecode_line:
            continue
        
        # Parse timecodes
        timecode_match = re.match(
            r'(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})',
            timecode_line
        )
        if not timecode_match:
            continue
        
        try:
            start_time = parse_srt_timecode(timecode_match.group(1))
            end_time = parse_srt_timecode(timecode_match.group(2))
        except ValueError:
            continue
        
        # Combine text lines
        segment_text = ' '.join(text_lines)
        if not segment_text:
            continue
        
        segments.append({
            "index": len(segments) + 1,
            "start": start_time,
            "end": end_time,
            "text": segment_text
        })
        
        all_text_parts.append(segment_text)
    
    # If no valid segments found, return empty structure
    if not segments:
        return result
    
    # Build full transcript
    full_transcript_raw = ' '.join(all_text_parts)
    
    # Calculate statistics
    stats = calculate_speech_stats(segments, full_transcript_raw, pause_threshold)
    
    result["segments"] = segments
    result["full_transcript_raw"] = full_transcript_raw
    result["stats"] = stats
    
    return result


def calculate_speech_stats(segments: List[Dict], full_transcript_raw: str, pause_threshold: float) -> Dict:
    """
    Calculate speech statistics from segments and transcript.
    
    Statistics calculated:
    - duration_seconds: Total speaking duration (last segment end - first segment start)
    - word_count_total: Total number of words (tokens) in the transcript
    - word_count_proper: Number of words excluding filler words (case-insensitive)
      Note: Stutter detection (e.g., "co-" fragments) is not yet implemented
    - words_per_minute: Speaking rate calculated as word_count_proper / (duration_seconds / 60.0)
    - filler_count: Total occurrences of filler words across the transcript
    - fillers_breakdown: Dictionary mapping each filler word to its count
    - pause_longest_seconds: Longest gap between consecutive segments (in seconds)
    - pause_over_threshold_count: Number of pauses longer than pause_threshold
    
    Known limitations:
    - Filler word list (FILLER_WORDS) is not exhaustive and may miss some fillers
    - Stutter detection (identifying incomplete words) is not implemented
    - Pause detection only considers gaps between segments, not within-segment pauses
    
    Args:
        segments: List of segment dicts with "start", "end", "text"
        full_transcript_raw: Full transcript text
        pause_threshold: Minimum gap to count as pause (seconds)
    
    Returns:
        Dictionary with all statistics
    """
    stats = {
        "duration_seconds": 0.0,
        "word_count_total": 0,
        "word_count_proper": 0,
        "words_per_minute": 0.0,
        "filler_count": 0,
        "fillers_breakdown": {},
        "pause_longest_seconds": 0.0,
        "pause_over_threshold_count": 0
    }
    
    if not segments:
        return stats
    
    # Duration: from first segment start to last segment end
    first_segment = segments[0]
    last_segment = segments[-1]
    stats["duration_seconds"] = last_segment["end"] - first_segment["start"]
    
    # Word counts
    words = full_transcript_raw.split()
    stats["word_count_total"] = len(words)
    
    # Word count proper: exclude fillers (case-insensitive)
    filler_lower = [f.lower() for f in FILLER_WORDS]
    proper_words = [
        w for w in words
        if w.lower().rstrip('.,!?;:') not in filler_lower
    ]
    stats["word_count_proper"] = len(proper_words)
    
    # Words per minute
    if stats["duration_seconds"] > 0:
        stats["words_per_minute"] = stats["word_count_proper"] / (stats["duration_seconds"] / 60.0)
    
    # Filler counts
    filler_counts = {}
    for filler in FILLER_WORDS:
        # Count occurrences (case-insensitive, whole word)
        pattern = r'\b' + re.escape(filler) + r'\b'
        count = len(re.findall(pattern, full_transcript_raw, re.IGNORECASE))
        if count > 0:
            filler_counts[filler] = count
            stats["filler_count"] += count
    
    stats["fillers_breakdown"] = filler_counts
    
    # Pause analysis: gaps between segments
    gaps = []
    for i in range(1, len(segments)):
        gap = segments[i]["start"] - segments[i-1]["end"]
        if gap > 0:
            gaps.append(gap)
    
    if gaps:
        stats["pause_longest_seconds"] = max(gaps)
        stats["pause_over_threshold_count"] = sum(1 for gap in gaps if gap > pause_threshold)
    
    return stats

