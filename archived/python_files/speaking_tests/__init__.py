"""
Tests for BandSmith speaking backend.

Test modules:
- test_transcript.py: SRT → transcript_json + stats (P2-2).
- test_evaluation_adapter.py: GPT scoring adapter (P2-3).
- test_scoring_pipeline.py: Celery scoring pipeline integration.
- test_kb_retrieval.py: Knowledge Base retrieval (P2-4).
- test_views.py: API endpoint tests (auth, runs, RBAC, etc.).

Run all tests with:
    python manage.py test

Or run specific test modules:
    python manage.py test speaking.tests.test_transcript
    python manage.py test speaking.tests.test_evaluation_adapter
    python manage.py test speaking.tests.test_scoring_pipeline
    python manage.py test speaking.tests.test_kb_retrieval
    python manage.py test speaking.tests.test_views

Or if pytest is configured:
    pytest
    pytest speaking/tests/test_transcript.py
    pytest speaking/tests/test_evaluation_adapter.py
    pytest speaking/tests/test_scoring_pipeline.py
    pytest speaking/tests/test_kb_retrieval.py
    pytest speaking/tests/test_views.py
"""

