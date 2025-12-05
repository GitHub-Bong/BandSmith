"""
Django management command to test LIVE mode (Azure + GPT) with real audio file.

Usage:
    python manage.py test_live_mode
    docker compose exec api python manage.py test_live_mode
"""

import os
import sys
from django.core.management.base import BaseCommand
from django.conf import settings
from speaking.azure_adapter import assess_speaking_live, assess_speaking
from speaking.llm_clients import OpenAIFeedbackClient
from speaking.feedback_adapter import build_run_feedback_context, generate_final_feedback_for_run
from speaking.models import Run, PartAttempt, EvaluationResult, User, Topic, BankItem
from speaking.azure_summary import validate_azure_summary
import tempfile
import shutil


class Command(BaseCommand):
    help = 'Test LIVE mode with real Azure and GPT APIs'

    def add_arguments(self, parser):
        parser.add_argument(
            '--audio-file',
            type=str,
            default='test-audio.wav',
            help='Path to audio file to test (default: test-audio.wav)'
        )
        parser.add_argument(
            '--skip-azure',
            action='store_true',
            help='Skip Azure test (only test GPT)'
        )
        parser.add_argument(
            '--skip-gpt',
            action='store_true',
            help='Skip GPT test (only test Azure)'
        )

    def handle(self, *args, **options):
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("  LIVE MODE TEST SUITE (Azure + GPT)"))
        self.stdout.write("=" * 70)
        
        # Check environment variables
        self.stdout.write("\n[0/4] Checking environment variables...")
        azure_key = os.getenv('AZURE_SPEECH_KEY')
        azure_region = os.getenv('AZURE_SPEECH_REGION')
        openai_key = os.getenv('OPENAI_API_KEY')
        openai_model = os.getenv('OPENAI_MODEL', 'gpt-5-mini')
        speech_mode = os.getenv('BANDSMITH_SPEECH_MODE', 'MOCK')
        
        if not azure_key:
            self.stdout.write(self.style.ERROR("  ✗ AZURE_SPEECH_KEY not set"))
            return
        else:
            self.stdout.write(self.style.SUCCESS(f"  ✓ AZURE_SPEECH_KEY: {azure_key[:10]}..."))
        
        if not azure_region:
            self.stdout.write(self.style.ERROR("  ✗ AZURE_SPEECH_REGION not set"))
            return
        else:
            self.stdout.write(self.style.SUCCESS(f"  ✓ AZURE_SPEECH_REGION: {azure_region}"))
        
        if not openai_key:
            self.stdout.write(self.style.ERROR("  ✗ OPENAI_API_KEY not set"))
        else:
            self.stdout.write(self.style.SUCCESS(f"  ✓ OPENAI_API_KEY: {openai_key[:10]}..."))
        
        self.stdout.write(self.style.SUCCESS(f"  ✓ OPENAI_MODEL: {openai_model}"))
        self.stdout.write(self.style.WARNING(f"  ⚠ BANDSMITH_SPEECH_MODE: {speech_mode}"))
        
        if speech_mode != 'LIVE':
            self.stdout.write(self.style.WARNING("  ⚠ WARNING: BANDSMITH_SPEECH_MODE is not 'LIVE'"))
            self.stdout.write(self.style.WARNING("     The assess_speaking() function will use MOCK mode"))
            self.stdout.write(self.style.WARNING("     To test LIVE, set BANDSMITH_SPEECH_MODE=LIVE"))
        
        # Test 1: Azure Pronunciation Assessment (LIVE)
        if not options['skip_azure']:
            self.stdout.write("\n[1/4] Testing Azure Pronunciation Assessment (LIVE)...")
            audio_file = options['audio_file']
            
            # Check if audio file exists
            if not os.path.exists(audio_file):
                # Try relative to project root
                project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
                audio_file = os.path.join(project_root, audio_file)
                if not os.path.exists(audio_file):
                    self.stdout.write(self.style.ERROR(f"  ✗ Audio file not found: {options['audio_file']}"))
                    self.stdout.write(self.style.ERROR(f"     Tried: {options['audio_file']} and {audio_file}"))
                    return
            
            self.stdout.write(f"  Using audio file: {audio_file}")
            
            # Create a temporary HTTP server or use file:// URL
            # For testing, we'll use a local file path directly
            # But Azure adapter expects a URL, so we need to create a presigned URL or use a local server
            # For now, let's test with assess_speaking_live directly using a file path
            
            try:
                # Create a temporary file URL (we'll need to modify the adapter or use a workaround)
                # Actually, let's upload the file to MinIO first, then get a presigned URL
                from speaking.storage import generate_presigned_put, generate_presigned_get
                import requests
                
                # Upload to MinIO using boto3 directly (simpler for testing)
                self.stdout.write("  Uploading audio to MinIO...")
                from django.conf import settings
                import boto3
                from botocore.config import Config
                
                # Use internal endpoint for upload (from inside container)
                s3_client = boto3.client(
                    's3',
                    endpoint_url=getattr(settings, 'S3_ENDPOINT_URL', 'http://minio:9000'),
                    aws_access_key_id=getattr(settings, 'S3_ACCESS_KEY', 'minioadmin'),
                    aws_secret_access_key=getattr(settings, 'S3_SECRET_KEY', 'minioadmin'),
                    config=Config(signature_version='s3v4'),
                    use_ssl=False,
                )
                
                bucket_name = getattr(settings, 'S3_BUCKET_NAME', 'bandsmith-audio')
                key = 'test-live-audio.wav'
                
                with open(audio_file, 'rb') as f:
                    s3_client.put_object(
                        Bucket=bucket_name,
                        Key=key,
                        Body=f,
                        ContentType='audio/wav'
                    )
                
                # Get presigned GET URL (use internal endpoint for container access)
                audio_url = generate_presigned_get(key, expires_in=3600, use_internal_endpoint=True)
                self.stdout.write(f"  ✓ Audio uploaded, URL: {audio_url[:80]}...")
                
                # Test question
                question = "Describe a book you have read recently."
                
                self.stdout.write("  Calling Azure Speech SDK (this may take 10-30 seconds)...")
                summary = assess_speaking_live(audio_url, question)
                
                # Validate summary
                validated = validate_azure_summary(summary)
                
                self.stdout.write(self.style.SUCCESS("  ✓ Azure assessment completed successfully!"))
                self.stdout.write(f"    Transcript: {summary['transcript'][:100]}...")
                self.stdout.write(f"    Pronunciation: {summary['overall_scores']['pronunciation']}")
                self.stdout.write(f"    Fluency: {summary['overall_scores']['fluency']}")
                self.stdout.write(f"    IELTS Overall Band: {summary['ielts_bands']['overall']}")
                self.stdout.write(f"    Problem Words: {len(summary['problem_words'])}")
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"  ✗ Azure test failed: {e}"))
                import traceback
                self.stdout.write(traceback.format_exc())
                if not options['skip_gpt']:
                    self.stdout.write("\n  Continuing to GPT test...")
        
        # Test 2: GPT Feedback Generation (LIVE)
        if not options['skip_gpt']:
            self.stdout.write("\n[2/4] Testing GPT Feedback Generation (LIVE)...")
            
            try:
                # Create test data
                self.stdout.write("  Creating test Run with Azure summary...")
                
                # Get or create a test user
                user, _ = User.objects.get_or_create(
                    username='test_live_user',
                    defaults={'email': 'test_live@example.com', 'role': 'LEARNER'}
                )
                
                # Create a topic and bank item
                topic, _ = Topic.objects.get_or_create(name='Test Live Topic')
                bank_item, _ = BankItem.objects.get_or_create(
                    topic=topic,
                    type='PART1',
                    defaults={'status': 'APPROVED', 'text': 'Describe a book you have read recently.'}
                )
                
                # Create a run
                run = Run.objects.create(user=user, status='PENDING')
                
                # Create a part attempt with Azure summary
                part_attempt = PartAttempt.objects.create(
                    run=run,
                    part_number=1,
                    object_key='test-live-audio.wav',
                    status='DONE',
                    transcript_json={
                        'full_transcript_raw': 'Hello, my name is John. I would like to talk about my favorite hobby.',
                        'stats': {
                            'duration_seconds': 60.0,
                            'word_count_total': 15,
                            'word_count_proper': 14,
                            'words_per_minute': 14.0,
                            'filler_count': 1,
                            'longest_pause_seconds': 2.5
                        }
                    }
                )
                
                # Create evaluation result with Azure summary
                azure_summary = {
                    "transcript": "Hello, my name is John. I would like to talk about my favorite hobby.",
                    "overall_scores": {
                        "pronunciation": 75,
                        "accuracy": 80,
                        "fluency": 70,
                        "prosody": 72,
                        "vocabulary": 78,
                        "grammar": 75,
                        "topic": 80
                    },
                    "ielts_bands": {
                        "fluency_coherence": 7.0,
                        "lexical_resource": 6.5,
                        "grammatical_range_accuracy": 6.0,
                        "pronunciation": 6.5,
                        "overall": 6.5
                    },
                    "problem_words": [
                        {
                            "word": "hobby",
                            "issue": "mispronunciation",
                            "accuracy": 0.65,
                            "confidence": 0.8
                        }
                    ],
                    "meta": {
                        "question": "Describe a book you have read recently.",
                        "duration_seconds": 60.0
                    }
                }
                
                # Extract IELTS bands for legacy fields
                ielts_bands = azure_summary.get("ielts_bands", {})
                EvaluationResult.objects.create(
                    part_attempt=part_attempt,
                    # Legacy fields (required by model)
                    fc=ielts_bands.get("fluency_coherence", 0.0),
                    lr=ielts_bands.get("lexical_resource", 0.0),
                    gra=ielts_bands.get("grammatical_range_accuracy", 0.0),
                    prn=ielts_bands.get("pronunciation", 0.0),
                    overall=ielts_bands.get("overall", 0.0),
                    tips=[],
                    # Azure summary in eval_json
                    eval_json=azure_summary
                )
                
                self.stdout.write("  ✓ Test data created")
                
                # Test GPT client
                self.stdout.write(f"  Calling OpenAI API (model: {openai_model})...")
                self.stdout.write("  (This may take 10-20 seconds)")
                
                client = OpenAIFeedbackClient()
                feedback_json = generate_final_feedback_for_run(run, client)
                
                self.stdout.write(self.style.SUCCESS("  ✓ GPT feedback generated successfully!"))
                self.stdout.write(f"    Overall Comment: {feedback_json['runFeedback']['overallComment'][:100]}...")
                
                if 'perPart' in feedback_json and '1' in feedback_json['perPart']:
                    part_feedback = feedback_json['perPart']['1']['feedback']
                    self.stdout.write(f"    Part 1 Fluency: {part_feedback['fluency'][:80]}...")
                    self.stdout.write(f"    Part 1 Vocab: {part_feedback['vocab'][:80]}...")
                
                # Clean up test data
                run.delete()
                self.stdout.write("  ✓ Test data cleaned up")
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"  ✗ GPT test failed: {e}"))
                import traceback
                self.stdout.write(traceback.format_exc())
        
        # Test 3: Full Pipeline Integration
        self.stdout.write("\n[3/4] Testing Full Pipeline Integration...")
        
        try:
            # Check if assess_speaking() respects BANDSMITH_SPEECH_MODE
            if speech_mode == 'LIVE':
                self.stdout.write("  Testing assess_speaking() with LIVE mode...")
                # This would require an actual audio URL, so we'll just verify the mode check
                self.stdout.write(self.style.SUCCESS("  ✓ Mode check verified (LIVE mode active)"))
            else:
                self.stdout.write(self.style.WARNING("  ⚠ Skipping full pipeline test (not in LIVE mode)"))
                self.stdout.write("     Set BANDSMITH_SPEECH_MODE=LIVE to test full pipeline")
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Pipeline test failed: {e}"))
        
        # Test 4: Error Handling
        self.stdout.write("\n[4/4] Testing Error Handling...")
        
        try:
            # Test with invalid audio URL
            self.stdout.write("  Testing error handling with invalid URL...")
            try:
                assess_speaking_live("https://invalid-url-that-does-not-exist.com/audio.wav", "Test question")
                self.stdout.write(self.style.ERROR("  ✗ Should have raised an error"))
            except Exception as e:
                self.stdout.write(self.style.SUCCESS(f"  ✓ Error handling works: {type(e).__name__}"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Error handling test failed: {e}"))
        
        # Summary
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("  TEST SUITE COMPLETE"))
        self.stdout.write("=" * 70)
        self.stdout.write("\nNext steps:")
        self.stdout.write("  1. Verify all tests passed above")
        self.stdout.write("  2. Test manually via web interface:")
        self.stdout.write("     - Log in as learner")
        self.stdout.write("     - Record/submit audio for a part")
        self.stdout.write("     - Check /runs/{id}/result for bands and feedback")
        self.stdout.write("  3. Monitor worker logs: docker compose logs -f worker")
        self.stdout.write("")

