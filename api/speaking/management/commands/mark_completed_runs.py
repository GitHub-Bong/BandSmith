"""
Management command to mark runs as COMPLETED if they have all parts done.
"""
from django.core.management.base import BaseCommand
from speaking.models import Run, PartAttempt


class Command(BaseCommand):
    help = 'Mark runs as COMPLETED if they have all 3 parts with DONE status'

    def handle(self, *args, **options):
        runs = Run.objects.filter(status__in=['PENDING', 'IN_PROGRESS'])
        updated_count = 0
        
        for run in runs:
            # Check if all parts (1, 2, 3) have at least one completed attempt
            parts_with_done = PartAttempt.objects.filter(
                run=run,
                status='DONE'
            ).values_list('part_number', flat=True).distinct()
            
            parts_set = set(parts_with_done)
            required_parts = {1, 2, 3}
            
            # If all 3 parts have at least one completed attempt, mark run as COMPLETED
            if parts_set >= required_parts:
                run.status = 'COMPLETED'
                run.save(update_fields=['status'])
                updated_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Marked Run {run.id} as COMPLETED')
                )
        
        self.stdout.write(
            self.style.SUCCESS(f'Updated {updated_count} runs to COMPLETED status')
        )

