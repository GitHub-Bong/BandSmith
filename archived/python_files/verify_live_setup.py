"""
Quick verification command to check if LIVE mode dependencies are available.

Usage:
    docker compose exec api python manage.py verify_live_setup
    docker compose exec worker python manage.py verify_live_setup
"""

from django.core.management.base import BaseCommand
import os


class Command(BaseCommand):
    help = 'Verify LIVE mode setup (Azure + GPT dependencies)'

    def handle(self, *args, **options):
        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("  LIVE MODE SETUP VERIFICATION"))
        self.stdout.write("=" * 70)
        
        # Check environment variables
        self.stdout.write("\n[1/4] Environment Variables:")
        azure_key = os.getenv('AZURE_SPEECH_KEY')
        azure_region = os.getenv('AZURE_SPEECH_REGION')
        openai_key = os.getenv('OPENAI_API_KEY')
        openai_model = os.getenv('OPENAI_MODEL', 'gpt-5-mini')
        speech_mode = os.getenv('BANDSMITH_SPEECH_MODE', 'MOCK')
        
        if azure_key:
            self.stdout.write(self.style.SUCCESS(f"  ✓ AZURE_SPEECH_KEY: {azure_key[:10]}..."))
        else:
            self.stdout.write(self.style.ERROR("  ✗ AZURE_SPEECH_KEY: NOT SET"))
        
        if azure_region:
            self.stdout.write(self.style.SUCCESS(f"  ✓ AZURE_SPEECH_REGION: {azure_region}"))
        else:
            self.stdout.write(self.style.ERROR("  ✗ AZURE_SPEECH_REGION: NOT SET"))
        
        if openai_key:
            self.stdout.write(self.style.SUCCESS(f"  ✓ OPENAI_API_KEY: {openai_key[:10]}..."))
        else:
            self.stdout.write(self.style.ERROR("  ✗ OPENAI_API_KEY: NOT SET"))
        
        self.stdout.write(f"  ✓ OPENAI_MODEL: {openai_model}")
        self.stdout.write(f"  ✓ BANDSMITH_SPEECH_MODE: {speech_mode}")
        
        # Check Python packages
        self.stdout.write("\n[2/4] Python Packages:")
        
        # Check requests
        try:
            import requests
            self.stdout.write(self.style.SUCCESS(f"  ✓ requests: {requests.__version__}"))
        except ImportError:
            self.stdout.write(self.style.ERROR("  ✗ requests: NOT INSTALLED"))
            self.stdout.write(self.style.WARNING("     Run: pip install requests"))
        
        # Check Azure SDK
        try:
            import azure.cognitiveservices.speech as speechsdk
            self.stdout.write(self.style.SUCCESS(f"  ✓ azure-cognitiveservices-speech: installed"))
        except ImportError:
            self.stdout.write(self.style.ERROR("  ✗ azure-cognitiveservices-speech: NOT INSTALLED"))
            self.stdout.write(self.style.WARNING("     Run: pip install azure-cognitiveservices-speech"))
        
        # Check OpenAI
        try:
            import openai
            self.stdout.write(self.style.SUCCESS(f"  ✓ openai: {openai.__version__}"))
        except ImportError:
            self.stdout.write(self.style.ERROR("  ✗ openai: NOT INSTALLED"))
            self.stdout.write(self.style.WARNING("     Run: pip install openai"))
        
        # Test imports from our modules
        self.stdout.write("\n[3/4] Module Imports:")
        try:
            from speaking.azure_adapter import assess_speaking, _download_audio_to_tempfile
            self.stdout.write(self.style.SUCCESS("  ✓ speaking.azure_adapter: imports OK"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ speaking.azure_adapter: {e}"))
        
        try:
            from speaking.llm_clients import OpenAIFeedbackClient
            self.stdout.write(self.style.SUCCESS("  ✓ speaking.llm_clients: imports OK"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"  ✗ speaking.llm_clients: {e}"))
        
        # Test runtime import check
        self.stdout.write("\n[4/4] Runtime Import Test:")
        try:
            # This simulates what happens in _download_audio_to_tempfile
            import requests as _requests
            self.stdout.write(self.style.SUCCESS("  ✓ Runtime requests import: SUCCESS"))
        except ImportError:
            self.stdout.write(self.style.ERROR("  ✗ Runtime requests import: FAILED"))
        
        # Summary
        self.stdout.write("\n" + "=" * 70)
        if speech_mode == 'LIVE':
            self.stdout.write(self.style.SUCCESS("  ✓ LIVE MODE IS ACTIVE"))
            self.stdout.write("  Ready to process audio with Azure + GPT")
        else:
            self.stdout.write(self.style.WARNING("  ⚠ MOCK MODE (set BANDSMITH_SPEECH_MODE=LIVE for real API calls)"))
        self.stdout.write("=" * 70)
        self.stdout.write("")





