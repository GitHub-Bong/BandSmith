"""
Management command to verify that all PartAttempts are included in feedback generation.

Usage:
    python manage.py verify_feedback_data <run_id>

This will:
1. List all PartAttempts with evaluation results for the run
2. Show which questions are included/excluded
3. Verify expected counts (10 for Part 1, 1 for Part 2, 5 for Part 3)
"""

from django.core.management.base import BaseCommand, CommandError
from speaking.models import Run, PartAttempt
from collections import defaultdict

class Command(BaseCommand):
    help = 'Verify that all PartAttempts are included in feedback generation'

    def add_arguments(self, parser):
        parser.add_argument(
            'run_id',
            type=str,
            help='UUID of the Run to verify'
        )

    def handle(self, *args, **options):
        run_id = options['run_id']

        try:
            run = Run.objects.get(id=run_id)
        except Run.DoesNotExist:
            raise CommandError(f'Run {run_id} not found')

        # Get all PartAttempts with evaluation results
        part_attempts = PartAttempt.objects.filter(
            run=run,
            evaluation_result__isnull=False
        ).select_related('evaluation_result', 'bank_item').order_by('part_number', 'question_index')

        if not part_attempts.exists():
            self.stdout.write(self.style.ERROR(f'Run {run_id} has no PartAttempts with evaluation results'))
            return

        # Group by part
        parts_dict = defaultdict(list)
        for pa in part_attempts:
            parts_dict[pa.part_number].append(pa)

        expected_counts = {1: 10, 2: 1, 3: 5}

        self.stdout.write(self.style.SUCCESS(f'\n=== Verification for Run {run_id} ===\n'))

        for part_num in sorted(parts_dict.keys()):
            part_attempts_list = parts_dict[part_num]
            expected_count = expected_counts.get(part_num, 0)
            actual_count = len(part_attempts_list)

            self.stdout.write(f'\nPart {part_num}:')
            self.stdout.write(f'  Expected: {expected_count} question(s)')
            self.stdout.write(f'  Found: {actual_count} question(s)')

            if expected_count > 0 and actual_count != expected_count:
                self.stdout.write(
                    self.style.WARNING(
                        f'  ⚠️  MISMATCH: Expected {expected_count}, found {actual_count}'
                    )
                )
            else:
                self.stdout.write(self.style.SUCCESS(f'  ✓ Count matches'))

            # List all questions
            self.stdout.write(f'\n  Questions found:')
            for pa in sorted(part_attempts_list, key=lambda x: x.question_index):
                eval_result = pa.evaluation_result
                eval_json = eval_result.eval_json or {}
                transcript = eval_json.get('transcript', '')
                meta = eval_json.get('meta', {})
                question = meta.get('question', '') or (pa.bank_item.text if pa.bank_item else 'N/A')
                
                has_transcript = bool(transcript)
                transcript_length = len(transcript) if transcript else 0
                
                status_icon = '✓' if has_transcript else '✗'
                status_style = self.style.SUCCESS if has_transcript else self.style.ERROR
                
                self.stdout.write(
                    f'    {status_icon} Question {pa.question_index + 1} (index {pa.question_index}): '
                    f'Status={pa.status}, Has transcript={has_transcript} ({transcript_length} chars)'
                )
                if question:
                    self.stdout.write(f'      Question: {question[:80]}...')
                if not has_transcript:
                    self.stdout.write(
                        self.style.ERROR(f'      ⚠️  WARNING: No transcript found! This question will be skipped in feedback.')
                    )

            # Check for missing question indices
            found_indices = sorted([pa.question_index for pa in part_attempts_list])
            expected_indices = list(range(expected_count)) if expected_count > 0 else []
            
            if expected_count > 0:
                missing_indices = set(expected_indices) - set(found_indices)
                if missing_indices:
                    self.stdout.write(
                        self.style.ERROR(
                            f'\n  ✗ Missing question indices: {sorted(missing_indices)}'
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'\n  ✓ All question indices present: {found_indices}'
                        )
                    )

        # Summary
        self.stdout.write(self.style.SUCCESS(f'\n=== Summary ==='))
        all_good = True
        for part_num in sorted(parts_dict.keys()):
            part_attempts_list = parts_dict[part_num]
            expected_count = expected_counts.get(part_num, 0)
            actual_count = len(part_attempts_list)
            
            if expected_count > 0 and actual_count != expected_count:
                all_good = False
                break
            
            # Check if all have transcripts
            for pa in part_attempts_list:
                eval_result = pa.evaluation_result
                eval_json = eval_result.eval_json or {}
                if not eval_json.get('transcript'):
                    all_good = False
                    break

        if all_good:
            self.stdout.write(
                self.style.SUCCESS(
                    '\n✓ All parts have the expected number of questions with transcripts.'
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    '\n⚠️  Some parts may be missing questions or transcripts. '
                    'Feedback generation may be incomplete.'
                )
            )

