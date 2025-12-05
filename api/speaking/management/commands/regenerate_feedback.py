"""
Management command to manually regenerate feedback for a run.

Usage:
    python manage.py regenerate_feedback <run_id>

This will:
1. Clear existing final_feedback_json
2. Regenerate feedback for all parts with evaluation results
3. Save the new feedback

Useful for debugging or fixing runs where feedback is incomplete.
"""

from django.core.management.base import BaseCommand, CommandError
from speaking.models import Run, PartAttempt
from speaking.tasks import generate_run_feedback_task
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Manually regenerate feedback for a run'

    def add_arguments(self, parser):
        parser.add_argument(
            'run_id',
            type=str,
            help='UUID of the Run to regenerate feedback for'
        )
        parser.add_argument(
            '--async',
            action='store_true',
            dest='async_mode',
            help='Enqueue as Celery task instead of running synchronously'
        )

    def handle(self, *args, **options):
        run_id = options['run_id']
        async_mode = options['async_mode']

        try:
            run = Run.objects.get(id=run_id)
        except Run.DoesNotExist:
            raise CommandError(f'Run {run_id} not found')

        # Check which parts have evaluation results
        parts_with_results = PartAttempt.objects.filter(
            run=run,
            evaluation_result__isnull=False
        ).values_list('part_number', flat=True).distinct().order_by('part_number')

        parts_list = list(parts_with_results)
        
        if not parts_list:
            raise CommandError(f'Run {run_id} has no parts with evaluation results')

        self.stdout.write(
            self.style.SUCCESS(
                f'Run {run_id} has evaluation results for parts: {parts_list}'
            )
        )

        # Check existing feedback
        if run.final_feedback_json:
            existing_parts = set(
                int(k) for k in run.final_feedback_json.get("perPart", {}).keys()
                if k.isdigit()
            )
            self.stdout.write(
                f'Existing feedback covers parts: {sorted(existing_parts)}'
            )
            
            missing = set(parts_list) - existing_parts
            if missing:
                self.stdout.write(
                    self.style.WARNING(
                        f'Missing feedback for parts: {sorted(missing)}'
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        'All parts have feedback. Regenerating anyway...'
                    )
                )
        else:
            self.stdout.write('No existing feedback found.')

        # Clear existing feedback
        run.final_feedback_json = None
        run.save(update_fields=["final_feedback_json"])
        self.stdout.write(self.style.SUCCESS('Cleared existing feedback'))

        # Generate new feedback
        if async_mode:
            self.stdout.write('Enqueuing feedback generation as Celery task...')
            generate_run_feedback_task.delay(str(run.id))
            self.stdout.write(
                self.style.SUCCESS(
                    'Feedback generation task enqueued. Check logs for progress.'
                )
            )
        else:
            self.stdout.write('Generating feedback synchronously...')
            try:
                # Create a mock task instance to call the function directly
                from speaking.feedback_adapter import generate_final_feedback_for_run
                from speaking.llm_clients import OpenAIFeedbackClient
                from django.db import transaction
                
                client = OpenAIFeedbackClient()
                feedback_json = generate_final_feedback_for_run(run, client)
                
                with transaction.atomic():
                    run.final_feedback_json = feedback_json
                    run.save(update_fields=["final_feedback_json"])
                
                self.stdout.write(
                    self.style.SUCCESS('Feedback generated successfully!')
                )
                
                # Verify result
                run.refresh_from_db()
                if run.final_feedback_json:
                    new_parts = set(
                        int(k) for k in run.final_feedback_json.get("perPart", {}).keys()
                        if k.isdigit()
                    )
                    self.stdout.write(
                        f'New feedback covers parts: {sorted(new_parts)}'
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR('Feedback generation completed but no feedback was saved!')
                    )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error generating feedback: {e}')
                )
                import traceback
                self.stdout.write(traceback.format_exc())
                raise

