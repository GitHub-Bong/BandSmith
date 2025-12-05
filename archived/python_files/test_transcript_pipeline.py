#!/usr/bin/env python
"""
Comprehensive test script for transcript_json pipeline.

This script tests:
1. SRT parsing functionality
2. Stats calculation
3. STT adapter stub
4. Full Celery task pipeline (with mocks)
5. Database verification

Run with: python manage.py shell < test_transcript_pipeline.py
Or: docker compose exec api python manage.py shell < test_transcript_pipeline.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bandsmith.settings')
django.setup()

from speaking.models import PartAttempt, Run, User
from speaking.transcript import parse_srt_to_transcript_json, FILLER_WORDS
from speaking.stt_providers.rev_adapter import transcribe_to_srt
from speaking.tasks import score_audio
from unittest.mock import patch, MagicMock
import json

def print_section(title):
    """Print a formatted section header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)

def test_srt_parsing():
    """Test 1: SRT parsing functionality."""
    print_section("TEST 1: SRT Parsing")
    
    srt_text = """1
00:00:00,000 --> 00:00:02,500
Hello, my name is John.

2
00:00:02,500 --> 00:00:05,200
Um, I would like to talk about my favorite hobby.

3
00:00:05,500 --> 00:00:08,000
I really enjoy reading books, like, a lot.
"""
    
    result = parse_srt_to_transcript_json(srt_text)
    
    print("✓ SRT parsed successfully")
    print(f"  Segments: {len(result['segments'])}")
    print(f"  Full transcript length: {len(result['full_transcript_raw'])} chars")
    print(f"  Duration: {result['stats']['duration_seconds']:.2f} seconds")
    print(f"  Word count total: {result['stats']['word_count_total']}")
    print(f"  Word count proper: {result['stats']['word_count_proper']}")
    print(f"  WPM: {result['stats']['words_per_minute']:.1f}")
    print(f"  Filler count: {result['stats']['filler_count']}")
    print(f"  Fillers breakdown: {result['stats']['fillers_breakdown']}")
    print(f"  Longest pause: {result['stats']['pause_longest_seconds']:.2f}s")
    print(f"  Pauses > 1s: {result['stats']['pause_over_threshold_count']}")
    
    # Verify structure
    assert "segments" in result
    assert "full_transcript_raw" in result
    assert "stats" in result
    assert len(result["segments"]) == 3
    assert result["stats"]["duration_seconds"] > 0
    assert result["stats"]["filler_count"] > 0
    print("\n✓ All assertions passed!")

def test_stt_adapter():
    """Test 2: STT adapter stub."""
    print_section("TEST 2: STT Adapter")
    
    srt = transcribe_to_srt("https://example.com/test.wav")
    
    print("✓ STT adapter returned SRT")
    print(f"  SRT length: {len(srt)} chars")
    print(f"  First 200 chars: {srt[:200]}...")
    
    # Verify it's valid SRT
    result = parse_srt_to_transcript_json(srt)
    assert len(result["segments"]) > 0
    print("\n✓ SRT is valid and parseable!")

def test_empty_srt():
    """Test 3: Empty SRT handling."""
    print_section("TEST 3: Empty SRT Handling")
    
    result = parse_srt_to_transcript_json("")
    
    assert result["segments"] == []
    assert result["full_transcript_raw"] == ""
    assert result["stats"]["duration_seconds"] == 0.0
    assert result["stats"]["word_count_total"] == 0
    print("✓ Empty SRT handled gracefully")

def test_database_verification():
    """Test 4: Check existing PartAttempts in database."""
    print_section("TEST 4: Database Verification")
    
    attempts = PartAttempt.objects.all().order_by('-created_at')[:5]
    
    if not attempts:
        print("⚠ No PartAttempts found in database")
        return
    
    print(f"Found {len(attempts)} recent PartAttempt(s):\n")
    
    for i, attempt in enumerate(attempts, 1):
        print(f"PartAttempt {i}:")
        print(f"  ID: {attempt.id}")
        print(f"  Part: {attempt.part_number}")
        print(f"  Status: {attempt.status}")
        print(f"  Has object_key: {bool(attempt.object_key)}")
        
        transcript = attempt.transcript_json
        if transcript and transcript != {}:
            print(f"  ✓ transcript_json populated!")
            print(f"    Segments: {len(transcript.get('segments', []))}")
            print(f"    Duration: {transcript.get('stats', {}).get('duration_seconds', 0):.2f}s")
            print(f"    Word count: {transcript.get('stats', {}).get('word_count_total', 0)}")
        else:
            print(f"  ⚠ transcript_json is empty (task may not have run with new code)")

