"""
Azure Pronunciation Assessment adapter.

This module provides an interface for calling Azure Pronunciation Assessment API
to evaluate speaking performance.

LIVE: Supports both MOCK (default) and LIVE modes via BANDSMITH_SPEECH_MODE env var.
"""

import os
import tempfile
import json
import logging
import random
from typing import Dict, Any, Optional

from .azure_summary import validate_azure_summary, build_azure_summary_from_mock, build_azure_summary_from_scores
from .azure_band_mapping import map_azure_scores_to_ielts_bands

# Import requests only when needed (for LIVE mode)
# We'll do runtime import check in _download_audio_to_tempfile to handle
# cases where requests is installed after module load
try:
    import requests
except ImportError:
    requests = None  # type: ignore

logger = logging.getLogger(__name__)


def assess_speaking_mock(
    audio_url: str,
    question: str,
    question_index: int | None = None,
) -> Dict:
    """
    MOCK Azure assessment for now.

    this returns a synthetic but realistic Azure-summary-like dict.
    Later (live integration), this function will be replaced by a real Azure HTTP call
    + parsing.

    Args:
        audio_url: URL to the audio file (not used in mock, but kept for interface consistency)
        question: The IELTS question or cue card text

    Returns:
        An Azure summary dict that passes validate_azure_summary().

    Raises:
        ValueError: If the generated summary fails validation (should not happen in mock)
    """
    # Generate deterministic but varied scores based on question text
    # This makes the mock more realistic while still being predictable
    seed = hash(question) % 1000
    random.seed(seed)
    
    # Generate plausible overall scores (0-100)
    # Slightly vary scores to make it realistic
    base_pronunciation = 65 + (seed % 30)  # 65-95
    base_accuracy = 70 + (seed % 25)  # 70-95
    base_fluency = 60 + (seed % 35)  # 60-95
    base_prosody = 65 + (seed % 30)  # 65-95
    base_vocabulary = 68 + (seed % 27)  # 68-95
    base_grammar = 70 + (seed % 25)  # 70-95
    base_topic = 75 + (seed % 20)  # 75-95
    
    # Add small random variations
    overall_scores = {
        "pronunciation": max(0, min(100, base_pronunciation + random.randint(-5, 5))),
        "accuracy": max(0, min(100, base_accuracy + random.randint(-5, 5))),
        "fluency": max(0, min(100, base_fluency + random.randint(-5, 5))),
        "prosody": max(0, min(100, base_prosody + random.randint(-5, 5))),
        "vocabulary": max(0, min(100, base_vocabulary + random.randint(-5, 5))),
        "grammar": max(0, min(100, base_grammar + random.randint(-5, 5))),
        "topic": max(0, min(100, base_topic + random.randint(-5, 5))),
    }
    
    # Generate a mock transcript based on the question
    # Simple heuristic: create a transcript that mentions the question topic
    transcript = f"Mock transcript for: {question}. This is a sample response that demonstrates speaking ability."
    
    # Generate 0-2 problem words based on seed
    problem_words = []
    if seed % 3 == 0:
        # Add one problem word
        problem_words.append({
            "word": "fascinating",
            "issue": "mispronunciation",
            "accuracy": 0.65 + (seed % 30) / 100,  # 0.65-0.95
            "confidence": 0.80 + (seed % 20) / 100,  # 0.80-1.0
        })
    elif seed % 3 == 1:
        # Add two problem words
        problem_words.append({
            "word": "fascinating",
            "issue": "mispronunciation",
            "accuracy": 0.65 + (seed % 30) / 100,
            "confidence": 0.80 + (seed % 20) / 100,
        })
        problem_words.append({
            "word": "opportunity",
            "issue": "unexpected_break_before",
            "accuracy": 0.70 + (seed % 25) / 100,
            "confidence": 0.85 + (seed % 15) / 100,
        })
    
    # Generate a realistic duration (30-120 seconds)
    duration_seconds = 45.0 + (seed % 75)  # 45-120 seconds
    
    # Extract part_number from question if possible, otherwise default to 1
    part_number = 1
    if "part 2" in question.lower() or "cue card" in question.lower():
        part_number = 2
    elif "part 3" in question.lower() or "discussion" in question.lower():
        part_number = 3
    
    # Map scores to IELTS bands with length penalties
    ielts_bands = map_azure_scores_to_ielts_bands(
        overall_scores,
        transcript=transcript,
        duration_seconds=duration_seconds,
        part_number=part_number
    )
    
    # Build and validate the summary
    summary = build_azure_summary_from_mock(
        transcript=transcript,
        overall_scores=overall_scores,
        problem_words=problem_words,
        question=question,
        duration_seconds=duration_seconds,
        ielts_bands=ielts_bands,  # Pre-computed bands
        part_number=part_number,
        question_index=question_index
    )
    
    return summary


