"""
Diagnostic command to check worker setup for LIVE mode.

Usage:
    docker compose exec worker python manage.py diagnose_worker
"""

from django.core.management.base import BaseCommand
import sys
import os


class Command(BaseCommand):
    help = 'Diagnose worker setup for LIVE mode'

    def handle(self, *args, **options):
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("  WORKER DIAGNOSTIC"))
        self.stdout.write("=" * 70)
        
        # Test 1: Check requests import
        self.stdout.write("\n[1] Testing requests import...")
        try:
            import requests
            self.stdout.write(self.style.SUCCESS(f"  ✓ requests imported: {requests.__version__}"))
        except ImportError as e:
            self.stdout.write(self.style.ERROR(f"  ✗ requests import failed: {e}"))
            return
        
        # Test 2: Check runtime import in function
        self.stdout.write("\n[2] Testing runtime import in _download_audio_to_tempfile...")
        try:
            sys.path.insert(0, '/app')
            from speaking.azure_adapter import _download_audio_to_tempfile
            import inspect
            source = inspect.getsource(_download_audio_to_tempfile)
            if 'import requests as _requests' in source:
                self.stdout.write(self.style.SUCCESS("  ✓ Function has runtime import"))
            else:
                self.stdout.write(self.style.ERROR("  ✗ Function does NOT have runtime import"))
                self.stdout.write(f"  Source preview: {source[:200]}...")
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Failed to check function: {e}"))
        
        # Test 3: Test actual import attempt
        self.stdout.write("\n[3] Testing actual runtime import...")
        try:
            import requests as _requests
            self.stdout.write(self.style.SUCCESS(f"  ✓ Runtime import works: {_requests.__version__}"))
        except ImportError as e:
            self.stdout.write(self.style.ERROR(f"  ✗ Runtime import failed: {e}"))
        
        # Test 4: Check environment
        self.stdout.write("\n[4] Checking environment...")
        mode = os.getenv('BANDSMITH_SPEECH_MODE', 'MOCK')
        self.stdout.write(f"  BANDSMITH_SPEECH_MODE: {mode}")
        azure_key = os.getenv('AZURE_SPEECH_KEY')
        if azure_key:
            self.stdout.write(f"  AZURE_SPEECH_KEY: {azure_key[:10]}...")
        else:
            self.stdout.write(self.style.ERROR("  AZURE_SPEECH_KEY: NOT SET"))
        
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write("")





