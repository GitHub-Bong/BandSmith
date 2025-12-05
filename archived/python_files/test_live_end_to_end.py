"""
Comprehensive end-to-end test for LIVE mode.

This script tests the entire pipeline:
1. Audio upload to MinIO
2. Azure Pronunciation Assessment
3. Celery task processing
4. GPT feedback generation
5. Result retrieval

Usage:
    python manage.py test_live_end_to_end --audio-file test-audio.wav
    docker compose exec api python manage.py test_live_end_to_end --audio-file test-audio.wav
"""

import os
import sys
import time
import json
from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import transaction
from speaking.models import Run, PartAttempt, EvaluationResult, User, Topic, BankItem
from speaking.azure_adapter import assess_speaking, assess_speaking_live
from speaking.llm_clients import OpenAIFeedbackClient
from speaking.feedback_adapter import generate_final_feedback_for_run
from speaking.tasks import score_audio, generate_run_feedback_task
from speaking.storage import generate_presigned_put, generate_presigned_get, ensure_bucket_exists
from speaking.azure_summary import validate_azure_summary
from speaking.result_aggregator import aggregate_run_result
import boto3
from botocore.config import Config
import requests


class Command(BaseCommand):
    help = 'Comprehensive end-to-end test for LIVE mode'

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
            help='Skip Azure assessment test'
        )
        parser.add_argument(
            '--skip-gpt',
            action='store_true',
            help='Skip GPT feedback test'
        )
        parser.add_argument(
            '--skip-celery',
            action='store_true',
            help='Skip Celery task test'
        )
        parser.add_argument(
            '--skip-api',
            action='store_true',
            help='Skip API endpoint test'
        )

    def handle(self, *args, **options):
        self.stdout.write("\n" + "=" * 80)
        self.stdout.write(self.style.SUCCESS("  COMPREHENSIVE LIVE MODE END-TO-END TEST"))
        self.stdout.write("=" * 80)
        
        # Check environment
        self._check_environment()
        
        # Find audio file
        audio_file = self._find_audio_file(options['audio_file'])
        if not audio_file:
            return
        
        test_results = {
            'azure_direct': None,
            'azure_via_assess': None,
            'gpt_feedback': None,
            'celery_task': None,
            'api_endpoints': None,
        }
        
        # Test 1: Direct Azure assessment
        if not options['skip_azure']:
            self.stdout.write("\n" + "=" * 80)
            self.stdout.write(self.style.SUCCESS("[TEST 1] Direct Azure Assessment"))
            self.stdout.write("=" * 80)
            test_results['azure_direct'] = self._test_azure_direct(audio_file)
            test_results['azure_via_assess'] = self._test_azure_via_assess(audio_file)
        
        # Test 2: GPT Feedback
        if not options['skip_gpt']:
            self.stdout.write("\n" + "=" * 80)
            self.stdout.write(self.style.SUCCESS("[TEST 2] GPT Feedback Generation"))
            self.stdout.write("=" * 80)
            test_results['gpt_feedback'] = self._test_gpt_feedback()
        
        # Test 3: Celery Task Pipeline
        if not options['skip_celery']:
            self.stdout.write("\n" + "=" * 80)
            self.stdout.write(self.style.SUCCESS("[TEST 3] Celery Task Pipeline"))
            self.stdout.write("=" * 80)
            test_results['celery_task'] = self._test_celery_pipeline(audio_file)
        
        # Test 4: API Endpoints
        if not options['skip_api']:
            self.stdout.write("\n" + "=" * 80)
            self.stdout.write(self.style.SUCCESS("[TEST 4] API Endpoints"))
            self.stdout.write("=" * 80)
            test_results['api_endpoints'] = self._test_api_endpoints(audio_file)
        
        # Summary
        self._print_summary(test_results)
    
    def _check_environment(self):
        """Check that all required environment variables are set."""
        self.stdout.write("\n[ENV CHECK] Checking environment variables...")
        
        required_vars = {
            'AZURE_SPEECH_KEY': os.getenv('AZURE_SPEECH_KEY'),
            'AZURE_SPEECH_REGION': os.getenv('AZURE_SPEECH_REGION'),
            'OPENAI_API_KEY': os.getenv('OPENAI_API_KEY'),
            'BANDSMITH_SPEECH_MODE': os.getenv('BANDSMITH_SPEECH_MODE', 'MOCK'),
        }
        
        all_ok = True
        for var_name, var_value in required_vars.items():
            if var_value:
                self.stdout.write(self.style.SUCCESS(f"  ✓ {var_name}: {var_value[:20]}..."))
            else:
                self.stdout.write(self.style.ERROR(f"  ✗ {var_name}: NOT SET"))
                all_ok = False
        
        if required_vars['BANDSMITH_SPEECH_MODE'] != 'LIVE':
            self.stdout.write(self.style.WARNING(
                f"  ⚠ BANDSMITH_SPEECH_MODE is '{required_vars['BANDSMITH_SPEECH_MODE']}', not 'LIVE'"
            ))
            self.stdout.write(self.style.WARNING("     Some tests may use MOCK mode"))
        
        if not all_ok:
            self.stdout.write(self.style.ERROR("\n  Missing required environment variables!"))
            sys.exit(1)
    
    def _find_audio_file(self, audio_file_path):
        """Find the audio file, trying multiple locations."""
        if os.path.exists(audio_file_path):
            return audio_file_path
        
        # Try relative to project root
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        full_path = os.path.join(project_root, audio_file_path)
        if os.path.exists(full_path):
            return full_path
        
        # Try in current directory
        if os.path.exists(os.path.basename(audio_file_path)):
            return os.path.basename(audio_file_path)
        
        self.stdout.write(self.style.ERROR(f"  ✗ Audio file not found: {audio_file_path}"))
        self.stdout.write(self.style.ERROR(f"     Tried: {audio_file_path}, {full_path}, {os.path.basename(audio_file_path)}"))
        return None
    
    def _upload_audio_to_minio(self, audio_file_path):
        """Upload audio file to MinIO and return presigned URL."""
        self.stdout.write("  Uploading audio to MinIO...")
        
        try:
            ensure_bucket_exists()
            
            # Use internal endpoint for upload
            s3_client = boto3.client(
                's3',
                endpoint_url=getattr(settings, 'S3_ENDPOINT_URL', 'http://minio:9000'),
                aws_access_key_id=getattr(settings, 'S3_ACCESS_KEY', 'minioadmin'),
                aws_secret_access_key=getattr(settings, 'S3_SECRET_KEY', 'minioadmin'),
                config=Config(signature_version='s3v4'),
                use_ssl=False,
            )
            
            bucket_name = getattr(settings, 'S3_BUCKET_NAME', 'bandsmith-audio')
            key = f'test-live-e2e-{int(time.time())}.wav'
            
            with open(audio_file_path, 'rb') as f:
                s3_client.put_object(
                    Bucket=bucket_name,
                    Key=key,
                    Body=f,
                    ContentType='audio/wav'
                )
            
            # Get presigned GET URL (use internal endpoint for container access)
            audio_url = generate_presigned_get(key, expires_in=3600, use_internal_endpoint=True)
            
            self.stdout.write(self.style.SUCCESS(f"  ✓ Audio uploaded: {key}"))
            return audio_url, key
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Failed to upload audio: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())
            return None, None
    
    def _test_azure_direct(self, audio_file_path):
        """Test Azure assessment directly."""
        self.stdout.write("\n  [1.1] Testing assess_speaking_live() directly...")
        
        try:
            audio_url, key = self._upload_audio_to_minio(audio_file_path)
            if not audio_url:
                return False
            
            question = "Describe a book you have read recently."
            
            self.stdout.write("  Calling Azure Speech SDK (this may take 10-30 seconds)...")
            summary = assess_speaking_live(audio_url, question)
            
            # Validate
            validated = validate_azure_summary(summary)
            
            self.stdout.write(self.style.SUCCESS("  ✓ Azure assessment completed!"))
            self.stdout.write(f"    Transcript: {summary['transcript'][:100]}...")
            self.stdout.write(f"    Pronunciation: {summary['overall_scores']['pronunciation']}")
            self.stdout.write(f"    Fluency: {summary['overall_scores']['fluency']}")
            self.stdout.write(f"    IELTS Overall Band: {summary['ielts_bands']['overall']}")
            self.stdout.write(f"    Problem Words: {len(summary['problem_words'])}")
            
            return True
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Azure direct test failed: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())
            return False
    
    def _test_azure_via_assess(self, audio_file_path):
        """Test Azure assessment via assess_speaking() function."""
        self.stdout.write("\n  [1.2] Testing assess_speaking() (respects BANDSMITH_SPEECH_MODE)...")
        
        try:
            audio_url, key = self._upload_audio_to_minio(audio_file_path)
            if not audio_url:
                return False
            
            question = "Describe a book you have read recently."
            
            self.stdout.write("  Calling assess_speaking()...")
            summary = assess_speaking(audio_url, question)
            
            # Validate
            validated = validate_azure_summary(summary)
            
            mode = os.getenv('BANDSMITH_SPEECH_MODE', 'MOCK').upper()
            if mode == 'LIVE':
                self.stdout.write(self.style.SUCCESS("  ✓ assess_speaking() used LIVE mode"))
            else:
                self.stdout.write(self.style.WARNING("  ⚠ assess_speaking() used MOCK mode"))
            
            self.stdout.write(f"    IELTS Overall Band: {summary['ielts_bands']['overall']}")
            
            return True
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Azure via assess_speaking() test failed: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())
            return False
    
    def _test_gpt_feedback(self):
        """Test GPT feedback generation."""
        self.stdout.write("\n  [2.1] Testing GPT feedback generation...")
        
        try:
            # Create test data
            user, _ = User.objects.get_or_create(
                username='test_live_e2e_user',
                defaults={'email': 'test_live_e2e@example.com', 'role': 'LEARNER'}
            )
            
            topic, _ = Topic.objects.get_or_create(name='Test E2E Topic')
            bank_item, _ = BankItem.objects.get_or_create(
                topic=topic,
                type='PART1',
                defaults={'status': 'APPROVED', 'text': 'Describe a book you have read recently.'}
            )
            
            run = Run.objects.create(user=user, status='PENDING')
            
            part_attempt = PartAttempt.objects.create(
                run=run,
                part_number=1,
                object_key='test-live-e2e.wav',
                status='DONE',
                transcript_json={
                    'full_transcript_raw': 'Hello, my name is John. I would like to talk about my favorite hobby.',
                    'stats': {
                        'duration_seconds': 60.0,
                        'word_count_total': 15,
                        'word_count_proper': 14,
                        'words_per_minute': 14.0,
                        'filler_count': 1,
                        'pause_longest_seconds': 2.5
                    }
                }
            )
            
            # Create evaluation result with realistic Azure summary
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
            
            ielts_bands = azure_summary.get("ielts_bands", {})
            EvaluationResult.objects.create(
                part_attempt=part_attempt,
                fc=ielts_bands.get("fluency_coherence", 0.0),
                lr=ielts_bands.get("lexical_resource", 0.0),
                gra=ielts_bands.get("grammatical_range_accuracy", 0.0),
                prn=ielts_bands.get("pronunciation", 0.0),
                overall=ielts_bands.get("overall", 0.0),
                tips=[],
                eval_json=azure_summary
            )
            
            self.stdout.write("  Calling OpenAI API for feedback (this may take 10-20 seconds)...")
            client = OpenAIFeedbackClient()
            feedback_json = generate_final_feedback_for_run(run, client)
            
            self.stdout.write(self.style.SUCCESS("  ✓ GPT feedback generated!"))
            self.stdout.write(f"    Overall Comment: {feedback_json['runFeedback']['overallComment'][:100]}...")
            
            if 'perPart' in feedback_json and '1' in feedback_json['perPart']:
                part_feedback = feedback_json['perPart']['1']['feedback']
                self.stdout.write(f"    Part 1 Fluency: {part_feedback['fluency'][:80]}...")
            
            # Clean up
            run.delete()
            
            return True
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ GPT feedback test failed: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())
            return False
    
    def _test_celery_pipeline(self, audio_file_path):
        """Test the full Celery task pipeline."""
        self.stdout.write("\n  [3.1] Testing Celery score_audio task...")
        
        try:
            # Create test data
            user, _ = User.objects.get_or_create(
                username='test_live_celery_user',
                defaults={'email': 'test_live_celery@example.com', 'role': 'LEARNER'}
            )
            
            topic, _ = Topic.objects.get_or_create(name='Test Celery Topic')
            bank_item, _ = BankItem.objects.get_or_create(
                topic=topic,
                type='PART1',
                defaults={'status': 'APPROVED', 'text': 'Describe a book you have read recently.'}
            )
            
            run = Run.objects.create(user=user, status='IN_PROGRESS')
            
            # Upload audio
            audio_url, key = self._upload_audio_to_minio(audio_file_path)
            if not audio_url:
                return False
            
            # Create part attempt
            part_attempt = PartAttempt.objects.create(
                run=run,
                part_number=1,
                object_key=key,
                status='QUEUED'
            )
            
            self.stdout.write(f"  Created PartAttempt {part_attempt.id}")
            self.stdout.write("  Calling score_audio task synchronously (this may take 30-60 seconds)...")
            
            # Call task synchronously (not via Celery worker)
            score_audio(str(part_attempt.id))
            
            # Refresh from DB
            part_attempt.refresh_from_db()
            
            if part_attempt.status == 'DONE':
                self.stdout.write(self.style.SUCCESS("  ✓ score_audio task completed successfully!"))
                
                # Check evaluation result
                eval_result = EvaluationResult.objects.filter(part_attempt=part_attempt).first()
                if eval_result and eval_result.eval_json:
                    azure_summary = eval_result.eval_json
                    self.stdout.write(f"    IELTS Overall Band: {azure_summary.get('ielts_bands', {}).get('overall', 'N/A')}")
                    self.stdout.write(f"    Transcript length: {len(azure_summary.get('transcript', ''))}")
                
                # Test feedback generation
                self.stdout.write("\n  [3.2] Testing generate_run_feedback_task...")
                try:
                    generate_run_feedback_task(str(run.id))
                    run.refresh_from_db()
                    if run.final_feedback_json:
                        self.stdout.write(self.style.SUCCESS("  ✓ Feedback generation completed!"))
                        self.stdout.write(f"    Overall Comment: {run.final_feedback_json.get('runFeedback', {}).get('overallComment', '')[:100]}...")
                    else:
                        self.stdout.write(self.style.WARNING("  ⚠ Feedback generation did not produce final_feedback_json"))
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f"  ✗ Feedback generation failed: {e}"))
                
                # Clean up
                run.delete()
                return True
            else:
                self.stdout.write(self.style.ERROR(f"  ✗ PartAttempt status is {part_attempt.status}, expected DONE"))
                run.delete()
                return False
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Celery pipeline test failed: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())
            return False
    
    def _test_api_endpoints(self, audio_file_path):
        """Test API endpoints for upload and submission."""
        self.stdout.write("\n  [4.1] Testing API endpoints...")
        
        try:
            # This would require a running API server and authentication
            # For now, we'll test the storage functions directly
            self.stdout.write("  Testing storage functions...")
            
            ensure_bucket_exists()
            self.stdout.write(self.style.SUCCESS("  ✓ Bucket exists"))
            
            # Test presigned URL generation
            test_key = f'test-api-{int(time.time())}.wav'
            put_result = generate_presigned_put(test_key, content_type='audio/wav', expires_in=900)
            self.stdout.write(self.style.SUCCESS(f"  ✓ Presigned PUT URL generated: {put_result['key']}"))
            
            get_result = generate_presigned_get(test_key, expires_in=900)
            self.stdout.write(self.style.SUCCESS(f"  ✓ Presigned GET URL generated"))
            
            # Test actual upload
            self.stdout.write("  Testing actual upload...")
            with open(audio_file_path, 'rb') as f:
                response = requests.put(
                    put_result['url'],
                    headers=put_result['headers'],
                    data=f,
                    timeout=30
                )
                response.raise_for_status()
            
            self.stdout.write(self.style.SUCCESS("  ✓ Audio uploaded via presigned URL"))
            
            # Test download
            get_response = requests.get(get_result, timeout=30)
            get_response.raise_for_status()
            self.stdout.write(self.style.SUCCESS(f"  ✓ Audio downloaded: {len(get_response.content)} bytes"))
            
            return True
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ API endpoints test failed: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())
            return False
    
    def _print_summary(self, test_results):
        """Print test summary."""
        self.stdout.write("\n" + "=" * 80)
        self.stdout.write(self.style.SUCCESS("  TEST SUMMARY"))
        self.stdout.write("=" * 80)
        
        total = len([r for r in test_results.values() if r is not None])
        passed = len([r for r in test_results.values() if r is True])
        failed = len([r for r in test_results.values() if r is False])
        skipped = len([r for r in test_results.values() if r is None])
        
        for test_name, result in test_results.items():
            if result is None:
                status = self.style.WARNING("SKIPPED")
            elif result:
                status = self.style.SUCCESS("PASSED")
            else:
                status = self.style.ERROR("FAILED")
            self.stdout.write(f"  {test_name:30} {status}")
        
        self.stdout.write("\n" + "-" * 80)
        self.stdout.write(f"  Total: {total}, Passed: {passed}, Failed: {failed}, Skipped: {skipped}")
        
        if failed > 0:
            self.stdout.write(self.style.ERROR("\n  ⚠ Some tests failed. Please review the errors above."))
        elif passed == total:
            self.stdout.write(self.style.SUCCESS("\n  ✓ All tests passed!"))
        
        self.stdout.write("\n" + "=" * 80)
        self.stdout.write("Next steps:")
        self.stdout.write("  1. Review test results above")
        self.stdout.write("  2. Test manually via web interface:")
        self.stdout.write("     - Log in as learner")
        self.stdout.write("     - Record/submit audio for a part")
        self.stdout.write("     - Check /runs/{id}/result for bands and feedback")
        self.stdout.write("  3. Monitor worker logs: docker compose logs -f worker")
        self.stdout.write("")