def _derive_vocabulary_score_from_transcript(transcript: str, fluency_score: float | None) -> float:
    """
    Derive vocabulary score (0-100) from transcript text analysis.
    
    This is used when Azure doesn't provide VocabularyScore (common with unscripted speech).
    
    Factors considered:
    - Lexical diversity (unique words / total words ratio)
    - Average word length (longer words = more advanced vocabulary)
    - Word complexity (syllable count approximation)
    
    Args:
        transcript: The transcribed text
        fluency_score: Optional fluency score from Azure (used as baseline)
    
    Returns:
        Vocabulary score (0-100)
    """
    if not transcript or len(transcript.strip()) == 0:
        return 50.0  # Default neutral score
    
    import re
    
    # Clean and tokenize
    words = re.findall(r'\b[a-zA-Z]+\b', transcript.lower())
    if not words:
        return 50.0
    
    total_words = len(words)
    unique_words = len(set(words))
    
    # Lexical diversity (0-1): unique words / total words
    # Higher diversity = better vocabulary range
    diversity = unique_words / total_words if total_words > 0 else 0.0
    
    # Average word length (longer words often indicate more advanced vocabulary)
    avg_word_length = sum(len(w) for w in words) / total_words if total_words > 0 else 0.0
    
    # Calculate base score from diversity and word length
    # Diversity contributes 60%, word length contributes 40%
    diversity_score = min(100, diversity * 100 * 1.2)  # Scale up (max 120, capped at 100)
    length_score = min(100, (avg_word_length / 8.0) * 100)  # 8 chars = 100, scale proportionally
    
    base_score = (diversity_score * 0.6) + (length_score * 0.4)
    
    # Adjust based on fluency if available (fluent speakers tend to use better vocabulary)
    if fluency_score is not None:
        # Vocabulary score should correlate with fluency but not be identical
        # Use weighted average: 70% base score, 30% fluency
        final_score = (base_score * 0.7) + (fluency_score * 0.3)
    else:
        final_score = base_score
    
    # Ensure score is in valid range and not too low
    final_score = max(40.0, min(100.0, final_score))
    
    return round(final_score, 1)


def _derive_grammar_score_from_transcript(transcript: str, accuracy_score: float | None) -> float:
    """
    Derive grammar score (0-100) from transcript text analysis.
    
    This is used when Azure doesn't provide GrammarScore (common with unscripted speech).
    
    Factors considered:
    - Sentence structure (sentence length, complexity)
    - Basic grammar indicators (subject-verb patterns)
    - Correlation with accuracy score
    
    Args:
        transcript: The transcribed text
        accuracy_score: Optional accuracy score from Azure (used as baseline)
    
    Returns:
        Grammar score (0-100)
    """
    if not transcript or len(transcript.strip()) == 0:
        return 50.0  # Default neutral score
    
    import re
    
    # Split into sentences
    sentences = re.split(r'[.!?]+', transcript)
    sentences = [s.strip() for s in sentences if s.strip()]
    
    if not sentences:
        return 50.0
    
    # Calculate average sentence length (words per sentence)
    words_per_sentence = []
    for sent in sentences:
        words = re.findall(r'\b[a-zA-Z]+\b', sent.lower())
        if words:
            words_per_sentence.append(len(words))
    
    if not words_per_sentence:
        return 50.0
    
    avg_sentence_length = sum(words_per_sentence) / len(words_per_sentence)
    
    # Sentence length indicator (too short = simple, too long = run-on, optimal = 10-20 words)
    if avg_sentence_length < 5:
        length_score = 50.0  # Very short sentences
    elif avg_sentence_length < 10:
        length_score = 70.0  # Short but acceptable
    elif avg_sentence_length <= 20:
        length_score = 85.0  # Optimal range
    elif avg_sentence_length <= 30:
        length_score = 75.0  # Long but acceptable
    else:
        length_score = 60.0  # Very long (possible run-ons)
    
    # Use accuracy score as strong indicator if available (grammar errors affect accuracy)
    if accuracy_score is not None:
        # Grammar score should correlate strongly with accuracy
        # Use weighted average: 40% length-based, 60% accuracy
        final_score = (length_score * 0.4) + (accuracy_score * 0.6)
    else:
        final_score = length_score
    
    # Ensure score is in valid range
    final_score = max(40.0, min(100.0, final_score))
    
    return round(final_score, 1)


