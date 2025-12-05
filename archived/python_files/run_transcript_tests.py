#!/usr/bin/env python
"""
Simplified test runner - can be executed directly.
Usage: python manage.py shell -c "exec(open('run_transcript_tests.py').read())"
"""

from speaking.transcript import parse_srt_to_transcript_json
from speaking.stt_providers.rev_adapter import transcribe_to_srt
from speaking.models import PartAttempt

print("\n" + "=" * 70)
print("  TRANSCRIPT PIPELINE QUICK TEST")
print("=" * 70)

# Test 1: SRT Parsing
print("\n[TEST 1] SRT Parsing...")
srt_text = """1
00:00:00,000 --> 00:00:02,500
Hello, my name is John.

2
00:00:02,500 --> 00:00:05,200
Um, I would like to talk about my favorite hobby.

3
00:00:05,500 --> 00:00:08,000
I really enjoy reading books.
"""
result = parse_srt_to_transcript_json(srt_text)
print(f"✓ Parsed {len(result['segments'])} segments")
print(f"  Duration: {result['stats']['duration_seconds']:.2f}s")
print(f"  Words: {result['stats']['word_count_total']} total, {result['stats']['word_count_proper']} proper")
print(f"  WPM: {result['stats']['words_per_minute']:.1f}")
print(f"  Fillers: {result['stats']['filler_count']}")

# Test 2: STT Adapter
print("\n[TEST 2] STT Adapter...")
srt = transcribe_to_srt("https://example.com/test.wav")
print(f"✓ STT adapter returned {len(srt)} chars")
parsed = parse_srt_to_transcript_json(srt)
print(f"✓ Parsed to {len(parsed['segments'])} segments")

# Test 3: Database Check
print("\n[TEST 3] Database Check...")
attempts = PartAttempt.objects.all().order_by('-created_at')[:3]
print(f"Found {len(attempts)} recent PartAttempt(s)")
for i, a in enumerate(attempts, 1):
    has_transcript = a.transcript_json and a.transcript_json != {}
    status = "✓" if has_transcript else "⚠"
    print(f"  {status} PartAttempt {i}: Status={a.status}, Has transcript={has_transcript}")
    if has_transcript:
        print(f"    Segments: {len(a.transcript_json.get('segments', []))}")
        print(f"    Duration: {a.transcript_json.get('stats', {}).get('duration_seconds', 0):.2f}s")

print("\n" + "=" * 70)
print("  Tests Complete!")
print("=" * 70)

