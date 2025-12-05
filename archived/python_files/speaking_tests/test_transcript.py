"""
Tests for SRT parsing and transcript statistics.
"""
from django.test import TestCase
from speaking.transcript import (
    parse_srt_to_transcript_json,
    parse_srt_timecode,
    calculate_speech_stats,
    FILLER_WORDS
)


class SRTParsingTests(TestCase):
    """Tests for SRT parsing functionality."""
    
    def test_parse_srt_timecode(self):
        """Test parsing SRT timecode to seconds."""
        # Test with comma separator
        self.assertAlmostEqual(parse_srt_timecode("00:00:01,500"), 1.5)
        self.assertAlmostEqual(parse_srt_timecode("00:01:30,000"), 90.0)
        self.assertAlmostEqual(parse_srt_timecode("01:02:03,456"), 3723.456)
        
        # Test with period separator
        self.assertAlmostEqual(parse_srt_timecode("00:00:01.500"), 1.5)
        
        # Test invalid format
        with self.assertRaises(ValueError):
            parse_srt_timecode("invalid")
    
    def test_parse_simple_srt(self):
        """Test parsing a simple SRT with 2-3 segments."""
        srt_text = """1
00:00:00,000 --> 00:00:02,500
Hello, my name is John.

2
00:00:02,500 --> 00:00:05,200
I would like to talk about my favorite hobby.

3
00:00:05,500 --> 00:00:08,000
I really enjoy reading books.
"""
        result = parse_srt_to_transcript_json(srt_text)
        
        # Check structure
        self.assertIn("segments", result)
        self.assertIn("full_transcript_raw", result)
        self.assertIn("stats", result)
        
        # Check segments
        self.assertEqual(len(result["segments"]), 3)
        self.assertEqual(result["segments"][0]["index"], 1)
        self.assertEqual(result["segments"][0]["text"], "Hello, my name is John.")
        self.assertAlmostEqual(result["segments"][0]["start"], 0.0)
        self.assertAlmostEqual(result["segments"][0]["end"], 2.5)
        
        # Check full transcript
        self.assertIn("Hello", result["full_transcript_raw"])
        self.assertIn("John", result["full_transcript_raw"])
    
    def test_parse_srt_with_fillers(self):
        """Test parsing SRT with filler words."""
        srt_text = """1
00:00:00,000 --> 00:00:02,500
Um, hello, my name is John.

2
00:00:02,500 --> 00:00:05,200
You know, I would like to talk about my favorite hobby.

3
00:00:05,500 --> 00:00:08,000
I really enjoy reading books, like, a lot.
"""
        result = parse_srt_to_transcript_json(srt_text)
        
        # Check filler detection
        stats = result["stats"]
        self.assertGreater(stats["filler_count"], 0)
        self.assertIn("um", stats["fillers_breakdown"].keys())
        self.assertIn("you know", stats["fillers_breakdown"].keys())
        self.assertIn("like", stats["fillers_breakdown"].keys())
        
        # Check word counts
        self.assertGreater(stats["word_count_total"], stats["word_count_proper"])
    
    def test_parse_srt_with_pauses(self):
        """Test parsing SRT with pauses between segments."""
        srt_text = """1
00:00:00,000 --> 00:00:02,000
First segment.

2
00:00:05,000 --> 00:00:07,000
Second segment after pause.

3
00:00:07,500 --> 00:00:09,000
Third segment with short gap.
"""
        result = parse_srt_to_transcript_json(srt_text, pause_threshold=1.0)
        
        stats = result["stats"]
        
        # Check pause detection
        # Gap between segment 1 and 2: 5.0 - 2.0 = 3.0 seconds
        # Gap between segment 2 and 3: 7.5 - 7.0 = 0.5 seconds
        self.assertAlmostEqual(stats["pause_longest_seconds"], 3.0, places=1)
        self.assertEqual(stats["pause_over_threshold_count"], 1)  # Only the 3s pause
    
    def test_parse_srt_stats_calculation(self):
        """Test that stats are calculated correctly."""
        srt_text = """1
00:00:00,000 --> 00:00:10,000
This is a test transcript with multiple words.

2
00:00:10,500 --> 00:00:20,000
Um, here are more words for testing purposes.
"""
        result = parse_srt_to_transcript_json(srt_text)
        
        stats = result["stats"]
        
        # Duration: 20.0 - 0.0 = 20.0 seconds
        self.assertAlmostEqual(stats["duration_seconds"], 20.0, places=1)
        
        # Word counts should be reasonable
        self.assertGreater(stats["word_count_total"], 0)
        self.assertGreater(stats["word_count_proper"], 0)
        
        # WPM calculation
        if stats["duration_seconds"] > 0:
            expected_wpm = stats["word_count_proper"] / (stats["duration_seconds"] / 60.0)
            self.assertAlmostEqual(stats["words_per_minute"], expected_wpm, places=1)
    
    def test_parse_empty_srt(self):
        """Test parsing empty or invalid SRT."""
        result = parse_srt_to_transcript_json("")
        
        self.assertEqual(result["segments"], [])
        self.assertEqual(result["full_transcript_raw"], "")
        self.assertEqual(result["stats"]["duration_seconds"], 0.0)
        self.assertEqual(result["stats"]["word_count_total"], 0)
    
    def test_parse_srt_multiline_segments(self):
        """Test parsing SRT with multi-line text in segments."""
        srt_text = """1
00:00:00,000 --> 00:00:05,000
This is line one
and this is line two
of the same segment.
"""
        result = parse_srt_to_transcript_json(srt_text)
        
        self.assertEqual(len(result["segments"]), 1)
        # Text should be joined with spaces
        self.assertIn("line one", result["segments"][0]["text"])
        self.assertIn("line two", result["segments"][0]["text"])
    
    def test_filler_words_case_insensitive(self):
        """Test that filler word detection is case-insensitive."""
        srt_text = """1
00:00:00,000 --> 00:00:05,000
UM, hello. You know, I like this. Uh, it's great.
"""
        result = parse_srt_to_transcript_json(srt_text)
        
        stats = result["stats"]
        # Should detect fillers regardless of case
        self.assertGreater(stats["filler_count"], 0)
        # Check that lowercase versions are in breakdown
        fillers_lower = [f.lower() for f in stats["fillers_breakdown"].keys()]
        self.assertTrue(any("um" in f or f == "um" for f in fillers_lower))
        self.assertTrue(any("uh" in f or f == "uh" for f in fillers_lower))