def _convert_webm_to_wav(input_path: str, output_path: str) -> None:
    """
    Convert WebM audio file to WAV format using pydub/ffmpeg.
    
    Args:
        input_path: Path to input WebM file
        output_path: Path to output WAV file
    
    Raises:
        ImportError: If pydub is not available
        RuntimeError: If conversion fails
    """
    try:
        from pydub import AudioSegment
    except ImportError as e:
        raise ImportError(
            "pydub library is required for WebM to WAV conversion. Install with: pip install pydub"
        ) from e
    
    try:
        # Load WebM file
        audio = AudioSegment.from_file(input_path, format="webm")
        
        # Export as WAV (16-bit, mono, 16kHz - Azure Speech SDK requirements)
        audio = audio.set_frame_rate(16000)  # 16kHz sample rate
        audio = audio.set_channels(1)  # Mono
        audio = audio.set_sample_width(2)  # 16-bit (2 bytes per sample)
        
        audio.export(output_path, format="wav")
        logger.info(f"Converted WebM to WAV: {input_path} -> {output_path}")
    except Exception as e:
        raise RuntimeError(f"Failed to convert WebM to WAV: {e}") from e


def _download_audio_to_tempfile(audio_url: str, object_key: str = None) -> str:
    """
    Download the audio from a presigned URL or directly from S3 to a temporary .wav file.
    If object_key is provided, downloads directly from S3 (more reliable in Docker).
    Otherwise, downloads from the presigned URL.
    
    Automatically converts WebM to WAV if needed (browser recordings are typically WebM).
    
    Args:
        audio_url: Presigned URL to the audio file (used if object_key is None)
        object_key: S3 object key for direct download (preferred method)
    
    Returns:
        Path to temporary WAV file
    
    Raises:
        ImportError: If requests library is not available
        requests.RequestException: If download fails
    """
    # Create temporary file for downloaded audio (may be WebM or WAV)
    tmp_download = tempfile.NamedTemporaryFile(delete=False, suffix=".audio")
    tmp_download_path = tmp_download.name
    tmp_download.close()
    
    # Final WAV file path
    tmp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp_wav_path = tmp_wav.name
    tmp_wav.close()
    
    try:
        # Prefer direct S3 download if object_key is provided (more reliable in Docker)
        if object_key:
            try:
                from .storage import download_file_from_s3
                download_file_from_s3(object_key, tmp_download_path)
                
                # Verify the downloaded file
                import os as _os
                file_size = _os.path.getsize(tmp_download_path)
                if file_size == 0:
                    raise RuntimeError(f"Downloaded file from S3 is empty")
                
                logger.info(f"Downloaded audio from S3: {object_key} -> {tmp_download_path} ({file_size} bytes)")
            except Exception as e:
                logger.error(f"Failed to download from S3, falling back to URL: {e}")
                # Fall through to URL download
                object_key = None  # Force URL download
        
        # Fallback to URL download if S3 download failed or object_key not provided
        if not object_key:
            # Runtime import check - handles cases where requests is installed after module load
            # This MUST be done at runtime, not at module level, to work with Celery workers
            try:
                import requests as _requests
                logger.debug(f"Successfully imported requests: {_requests.__version__}")
            except ImportError as e:
                logger.error(f"Failed to import requests: {e}")
                raise ImportError(
                    "requests library is required for LIVE mode. Install with: pip install requests"
                ) from e
            
            try:
                resp = _requests.get(audio_url, timeout=60)
                resp.raise_for_status()
                
                # Log response details for debugging
                content_type = resp.headers.get('Content-Type', 'unknown')
                content_length = resp.headers.get('Content-Length', 'unknown')
                logger.info(f"Downloaded audio from URL: Content-Type={content_type}, Content-Length={content_length}, Actual size={len(resp.content)} bytes")
                
                # Validate that we got actual audio content, not an error page
                if len(resp.content) < 100:
                    raise RuntimeError(f"Downloaded file is too small ({len(resp.content)} bytes), may be an error page")
                
                # Write downloaded content to temp file
                with open(tmp_download_path, 'wb') as f:
                    f.write(resp.content)
            except Exception as e:
                logger.error(f"Failed to download audio from {audio_url[:50]}...: {e}")
                raise
        
        # Detect file format and convert if needed
        with open(tmp_download_path, 'rb') as f:
            header = f.read(4)
        
        if header == b'RIFF':
            # Already WAV format - just copy to final location
            import shutil
            shutil.copy2(tmp_download_path, tmp_wav_path)
            logger.debug(f"Audio is already WAV format: {tmp_wav_path}")
        elif header[:4] == b'\x1a\x45\xdf\xa3':
            # WebM format - convert to WAV
            logger.info(f"Detected WebM format, converting to WAV...")
            _convert_webm_to_wav(tmp_download_path, tmp_wav_path)
        else:
            # Unknown format - try to convert anyway (pydub might handle it)
            logger.warning(f"Unknown audio format (header: {header.hex()}), attempting conversion...")
            try:
                _convert_webm_to_wav(tmp_download_path, tmp_wav_path)
            except Exception as e:
                # If conversion fails, try treating as WAV (might work for some formats)
                logger.warning(f"Conversion failed, trying as WAV: {e}")
                import shutil
                shutil.copy2(tmp_download_path, tmp_wav_path)
        
        # Clean up temporary download file
        import os as _os
        try:
            _os.unlink(tmp_download_path)
        except:
            pass
        
        # Verify final WAV file
        file_size = _os.path.getsize(tmp_wav_path)
        if file_size == 0:
            raise RuntimeError(f"Converted WAV file is empty")
        
        logger.info(f"Audio file ready: {tmp_wav_path} ({file_size} bytes)")
        return tmp_wav_path
        
    except Exception as e:
        # Clean up on error
        import os as _os
        try:
            _os.unlink(tmp_download_path)
        except:
            pass
        try:
            _os.unlink(tmp_wav_path)
        except:
            pass
        raise
    
    # Fallback to URL download
    # Runtime import check - handles cases where requests is installed after module load
    # This MUST be done at runtime, not at module level, to work with Celery workers
    try:
        import requests as _requests
        logger.debug(f"Successfully imported requests: {_requests.__version__}")
    except ImportError as e:
        logger.error(f"Failed to import requests: {e}")
        raise ImportError(
            "requests library is required for LIVE mode. Install with: pip install requests"
        ) from e
    
    try:
        resp = _requests.get(audio_url, timeout=60)
        resp.raise_for_status()
        
        # Log response details for debugging
        content_type = resp.headers.get('Content-Type', 'unknown')
        content_length = resp.headers.get('Content-Length', 'unknown')
        logger.info(f"Downloaded audio from URL: Content-Type={content_type}, Content-Length={content_length}, Actual size={len(resp.content)} bytes")
        
        # Validate that we got actual audio content, not an error page
        if len(resp.content) < 100:
            raise RuntimeError(f"Downloaded file is too small ({len(resp.content)} bytes), may be an error page")
        
        # Check if it looks like a WAV file (WAV files start with "RIFF")
        if not resp.content.startswith(b'RIFF'):
            logger.warning(f"Downloaded file does not start with WAV header 'RIFF'. First 20 bytes: {resp.content[:20]}")
            # Don't fail here - Azure SDK will handle format validation
        
    except Exception as e:
        logger.error(f"Failed to download audio from {audio_url[:50]}...: {e}")
        raise
    
    with open(tmp_path, 'wb') as f:
        f.write(resp.content)
    
    logger.debug(f"Downloaded audio to temporary file: {tmp_path}")
    return tmp_path


