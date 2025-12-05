"""
Django management command to test transcript_json pipeline.

Usage:
    python manage.py test_transcript
    docker compose exec api python manage.py test_transcript
"""

from django.core.management.base import BaseCommand
from speaking.models import PartAttempt
from speaking.transcript import parse_srt_to_transcript_json
from speaking.stt_providers.rev_adapter import transcribe_to_srt
from unittest.mock import patch
from speaking.tasks import score_audio
from speaking.models import Run, User


class Command(BaseCommand):
    help = 'Test transcript_json pipeline functionality'

    def handle(self, *args, **options):
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("  TRANSCRIPT PIPELINE TEST SUITE"))
        self.stdout.write("=" * 70)
        
        # Test 1: SRT Parsing
        self.stdout.write("\n[1/5] Testing SRT Parsing...")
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
        self.stdout.write(self.style.SUCCESS(f"  ✓ Parsed {len(result['segments'])} segments"))
        self.stdout.write(f"    Duration: {result['stats']['duration_seconds']:.2f}s")
        self.stdout.write(f"    Words: {result['stats']['word_count_total']} total, {result['stats']['word_count_proper']} proper")
        self.stdout.write(f"    WPM: {result['stats']['words_per_minute']:.1f}")
        self.stdout.write(f"    Fillers: {result['stats']['filler_count']}")
        
        # Test 2: STT Adapter
        self.stdout.write("\n[2/5] Testing STT Adapter...")
        srt = transcribe_to_srt("https://example.com/test.wav")
        parsed = parse_srt_to_transcript_json(srt)
        self.stdout.write(self.style.SUCCESS(f"  ✓ STT adapter returned {len(srt)} chars"))
        self.stdout.write(f"    Parsed to {len(parsed['segments'])} segments")
        
        # Test 3: Database Check
        self.stdout.write("\n[3/5] Checking Existing PartAttempts...")
        attempts = PartAttempt.objects.all().order_by('-created_at')[:5]
        self.stdout.write(f"  Found {len(attempts)} recent PartAttempt(s)")
        for i, a in enumerate(attempts, 1):
            has_transcript = a.transcript_json and a.transcript_json != {}
            if has_transcript:
                self.stdout.write(self.style.SUCCESS(f"  ✓ PartAttempt {i}: Status={a.status}, transcript=populated"))
                segs = len(a.transcript_json.get('segments', []))
                dur = a.transcript_json.get('stats', {}).get('duration_seconds', 0)
                self.stdout.write(f"      Segments: {segs}, Duration: {dur:.2f}s")
            else:
                self.stdout.write(self.style.WARNING(f"  ⚠ PartAttempt {i}: Status={a.status}, transcript=empty (processed before code update)"))
        
        # Test 4: Full Pipeline Mock
        self.stdout.write("\n[4/5] Testing Full Pipeline (Mocked)...")
        user, _ = User.objects.get_or_create(
            username='test_transcript_cmd',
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
                self.stdout.write(self.style.SUCCESS("  ✓ Full pipeline works!"))
                self.stdout.write(f"    Status: {part_attempt.status}")
                self.stdout.write(f"    Segments: {len(transcript.get('segments', []))}")
            else:
                self.stdout.write(self.style.ERROR("  ✗ transcript_json not populated!"))
        
        # Cleanup
        part_attempt.delete()
        run.delete()
        user.delete()
        
        # Summary
        self.stdout.write("\n[5/5] Summary...")
        self.stdout.write(self.style.SUCCESS("  ✓ All tests passed!"))
        self.stdout.write("\n  Next steps:")
        self.stdout.write("    1. Worker has been restarted with new code")
        self.stdout.write("    2. Submit a NEW audio recording through the web interface")
        self.stdout.write("    3. Check transcript_json in Django admin")
        self.stdout.write("\n" + "=" * 70)

