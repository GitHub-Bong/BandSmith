"""
Management command to check for runs with incomplete feedback and fix them.

Usage:
    python manage.py check_and_fix_feedback [--fix] [--run-id RUN_ID]

This will:
1. Find all runs with evaluation results but incomplete feedback
2. Optionally fix them by regenerating feedback

Useful for identifying and fixing runs where feedback generation failed or was incomplete.
"""

from django.core.management.base import BaseCommand, CommandError
from speaking.models import Run, PartAttempt
from speaking.tasks import generate_run_feedback_task
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Check for runs with incomplete feedback and optionally fix them'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fix',
            action='store_true',
            help='Actually fix the issues (regenerate feedback)'
        )
        parser.add_argument(
            '--run-id',
            type=str,
            help='Check only a specific run ID'
        )
        parser.add_argument(
            '--async',
            action='store_true',
            dest='async_mode',
            help='Enqueue as Celery task instead of running synchronously'
        )

    def handle(self, *args, **options):
        fix_mode = options['fix']
        run_id = options.get('run_id')
        async_mode = options['async_mode']

        if run_id:
            runs = Run.objects.filter(id=run_id)
            if not runs.exists():
                raise CommandError(f'Run {run_id} not found')
        else:
            # Find all runs with at least one evaluation result
            runs = Run.objects.filter(
                part_attempts__evaluation_result__isnull=False
            ).distinct()

        issues_found = []
        fixed_count = 0

        for run in runs:
            # Check which parts have evaluation results
            parts_with_results = PartAttempt.objects.filter(
                run=run,
                evaluation_result__isnull=False
            ).values_list('part_number', flat=True).distinct()

            parts_list = sorted(parts_with_results)
            
            if not parts_list:
                continue

            # Check feedback
            if not run.final_feedback_json:
                issue = {
                    'run_id': str(run.id),
                    'parts_with_results': parts_list,
                    'feedback_parts': [],
                    'issue': 'No feedback at all'
                }
                issues_found.append(issue)
                
                if fix_mode:
                    self.stdout.write(
                        f'\nFixing Run {run.id} (no feedback, parts: {parts_list})...'
                    )
                    self._regenerate_feedback(run, parts_list, async_mode)
                    fixed_count += 1
            else:
                feedback_parts = sorted([
                    int(k) for k in run.final_feedback_json.get("perPart", {}).keys()
                    if k.isdigit()
                ])
                
                missing = set(parts_list) - set(feedback_parts)
                if missing:
                    issue = {
                        'run_id': str(run.id),
                        'parts_with_results': parts_list,
                        'feedback_parts': feedback_parts,
                        'missing_parts': sorted(missing),
                        'issue': f'Missing feedback for parts: {sorted(missing)}'
                    }
                    issues_found.append(issue)
                    
                    if fix_mode:
                        self.stdout.write(
                            f'\nFixing Run {run.id} '
                            f'(parts with results: {parts_list}, '
                            f'feedback covers: {feedback_parts}, '
                            f'missing: {sorted(missing)})...'
                        )
                        self._regenerate_feedback(run, parts_list, async_mode)
                        fixed_count += 1

        # Report results
        self.stdout.write('\n' + '='*60)
        self.stdout.write('FEEDBACK CHECK RESULTS')
        self.stdout.write('='*60)
        
        if not issues_found:
            self.stdout.write(self.style.SUCCESS('\n✓ No issues found! All runs have complete feedback.'))
        else:
            self.stdout.write(f'\nFound {len(issues_found)} run(s) with incomplete feedback:\n')
            for issue in issues_found:
                self.stdout.write(f"  Run {issue['run_id']}:")
                self.stdout.write(f"    Parts with results: {issue['parts_with_results']}")
                if issue.get('feedback_parts'):
                    self.stdout.write(f"    Feedback covers: {issue['feedback_parts']}")
                self.stdout.write(f"    Issue: {issue['issue']}")
                self.stdout.write('')
            
            if fix_mode:
                self.stdout.write(
                    self.style.SUCCESS(f'\n✓ Fixed {fixed_count} run(s)!')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        '\nRun with --fix to automatically regenerate feedback for these runs.'
                    )
                )

    def _regenerate_feedback(self, run, parts_list, async_mode):
        """Helper to regenerate feedback for a run."""
        # Clear existing feedback
        run.final_feedback_json = None
        run.save(update_fields=["final_feedback_json"])
        
        if async_mode:
            generate_run_feedback_task.delay(str(run.id))
            self.stdout.write(f'  → Feedback generation task enqueued')
        else:
            try:
                from speaking.feedback_adapter import generate_final_feedback_for_run
                from speaking.llm_clients import OpenAIFeedbackClient
                from django.db import transaction
                
                client = OpenAIFeedbackClient()
                feedback_json = generate_final_feedback_for_run(run, client)
                
                with transaction.atomic():
                    run.final_feedback_json = feedback_json
                    run.save(update_fields=["final_feedback_json"])
                
                # Verify
                run.refresh_from_db()
                if run.final_feedback_json:
                    new_parts = sorted([
                        int(k) for k in run.final_feedback_json.get("perPart", {}).keys()
                        if k.isdigit()
                    ])
                    if set(new_parts) == set(parts_list):
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'  → Feedback regenerated successfully! '
                                f'Now covers parts: {new_parts}'
                            )
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(
                                f'  → Feedback regenerated but mismatch! '
                                f'Expected: {parts_list}, Got: {new_parts}'
                            )
                        )
                else:
                    self.stdout.write(
                        self.style.ERROR('  → Feedback generation failed!')
                    )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'  → Error: {e}')
                )


