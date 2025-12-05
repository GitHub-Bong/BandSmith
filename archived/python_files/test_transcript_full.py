"""
Full end-to-end test for transcript_json pipeline.

This script can be run directly:
  python manage.py shell < test_transcript_full.py

Or in Docker:
  docker compose exec api python manage.py shell < test_transcript_full.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bandsmith.settings')
django.setup()

from speaking.models import PartAttempt, Run, User
from speaking.transcript import parse_srt_to_transcript_json
from speaking.stt_providers.rev_adapter import transcribe_to_srt
from speaking.tasks import score_audio
from unittest.mock import patch
import json

def main():
    print("\n" + "=" * 70)
    print("  COMPREHENSIVE TRANSCRIPT PIPELINE TEST")
    print("=" * 70)
    
    # Test 1: SRT Parsing
    print("\n[1/6] Testing SRT Parsing...")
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
    assert len(result['segments']) == 3, "Should have 3 segments"
    assert result['stats']['duration_seconds'] > 0, "Duration should be > 0"
    assert result['stats']['filler_count'] > 0, "Should detect fillers"
    print("  ✓ SRT parsing works correctly")
    print(f"    Segments: {len(result['segments'])}")
    print(f"    Duration: {result['stats']['duration_seconds']:.2f}s")
    print(f"    Fillers: {result['stats']['filler_count']}")
    
    # Test 2: STT Adapter
    print("\n[2/6] Testing STT Adapter...")
    srt = transcribe_to_srt("https://example.com/test.wav")
    assert len(srt) > 0, "STT should return SRT text"
    parsed = parse_srt_to_transcript_json(srt)
    assert len(parsed['segments']) > 0, "Should parse SRT from adapter"
    print("  ✓ STT adapter works correctly")
    print(f"    Returned {len(srt)} chars of SRT")
    print(f"    Parsed to {len(parsed['segments'])} segments")
    
    # Test 3: Empty SRT
    print("\n[3/6] Testing Empty SRT Handling...")
    empty_result = parse_srt_to_transcript_json("")
    assert empty_result['segments'] == [], "Empty SRT should have no segments"
    assert empty_result['stats']['duration_seconds'] == 0.0, "Empty should have 0 duration"
    print("  ✓ Empty SRT handled gracefully")
    
    # Test 4: Database Check
    print("\n[4/6] Checking Existing PartAttempts...")
    attempts = PartAttempt.objects.all().order_by('-created_at')[:5]
    print(f"  Found {len(attempts)} recent PartAttempt(s)")
    for i, a in enumerate(attempts, 1):
        has_transcript = a.transcript_json and a.transcript_json != {}
        status_icon = "✓" if has_transcript else "⚠"
        print(f"  {status_icon} PartAttempt {i}: Status={a.status}, transcript={'populated' if has_transcript else 'empty'}")
        if has_transcript:
            segs = len(a.transcript_json.get('segments', []))
            dur = a.transcript_json.get('stats', {}).get('duration_seconds', 0)
            print(f"      Segments: {segs}, Duration: {dur:.2f}s")
    
    # Test 5: Full Pipeline Mock
    print("\n[5/6] Testing Full Pipeline (Mocked)...")
    user, _ = User.objects.get_or_create(
        username='test_transcript_user',
        defaults={'role': 'LEARNER'}
    )
    user.set_password('test123')
    user.save()
    
    run = Run.objects.create(user=user, status='PENDING')
    part_attempt = PartAttempt.objects.create(
        run=run,
        part_number=1,
        object_key='test/audio.wav',
        status='QUEUED'
    )
    
    print(f"  Created test PartAttempt: {part_attempt.id}")
    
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
            'tips': []
        }
        
        score_audio(str(part_attempt.id))
        part_attempt.refresh_from_db()
        
        transcript = part_attempt.transcript_json
        if transcript and transcript != {}:
            print("  ✓ Full pipeline works!")
            print(f"    Status: {part_attempt.status}")
            print(f"    Segments: {len(transcript.get('segments', []))}")
            print(f"    Duration: {transcript.get('stats', {}).get('duration_seconds', 0):.2f}s")
        else:
            print("  ✗ transcript_json not populated!")
            return 1
    
    # Cleanup
    part_attempt.delete()
    run.delete()
    user.delete()
    
    # Test 6: Summary
    print("\n[6/6] Summary...")
    print("  ✓ All tests passed!")
    print("\n  Next steps:")
    print("    1. Worker has been restarted with new code")
    print("    2. Submit a NEW audio recording through the web interface")
    print("    3. Check transcript_json in Django admin or run this test again")
    print("\n" + "=" * 70)
    
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

