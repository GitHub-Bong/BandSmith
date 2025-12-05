"""
Management command to re-evaluate a run by recalculating band scores from existing Azure scores.

This command:
1. Loads existing EvaluationResult records for a run
2. Extracts Azure scores from eval_json
3. Recalculates IELTS bands using current mapping (with updated weights/penalties)
4. Updates EvaluationResult with new bands
5. Optionally regenerates feedback

Usage:
    python manage.py reevaluate_run <run_id> [--regenerate-feedback]

Example:
    docker compose exec api python manage.py reevaluate_run f563893e-0d58-4a82-a066-756826ae4aa2 --regenerate-feedback

Note: This command is archived and not part of the active codebase.
To use it, copy it to api/speaking/management/commands/reevaluate_run.py
"""

import logging
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from speaking.models import Run, PartAttempt, EvaluationResult
from speaking.azure_band_mapping import map_azure_scores_to_ielts_bands
from speaking.feedback_adapter import generate_final_feedback_for_run

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Re-evaluate a run by recalculating band scores from existing Azure scores'

    def add_arguments(self, parser):
        parser.add_argument(
            'run_id',
            type=str,
            help='UUID of the Run to re-evaluate'
        )
        parser.add_argument(
            '--regenerate-feedback',
            action='store_true',
            help='Also regenerate feedback after recalculating bands'
        )

    def handle(self, *args, **options):
        run_id = options['run_id']
        regenerate_feedback = options.get('regenerate_feedback', False)

        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS("  RE-EVALUATE RUN - RECALCULATE BAND SCORES"))
        self.stdout.write("=" * 70)

        try:
            run = Run.objects.get(id=run_id)
        except Run.DoesNotExist:
            raise CommandError(f"Run '{run_id}' not found.")

        self.stdout.write(f"\nRun ID: {run.id}")
        self.stdout.write(f"User: {run.user.username}")
        self.stdout.write(f"Status: {run.status}")

        # Get all part attempts with evaluation results
        part_attempts = PartAttempt.objects.filter(
            run=run,
            evaluation_result__isnull=False
        ).select_related('evaluation_result').order_by('part_number')

        if not part_attempts.exists():
            raise CommandError(f"Run {run_id} has no evaluation results to re-evaluate.")

        self.stdout.write(f"\nFound {part_attempts.count()} part(s) with evaluation results")

        updated_count = 0
        skipped_count = 0

        with transaction.atomic():
            for part_attempt in part_attempts:
                eval_result = part_attempt.evaluation_result
                eval_json = eval_result.eval_json or {}

                # Check if we have Azure scores
                overall_scores = eval_json.get('overall_scores')
                if not overall_scores:
                    self.stdout.write(
                        self.style.WARNING(
                            f"\n⚠ Part {part_attempt.part_number}: No 'overall_scores' in eval_json. Skipping."
                        )
                    )
                    skipped_count += 1
                    continue

                # Get transcript and duration for length penalties
                transcript = eval_json.get('transcript', '')
                meta = eval_json.get('meta', {})
                duration_seconds = meta.get('duration_seconds', 0.0)

                # Get old bands for comparison
                old_bands = eval_json.get('ielts_bands', {})
                old_overall = old_bands.get('overall')

                # Recalculate bands using current mapping function
                try:
                    new_bands = map_azure_scores_to_ielts_bands(
                        overall_scores=overall_scores,
                        transcript=transcript,
                        duration_seconds=duration_seconds,
                        part_number=part_attempt.part_number
                    )
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(
                            f"\n✗ Part {part_attempt.part_number}: Error recalculating bands: {e}"
                        )
                    )
                    skipped_count += 1
                    continue

                # Update eval_json with new bands
                eval_json['ielts_bands'] = new_bands

                # Update legacy fields for backward compatibility
                eval_result.fc = new_bands.get('fluency_coherence', 0.0)
                eval_result.lr = new_bands.get('lexical_resource', 0.0)
                eval_result.gra = new_bands.get('grammatical_range_accuracy', 0.0)
                eval_result.prn = new_bands.get('pronunciation', 0.0)
                eval_result.overall = new_bands.get('overall', 0.0)
                eval_result.eval_json = eval_json

                eval_result.save()

                # Show comparison
                new_overall = new_bands.get('overall')
                change = new_overall - old_overall if old_overall else 0.0
                change_str = f"{change:+.1f}" if change != 0 else "0.0"

                self.stdout.write(f"\n✓ Part {part_attempt.part_number}:")
                self.stdout.write(f"  Old overall: {old_overall:.1f} → New overall: {new_overall:.1f} ({change_str})")
                self.stdout.write(f"  Fluency: {old_bands.get('fluency_coherence', 0):.1f} → {new_bands.get('fluency_coherence', 0):.1f}")
                self.stdout.write(f"  Lexical: {old_bands.get('lexical_resource', 0):.1f} → {new_bands.get('lexical_resource', 0):.1f}")
                self.stdout.write(f"  Grammar: {old_bands.get('grammatical_range_accuracy', 0):.1f} → {new_bands.get('grammatical_range_accuracy', 0):.1f}")
                self.stdout.write(f"  Pronunciation: {old_bands.get('pronunciation', 0):.1f} → {new_bands.get('pronunciation', 0):.1f}")

                updated_count += 1

        self.stdout.write("\n" + "=" * 70)
        self.stdout.write(self.style.SUCCESS(f"  Re-evaluation Complete!"))
        self.stdout.write("=" * 70)
        self.stdout.write(f"\nUpdated: {updated_count} part(s)")
        if skipped_count > 0:
            self.stdout.write(self.style.WARNING(f"Skipped: {skipped_count} part(s)"))

        # Optionally regenerate feedback
        if regenerate_feedback:
            self.stdout.write("\nRegenerating feedback...")
            try:
                generate_final_feedback_for_run(run)
                self.stdout.write(self.style.SUCCESS("✓ Feedback regenerated"))
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"✗ Error regenerating feedback: {e}")
                )

        self.stdout.write(f"\nView results at: http://localhost:3000/runs/{run_id}/result")

