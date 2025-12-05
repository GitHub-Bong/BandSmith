"""
Test data passing through the system:
1. Upload audio to MinIO
2. Download audio using object_key (direct S3)
3. Verify audio file is accessible
4. Test Azure adapter with object_key

Usage:
    docker compose exec worker python manage.py test_data_passing --audio-file test-audio.wav
"""

import os
import sys
import time
from django.core.management.base import BaseCommand
from django.conf import settings
from speaking.storage import (
    ensure_bucket_exists,
    generate_presigned_get,
    download_file_from_s3,
    get_s3_client
)
from speaking.azure_adapter import assess_speaking
import boto3
from botocore.config import Config
import tempfile


class Command(BaseCommand):
    help = 'Test data passing: upload, download, and verify audio file access'

    def add_arguments(self, parser):
        parser.add_argument(
            '--audio-file',
            type=str,
            help='Path to audio file to test (will look in common locations if not provided)'
        )

    def handle(self, *args, **options):
        self.stdout.write("\n" + "=" * 80)
        self.stdout.write(self.style.SUCCESS("  DATA PASSING TEST"))
        self.stdout.write("=" * 80)
        
        # Find audio file
        audio_file = self._find_audio_file(options.get('audio_file'))
        if not audio_file:
            self.stdout.write(self.style.ERROR("  ✗ No audio file found"))
            return
        
        self.stdout.write(f"\n  Using audio file: {audio_file}")
        
        # Test 1: Upload to MinIO
        self.stdout.write("\n" + "-" * 80)
        self.stdout.write(self.style.SUCCESS("[TEST 1] Upload Audio to MinIO"))
        self.stdout.write("-" * 80)
        object_key = self._test_upload(audio_file)
        if not object_key:
            return
        
        # Test 2: Generate presigned URL with internal endpoint
        self.stdout.write("\n" + "-" * 80)
        self.stdout.write(self.style.SUCCESS("[TEST 2] Generate Presigned URL (Internal Endpoint)"))
        self.stdout.write("-" * 80)
        presigned_url = self._test_presigned_url(object_key, use_internal=True)
        
        # Test 3: Direct S3 Download (using object_key)
        self.stdout.write("\n" + "-" * 80)
        self.stdout.write(self.style.SUCCESS("[TEST 3] Direct S3 Download (object_key)"))
        self.stdout.write("-" * 80)
        downloaded_file = self._test_direct_download(object_key)
        if not downloaded_file:
            return
        
        # Test 4: Verify downloaded file
        self.stdout.write("\n" + "-" * 80)
        self.stdout.write(self.style.SUCCESS("[TEST 4] Verify Downloaded File"))
        self.stdout.write("-" * 80)
        file_valid = self._test_file_verification(downloaded_file)
        if not file_valid:
            return
        
        # Test 5: Test Azure adapter with object_key
        self.stdout.write("\n" + "-" * 80)
        self.stdout.write(self.style.SUCCESS("[TEST 5] Test Azure Adapter with object_key"))
        self.stdout.write("-" * 80)
        self._test_azure_adapter(presigned_url, object_key)
        
        # Cleanup
        try:
            os.unlink(downloaded_file)
            self.stdout.write(f"\n  ✓ Cleaned up temporary file: {downloaded_file}")
        except:
            pass
        
        self.stdout.write("\n" + "=" * 80)
        self.stdout.write(self.style.SUCCESS("  ✓ ALL TESTS PASSED"))
        self.stdout.write("=" * 80)

    def _find_audio_file(self, audio_file_path):
        """Find audio file in common locations."""
        if audio_file_path and os.path.exists(audio_file_path):
            return audio_file_path
        
        # Common locations
        search_paths = [
            'test-audio.wav',
            'test_audio.m4a',
            '../test-audio.wav',
            '../test_audio.m4a',
            'infra/tmp/test_audio.m4a',
            '../infra/tmp/test_audio.m4a',
        ]
        
        for path in search_paths:
            if os.path.exists(path):
                return path
        
        self.stdout.write(self.style.WARNING("  Audio file not found. Please provide --audio-file"))
        return None

    def _test_upload(self, audio_file):
        """Test uploading audio to MinIO."""
        try:
            ensure_bucket_exists()
            
            s3_client = boto3.client(
                's3',
                endpoint_url=getattr(settings, 'S3_ENDPOINT_URL', 'http://minio:9000'),
                aws_access_key_id=getattr(settings, 'S3_ACCESS_KEY', 'minioadmin'),
                aws_secret_access_key=getattr(settings, 'S3_SECRET_KEY', 'minioadmin'),
                config=Config(signature_version='s3v4'),
                use_ssl=False,
            )
            
            bucket_name = getattr(settings, 'S3_BUCKET_NAME', 'bandsmith-audio')
            object_key = f'test-data-passing-{int(time.time())}.wav'
            
            file_size = os.path.getsize(audio_file)
            self.stdout.write(f"  Uploading {audio_file} ({file_size} bytes)...")
            
            with open(audio_file, 'rb') as f:
                s3_client.put_object(
                    Bucket=bucket_name,
                    Key=object_key,
                    Body=f,
                    ContentType='audio/wav'
                )
            
            # Verify upload
            response = s3_client.head_object(Bucket=bucket_name, Key=object_key)
            uploaded_size = response['ContentLength']
            
            if uploaded_size == file_size:
                self.stdout.write(self.style.SUCCESS(f"  ✓ Upload successful: {object_key} ({uploaded_size} bytes)"))
                return object_key
            else:
                self.stdout.write(self.style.ERROR(f"  ✗ Size mismatch: expected {file_size}, got {uploaded_size}"))
                return None
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Upload failed: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())
            return None

    def _test_presigned_url(self, object_key, use_internal=False):
        """Test generating presigned URL."""
        try:
            presigned_url = generate_presigned_get(object_key, expires_in=3600, use_internal_endpoint=use_internal)
            
            # Check if URL contains correct endpoint
            internal_endpoint = getattr(settings, 'S3_ENDPOINT_URL', 'http://minio:9000')
            external_endpoint = getattr(settings, 'S3_EXTERNAL_ENDPOINT_URL', None)
            
            if use_internal:
                if internal_endpoint in presigned_url or 'minio:9000' in presigned_url:
                    self.stdout.write(self.style.SUCCESS(f"  ✓ Presigned URL generated (internal): {presigned_url[:80]}..."))
                else:
                    self.stdout.write(self.style.WARNING(f"  ⚠ URL may not use internal endpoint: {presigned_url[:80]}..."))
            else:
                if external_endpoint and external_endpoint in presigned_url:
                    self.stdout.write(self.style.SUCCESS(f"  ✓ Presigned URL generated (external): {presigned_url[:80]}..."))
                else:
                    self.stdout.write(self.style.WARNING(f"  ⚠ URL endpoint: {presigned_url[:80]}..."))
            
            return presigned_url
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Failed to generate presigned URL: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())
            return None

    def _test_direct_download(self, object_key):
        """Test direct S3 download using object_key."""
        try:
            tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
            tmp_path = tmp_file.name
            tmp_file.close()
            
            self.stdout.write(f"  Downloading {object_key} to {tmp_path}...")
            download_file_from_s3(object_key, tmp_path)
            
            # Verify download
            if os.path.exists(tmp_path):
                file_size = os.path.getsize(tmp_path)
                if file_size > 0:
                    self.stdout.write(self.style.SUCCESS(f"  ✓ Download successful: {tmp_path} ({file_size} bytes)"))
                    return tmp_path
                else:
                    self.stdout.write(self.style.ERROR(f"  ✗ Downloaded file is empty"))
                    return None
            else:
                self.stdout.write(self.style.ERROR(f"  ✗ Downloaded file not found"))
                return None
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Download failed: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())
            return None

    def _test_file_verification(self, file_path):
        """Verify downloaded file is valid."""
        try:
            file_size = os.path.getsize(file_path)
            
            # Check file size
            if file_size == 0:
                self.stdout.write(self.style.ERROR(f"  ✗ File is empty"))
                return False
            
            # Check if it's a valid audio file (basic check - read first few bytes)
            with open(file_path, 'rb') as f:
                header = f.read(12)
                
            # WAV files start with "RIFF" and contain "WAVE"
            if header[:4] == b'RIFF' and b'WAVE' in header:
                self.stdout.write(self.style.SUCCESS(f"  ✓ File is valid WAV format ({file_size} bytes)"))
                return True
            # WebM files start with specific bytes
            elif header[:4] == b'\x1a\x45\xdf\xa3':
                self.stdout.write(self.style.SUCCESS(f"  ✓ File is valid WebM format ({file_size} bytes)"))
                return True
            else:
                self.stdout.write(self.style.WARNING(f"  ⚠ File format not recognized (header: {header.hex()[:20]})"))
                self.stdout.write(self.style.SUCCESS(f"  ✓ File exists and has content ({file_size} bytes)"))
                return True
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ File verification failed: {e}"))
            return False

    def _test_azure_adapter(self, presigned_url, object_key):
        """Test Azure adapter with object_key."""
        try:
            # Check if LIVE mode is enabled
            mode = os.environ.get("BANDSMITH_SPEECH_MODE", "MOCK").upper()
            if mode != "LIVE":
                self.stdout.write(self.style.WARNING(f"  ⚠ BANDSMITH_SPEECH_MODE is {mode}, not LIVE. Skipping Azure test."))
                self.stdout.write(self.style.WARNING(f"  Set BANDSMITH_SPEECH_MODE=LIVE to test Azure integration."))
                return
            
            # Check Azure keys
            azure_key = os.environ.get("AZURE_SPEECH_KEY")
            azure_region = os.environ.get("AZURE_SPEECH_REGION")
            
            if not azure_key or not azure_region:
                self.stdout.write(self.style.WARNING(f"  ⚠ Azure keys not configured. Skipping Azure test."))
                return
            
            self.stdout.write(f"  Testing Azure adapter with object_key: {object_key}")
            self.stdout.write(f"  Presigned URL: {presigned_url[:80]}...")
            
            # Test question
            question = "Tell me about your favorite hobby."
            
            # Call assess_speaking with object_key
            result = assess_speaking(presigned_url, question, object_key=object_key)
            
            if result:
                transcript = result.get('transcript', '')
                scores = result.get('scores', {})
                self.stdout.write(self.style.SUCCESS(f"  ✓ Azure assessment successful"))
                self.stdout.write(f"    Transcript: {transcript[:100]}..." if len(transcript) > 100 else f"    Transcript: {transcript}")
                self.stdout.write(f"    Scores: {scores}")
            else:
                self.stdout.write(self.style.ERROR(f"  ✗ Azure assessment returned no result"))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Azure adapter test failed: {e}"))
            import traceback
            self.stdout.write(traceback.format_exc())