def assess_speaking_live(audio_url: str, question: str, object_key: str = None, part_number: int = 1, question_index: int | None = None) -> Dict[str, Any]:
    """
    LIVE Azure Pronunciation Assessment call.
    
    - Downloads audio to a temp WAV file.
    - Calls Azure Speech SDK for pronunciation assessment (en-US).
    - Extracts 0–100 scores and transcript.
    - Builds an Azure summary dict using existing mapping helpers.
    
    Args:
        audio_url: Presigned URL to the audio file
        question: The IELTS question or cue card text
    
    Returns:
        An Azure summary dict that passes validate_azure_summary().
    
    Raises:
        RuntimeError: If Azure keys are not configured
        Exception: If Azure API call fails
    """
    key = os.environ.get("AZURE_SPEECH_KEY")
    region = os.environ.get("AZURE_SPEECH_REGION")
    
    if not key or not region:
        raise RuntimeError("Azure speech keys not configured (AZURE_SPEECH_KEY / AZURE_SPEECH_REGION).")
    
    try:
        import azure.cognitiveservices.speech as speechsdk
    except ImportError:
        raise ImportError(
            "azure-cognitiveservices-speech library is required for LIVE mode. "
            "Install with: pip install azure-cognitiveservices-speech"
        )
    
    audio_path = _download_audio_to_tempfile(audio_url, object_key=object_key)
    
    # Verify audio file exists and is readable
    import os as _os
    if not _os.path.exists(audio_path):
        raise RuntimeError(f"Downloaded audio file not found: {audio_path}")
    
    file_size = _os.path.getsize(audio_path)
    if file_size == 0:
        raise RuntimeError(f"Downloaded audio file is empty: {audio_path}")
    
    logger.info(f"Audio file ready: {audio_path} ({file_size} bytes)")
    
    try:
        speech_config = speechsdk.SpeechConfig(subscription=key, region=region)
        speech_config.speech_recognition_language = "en-US"
        
        # Try to create audio config - this will fail if format is unsupported
        try:
            audio_config = speechsdk.audio.AudioConfig(filename=audio_path)
            logger.debug(f"Successfully created AudioConfig for {audio_path}")
        except Exception as e:
            # Read first few bytes to help diagnose the issue
            try:
                with open(audio_path, 'rb') as f:
                    header = f.read(20)
                logger.error(f"Audio file header (first 20 bytes): {header.hex()}")
            except:
                pass
            raise RuntimeError(f"Failed to create audio config (file may be in unsupported format): {e}")
        
        # For unscripted / language-learning scenario we can use empty reference text.
        # We still get pronunciation + fluency scores and can read full JSON for extras.
        pa_config = speechsdk.PronunciationAssessmentConfig(
            reference_text="",
            grading_system=speechsdk.PronunciationAssessmentGradingSystem.HundredMark,
            granularity=speechsdk.PronunciationAssessmentGranularity.FullText,
            enable_miscue=False,
        )
        # Enable prosody assessment if supported
        try:
            pa_config.enable_prosody_assessment()
        except AttributeError:
            # Prosody assessment may not be available in all SDK versions
            logger.warning("Prosody assessment not available in this SDK version")
        
        recognizer = speechsdk.SpeechRecognizer(speech_config=speech_config, audio_config=audio_config)
        pa_config.apply_to(recognizer)
        
        # Use continuous recognition for longer audio files (supports >30 seconds)
        all_results = []
        done = False
        
        def recognized_cb(evt):
            if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
                all_results.append(evt.result)
                logger.debug(f"Recognized segment: {evt.result.text[:50]}...")
            elif evt.result.reason == speechsdk.ResultReason.NoMatch:
                logger.debug("No speech detected in segment")
        
        def canceled_cb(evt):
            nonlocal done
            cancellation = speechsdk.CancellationDetails(evt)
            if cancellation.reason == speechsdk.CancellationReason.EndOfStream:
                logger.debug("End of stream reached (normal completion)")
                done = True
            else:
                logger.warning(f"Recognition canceled: {cancellation.reason}")
                if cancellation.error_details:
                    logger.warning(f"Error details: {cancellation.error_details}")
                done = True
        
        def session_stopped_cb(evt):
            nonlocal done
            logger.debug("Session stopped")
            done = True
        
        recognizer.recognized.connect(recognized_cb)
        recognizer.canceled.connect(canceled_cb)
        recognizer.session_stopped.connect(session_stopped_cb)
        
        # Start continuous recognition
        recognizer.start_continuous_recognition()
        
        # Wait for completion (with timeout)
        import time
        timeout = 300  # 5 minutes max
        start_time = time.time()
        while not done and (time.time() - start_time) < timeout:
            time.sleep(0.1)
        
        if not done:
            logger.warning("Recognition timeout reached, stopping...")
            recognizer.stop_continuous_recognition()
        
        # Wait a bit for final events
        time.sleep(0.5)
        recognizer.stop_continuous_recognition()
        
        if not all_results:
            raise RuntimeError("No speech recognized in audio file")
        
        # Combine all recognized segments into full transcript
        text = " ".join([r.text for r in all_results if r.text])
        
        # Use the last result for pronunciation assessment (aggregates all segments)
        result = all_results[-1]
        
        # Warn if transcript is empty (but don't fail - Azure may still provide scores)
        if not text:
            logger.warning("Azure returned empty transcript, but continuing with assessment")
        
        # PronunciationAssessmentResult gives core pronunciation scores
        try:
            pa_result = speechsdk.PronunciationAssessmentResult(result)
        except Exception as e:
            logger.error(f"Failed to create PronunciationAssessmentResult: {e}")
            raise RuntimeError(f"Failed to extract pronunciation assessment: {e}")
        
        # Raw JSON for any extra scores (vocabulary, grammar, topic) if available
        json_str = result.properties.get(
            speechsdk.PropertyId.SpeechServiceResponse_JsonResult
        ) or "{}"
        
        try:
            raw = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse Azure JSON response: {e}")
            raw = {}
        
        # Extract overall pronunciation-related scores (0–100)
        pronunciation_score = getattr(pa_result, "pronunciation_score", None)
        accuracy_score = getattr(pa_result, "accuracy_score", None)
        fluency_score = getattr(pa_result, "fluency_score", None)
        
        # Warn if critical scores are missing
        if pronunciation_score is None and accuracy_score is None and fluency_score is None:
            logger.warning("No pronunciation scores available from Azure - this may indicate an issue with the audio or assessment configuration")
        
        # Optional prosody, vocab, grammar, topic from raw JSON if present
        # Keep this defensive: if keys are missing, use None and let mapping helpers handle it.
        nbest0 = (raw.get("NBest") or [{}])[0]
        pa_raw = nbest0.get("PronunciationAssessment") or {}
        
        prosody_score = pa_raw.get("ProsodyScore")
        vocabulary_score = pa_raw.get("VocabularyScore")
        grammar_score = pa_raw.get("GrammarScore")
        topic_score = pa_raw.get("TopicScore")
        
        # Azure doesn't provide vocabulary/grammar/topic scores for unscripted speech (empty reference text)
        # Derive vocabulary score from transcript analysis if not provided
        if vocabulary_score is None or vocabulary_score == 0:
            vocabulary_score = _derive_vocabulary_score_from_transcript(text, fluency_score)
            logger.info(f"Derived vocabulary score from transcript: {vocabulary_score}")
        
        # Derive grammar score from transcript if not provided
        if grammar_score is None or grammar_score == 0:
            grammar_score = _derive_grammar_score_from_transcript(text, accuracy_score)
            logger.info(f"Derived grammar score from transcript: {grammar_score}")
        
        # Topic score can be derived from relevance to question (simplified: use accuracy as proxy)
        if topic_score is None or topic_score == 0:
            topic_score = accuracy_score if accuracy_score is not None else 70.0
            logger.info(f"Derived topic score from accuracy: {topic_score}")
        
        # Fill scores dict; missing values can be None.
        scores = {
            "pronunciation": pronunciation_score,
            "accuracy": accuracy_score,
            "fluency": fluency_score,
            "prosody": prosody_score,
            "vocabulary": vocabulary_score,
            "grammar": grammar_score,
            "topic": topic_score,
        }
        
        # For now, we can leave problem_words empty or derive later from raw["NBest"][0]["Words"]
        problem_words: list[dict] = []
        
        # Extract problem words from raw JSON if available
        words = nbest0.get("Words", [])
        for word_data in words:
            word_text = word_data.get("Word", "")
            pronunciation_assessment = word_data.get("PronunciationAssessment", {})
            accuracy = pronunciation_assessment.get("AccuracyScore")
            
            # Only include words with low accuracy (< 70) as problem words
            if accuracy is not None and accuracy < 70:
                problem_words.append({
                    "word": word_text,
                    "issue": "mispronunciation",
                    "accuracy": accuracy / 100.0,  # Convert to 0-1 range
                    "confidence": pronunciation_assessment.get("Confidence", 0.8),
                })
        
        # Calculate duration from audio file directly (more accurate than Azure Duration field)
        try:
            import wave
            with wave.open(audio_path, 'rb') as wav_file:
                frames = wav_file.getnframes()
                sample_rate = wav_file.getframerate()
                duration_seconds = frames / float(sample_rate)
                logger.info(f"Calculated duration from WAV file: {duration_seconds:.2f} seconds ({frames} frames @ {sample_rate} Hz)")
        except Exception as e:
            logger.warning(f"Failed to calculate duration from WAV file: {e}. Falling back to Azure Duration field.")
            # Fallback to Azure Duration field if WAV parsing fails
            duration_seconds = None
            if "Duration" in raw:
                # speech service duration is typically in 100-nanosecond units
                duration_seconds = raw["Duration"] / 10_000_000.0
                logger.info(f"Using Azure Duration field: {duration_seconds:.2f} seconds")
            else:
                logger.warning("No duration information available from Azure or WAV file")
                duration_seconds = 0.0
        
        summary = build_azure_summary_from_scores(
            transcript=text,
            scores=scores,
            question=question,
            duration_seconds=duration_seconds,
            problem_words=problem_words,
            part_number=part_number,
            question_index=question_index,
        )
        
        validate_azure_summary(summary)
        return summary
    
    finally:
        # best-effort cleanup
        try:
            os.remove(audio_path)
        except Exception:
            pass


def assess_speaking(audio_url: str, question: str, object_key: str = None, part_number: int = 1, question_index: int | None = None) -> Dict[str, Any]:
    """
    Top-level entrypoint for PartAttempt scoring.
    
    Mode is controlled by env var BANDSMITH_SPEECH_MODE:
    - "LIVE": call Azure Speech SDK (requires keys).
    - anything else (or unset): return mock data for offline dev/tests.
    
    Args:
        audio_url: Presigned URL to the audio file
        question: The IELTS question or cue card text
        object_key: Optional S3 object key for direct download (preferred over presigned URL)
        part_number: Part number (1, 2, or 3)
        question_index: Index of the question within the part (0-based, for Part 1 and 3 with multiple questions)
    
    Returns:
        An Azure summary dict that passes validate_azure_summary().
    """
    mode = os.environ.get("BANDSMITH_SPEECH_MODE", "MOCK").upper()
    
    if mode == "LIVE":
        logger.info("Using LIVE Azure Speech SDK mode")
        return assess_speaking_live(audio_url, question, object_key=object_key, part_number=part_number, question_index=question_index)
    else:
        logger.debug("Using MOCK Azure assessment mode")
        return assess_speaking_mock(audio_url, question, question_index=question_index)


