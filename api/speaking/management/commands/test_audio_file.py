"""
Management command to test an audio file and get band scores.

Usage:
    python manage.py test_audio_file <audio_file_path> [--part PART] [--user USERNAME] [--question QUESTION]
    
Example:
    python manage.py test_audio_file /path/to/audio.wav --part 2
    docker compose exec api python manage.py test_audio_file /app/speaking-test-part2.wav --part 2
"""

import os
import sys
import time
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.conf import settings
from speaking.models import User, Run, PartAttempt, EvaluationResult, BankItem
from speaking.storage import ensure_bucket_exists, get_s3_client
from speaking.tasks import score_audio
from speaking.result_aggregator import build_run_result_payload
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Test an audio file and get band scores'

    def add_arguments(self, parser):
        parser.add_argument(
            'audio_file',
            type=str,
            help='Path to the audio file to test'
        )
        parser.add_argument(
            '--part',
            type=int,
            choices=[1, 2, 3],
            default=2,
            help='Part number (1, 2, or 3). Default: 2'
        )
        parser.add_argument(
            '--user',
            type=str,
            default='learner1',
            help='Username to use for the test (default: learner1). IMPORTANT: You must be logged in as this user to view results in the web UI.'
        )
        parser.add_argument(
            '--question',
            type=str,
            help='Question text to use (optional, will use random question if not provided)'
        )
        parser.add_argument(
            '--wait',
            type=int,
            default=60,
            help='Maximum time to wait for evaluation in seconds (default: 60)'
        )

    def handle(self, *args, **options):
        audio_file_path = options['audio_file']
        part_number = options['part']
        username = options['user']
        question_text = options.get('question')
        max_wait = options['wait']
        
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("  TEST AUDIO FILE - BAND SCORE CALCULATION"))
        self.stdout.write("=" * 70)
        
        # Check if audio file exists
        if not os.path.exists(audio_file_path):
            raise CommandError(f"Audio file not found: {audio_file_path}")
        
        # Get or create user
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            self.stdout.write(self.style.WARNING(f"User '{username}' not found. Creating..."))
            user = User.objects.create_user(
                username=username,
                password='test123',
                role='LEARNER'
            )
            self.stdout.write(self.style.SUCCESS(f"Created user: {username}"))
        
        # Ensure bucket exists
        try:
            ensure_bucket_exists()
        except Exception as e:
            raise CommandError(f"Failed to ensure bucket exists: {e}")
        
        # Get a question for Part 2
        if not question_text:
            part_type_map = {1: 'PART1', 2: 'PART2', 3: 'PART3'}
            part_type = part_type_map[part_number]
            
            bank_item = BankItem.objects.filter(
                type=part_type,
                status='APPROVED'
            ).order_by('?').first()
            
            if not bank_item:
                bank_item = BankItem.objects.filter(type=part_type).first()
            
            if not bank_item:
                raise CommandError(f"No questions found for Part {part_number}. Please add questions first.")
            
            question_text = bank_item.text
            self.stdout.write(f"\nUsing question: {question_text[:100]}...")
        else:
            bank_item = None
        
        # Create a Run
        with transaction.atomic():
            run = Run.objects.create(
                user=user,
                status='IN_PROGRESS'
            )
            self.stdout.write(f"\nCreated Run: {run.id}")
            
            # Upload audio file to MinIO
            object_key = f"u/{user.id}/r/{run.id}/p/{part_number}.wav"
            
            try:
                s3_client = get_s3_client()
                bucket_name = getattr(settings, 'S3_BUCKET_NAME', 'bandsmith-audio')
                
                self.stdout.write(f"Uploading audio file to MinIO...")
                s3_client.upload_file(
                    audio_file_path,
                    bucket_name,
                    object_key,
                    ExtraArgs={'ContentType': 'audio/wav'}
                )
                self.stdout.write(self.style.SUCCESS(f"✓ Uploaded to: {object_key}"))
            except Exception as e:
                raise CommandError(f"Failed to upload audio file: {e}")
            
            # Create PartAttempt
            part_attempt = PartAttempt.objects.create(
                run=run,
                part_number=part_number,
                object_key=object_key,
                status='QUEUED',
                bank_item=bank_item
            )
            self.stdout.write(f"Created PartAttempt: {part_attempt.id}")
        
        # Enqueue Celery task
        try:
            self.stdout.write("\nEnqueuing scoring task...")
            score_audio.delay(str(part_attempt.id))
            self.stdout.write(self.style.SUCCESS("✓ Task enqueued"))
        except Exception as e:
            raise CommandError(f"Failed to enqueue task: {e}")
        
        # Wait for evaluation to complete
        self.stdout.write(f"\nWaiting for evaluation (max {max_wait}s)...")
        start_time = time.time()
        check_interval = 2  # Check every 2 seconds
        
        while time.time() - start_time < max_wait:
            part_attempt.refresh_from_db()
            
            if part_attempt.status == 'DONE':
                self.stdout.write(self.style.SUCCESS("✓ Evaluation completed!"))
                break
            elif part_attempt.status == 'FAILED':
                raise CommandError("Evaluation failed. Check worker logs for details.")
            
            elapsed = int(time.time() - start_time)
            self.stdout.write(f"  Status: {part_attempt.status} (elapsed: {elapsed}s)", ending='\r')
            time.sleep(check_interval)
        else:
            # Timeout
            self.stdout.write(f"\n{self.style.WARNING('⚠ Evaluation still in progress. Showing current results...')}")
        
        # Get results
        part_attempt.refresh_from_db()
        
        if part_attempt.status != 'DONE':
            self.stdout.write(f"\n{self.style.ERROR('Evaluation not completed. Current status:')} {part_attempt.status}")
            self.stdout.write("Check worker logs for details:")
            self.stdout.write(f"  docker compose logs -f worker")
            return
        
        # Get evaluation result
        try:
            eval_result = part_attempt.evaluation_result
        except EvaluationResult.DoesNotExist:
            raise CommandError("Evaluation completed but no result found.")
        
        # Build result payload
        run_result = build_run_result_payload(run)
        
        # Display results
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("  RESULTS"))
        self.stdout.write("=" * 70)
        
        # Overall band score
        overall_band = run_result.get('overallBand')
        if overall_band:
            self.stdout.write(f"\n{self.style.SUCCESS('Overall Band Score:')} {overall_band:.1f}")
        else:
            self.stdout.write(f"\n{self.style.WARNING('Overall Band Score:')} Not available")
        
        # Part-specific results
        parts = run_result.get('parts', [])
        for part in parts:
            if part['n'] == part_number:
                bands = part.get('bands', {})
                self.stdout.write(f"\n{self.style.SUCCESS('Part ' + str(part_number) + ' Bands:')}")
                self.stdout.write(f"  Fluency & Coherence:    {bands.get('fluency', 'N/A'):.1f}" if bands.get('fluency') else "  Fluency & Coherence:    N/A")
                self.stdout.write(f"  Lexical Resource:       {bands.get('vocab', 'N/A'):.1f}" if bands.get('vocab') else "  Lexical Resource:       N/A")
                self.stdout.write(f"  Grammar Range:          {bands.get('grammar', 'N/A'):.1f}" if bands.get('grammar') else "  Grammar Range:          N/A")
                self.stdout.write(f"  Pronunciation:          {bands.get('pronunciation', 'N/A'):.1f}" if bands.get('pronunciation') else "  Pronunciation:          N/A")
                self.stdout.write(f"  Overall (Part):          {bands.get('overall', 'N/A'):.1f}" if bands.get('overall') else "  Overall (Part):          N/A")
                
                # Stats
                stats = part.get('stats', {})
                if stats:
                    self.stdout.write(f"\n{self.style.SUCCESS('Statistics:')}")
                    if stats.get('durationSeconds'):
                        self.stdout.write(f"  Duration: {stats['durationSeconds']:.1f} seconds")
                    if stats.get('wordsPerMinute'):
                        self.stdout.write(f"  Words per minute: {stats['wordsPerMinute']:.1f}")
                    if stats.get('wordCountTotal'):
                        self.stdout.write(f"  Total words: {stats['wordCountTotal']}")
        
        # Transcript
        transcript_json = part_attempt.transcript_json or {}
        if transcript_json.get('full_transcript_raw'):
            self.stdout.write(f"\n{self.style.SUCCESS('Transcript:')}")
            transcript = transcript_json['full_transcript_raw']
            # Wrap long transcript
            max_width = 70
            words = transcript.split()
            line = ""
            for word in words:
                if len(line + word) > max_width:
                    self.stdout.write(f"  {line}")
                    line = word + " "
                else:
                    line += word + " "
            if line:
                self.stdout.write(f"  {line}")
        
        # Feedback
        feedback = parts[0].get('feedback', {}) if parts else {}
        if any(feedback.values()):
            self.stdout.write(f"\n{self.style.SUCCESS('Feedback:')}")
            for criterion, text in feedback.items():
                if text:
                    self.stdout.write(f"\n  {criterion.capitalize()}:")
                    # Wrap long feedback
                    words = text.split()
                    line = ""
                    for word in words:
                        if len(line + word) > 65:
                            self.stdout.write(f"    {line}")
                            line = word + " "
                        else:
                            line += word + " "
                    if line:
                        self.stdout.write(f"    {line}")
        
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("  Test Complete!"))
        self.stdout.write("=" * 70)
        self.stdout.write(f"\nRun ID: {run.id}")
        self.stdout.write(f"PartAttempt ID: {part_attempt.id}")
        self.stdout.write(f"\n{self.style.WARNING('IMPORTANT:')} This run belongs to user: {self.style.SUCCESS(username)}")
        self.stdout.write(f"To view results in the web UI, you must be logged in as '{username}'")
        self.stdout.write(f"\nView full results at: http://localhost:3000/runs/{run.id}/result")
        self.stdout.write(f"\nOr log in as '{username}' and go to your profile to see all runs.")