def test_full_pipeline_mock():
    """Test 5: Full pipeline with mocks."""
    print_section("TEST 5: Full Pipeline (Mocked)")
    
    # Create test user and run
    user, _ = User.objects.get_or_create(
        username='test_user_transcript',
        defaults={'role': 'LEARNER'}
    )
    user.set_password('test123')
    user.save()
    
    run = Run.objects.create(user=user, status='PENDING')
    
    # Create PartAttempt
    part_attempt = PartAttempt.objects.create(
        run=run,
        part_number=1,
        object_key='test/audio.wav',
        status='QUEUED'
    )
    
    print(f"Created test PartAttempt: {part_attempt.id}")
    
    # Mock the dependencies
    with patch('speaking.tasks.generate_presigned_get') as mock_presigned, \
         patch('speaking.tasks.transcribe_to_srt') as mock_transcribe, \
         patch('speaking.tasks.score') as mock_score:
        
        mock_presigned.return_value = 'https://s3.example.com/test.wav'
        mock_transcribe.return_value = """1
00:00:00,000 --> 00:00:02,500
Hello, my name is John.

2
00:00:02,500 --> 00:00:05,200
Um, I would like to talk about my favorite hobby.
"""
        mock_score.return_value = {
            'fluency_coherence': 7.0,
            'lexical_resource': 6.5,
            'grammatical_range_accuracy': 6.0,
            'pronunciation': 6.5,
            'overall': 6.5,
            'tips': ['Test tip']
        }
        
        # Run the task synchronously
        print("Running score_audio task...")
        score_audio(str(part_attempt.id))
        
        # Refresh from DB
        part_attempt.refresh_from_db()
        
        print(f"✓ Task completed, status: {part_attempt.status}")
        
        # Verify transcript_json
        transcript = part_attempt.transcript_json
        if transcript and transcript != {}:
            print("✓ transcript_json populated!")
            print(f"  Segments: {len(transcript.get('segments', []))}")
            print(f"  Full transcript: {transcript.get('full_transcript_raw', '')[:100]}...")
            print(f"  Duration: {transcript.get('stats', {}).get('duration_seconds', 0):.2f}s")
            print(f"  Word count: {transcript.get('stats', {}).get('word_count_total', 0)}")
            print(f"  WPM: {transcript.get('stats', {}).get('words_per_minute', 0):.1f}")
            print(f"  Fillers: {transcript.get('stats', {}).get('filler_count', 0)}")
        else:
            print("✗ transcript_json is empty!")
            return False
    
    # Cleanup
    part_attempt.delete()
    run.delete()
    user.delete()
    
    print("\n✓ Full pipeline test passed!")
    return True

def test_with_fixture_srt():
    """Test 6: Use fixture SRT file if available."""
    print_section("TEST 6: Fixture SRT File")
    
    fixture_path = '/tmp/test_transcript.srt'
    if os.path.exists(fixture_path):
        print(f"Found fixture file: {fixture_path}")
        with open(fixture_path, 'r') as f:
            srt = f.read()
        
        result = parse_srt_to_transcript_json(srt)
        print(f"✓ Parsed fixture SRT")
        print(f"  Segments: {len(result['segments'])}")
        print(f"  Duration: {result['stats']['duration_seconds']:.2f}s")
    else:
        print(f"⚠ Fixture file not found: {fixture_path}")
        print("  (This is optional, skipping...)")

def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("  TRANSCRIPT PIPELINE TEST SUITE")
    print("=" * 70)
    
    try:
        test_srt_parsing()
        test_stt_adapter()
        test_empty_srt()
        test_database_verification()
        test_full_pipeline_mock()
        test_with_fixture_srt()
        
        print_section("SUMMARY")
        print("✓ All tests completed!")
        print("\nNext steps:")
        print("1. Restart Celery worker: docker compose restart worker")
        print("2. Submit a new audio recording through the web interface")
        print("3. Check transcript_json in Django admin or via shell")
        
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == '__main__':
    sys.exit(main())

