from django.core.management.base import BaseCommand
from dashboard.models import Schedule

class Command(BaseCommand):
    help = 'Set notification status to empty for existing schedules'

    def handle(self, *args, **options):
        # Get all schedules
        schedules = Schedule.objects.all()
        
        if schedules.exists():
            # Set notification status to empty
            updated_count = schedules.update(notified_status='')
            self.stdout.write(
                self.style.SUCCESS(f'Successfully updated {updated_count} schedules with empty notification status.')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('No schedules found.')
            ) 