from django.core.management.base import BaseCommand
from dashboard.models import Schedule

class Command(BaseCommand):
    help = 'Updates end_date for all schedules where it is null'

    def handle(self, *args, **options):
        # Get all schedules with null end_date
        schedules = Schedule.objects.filter(end_date__isnull=True)
        count = 0
        
        for schedule in schedules:
            if schedule.date:  # Only update if date exists
                schedule.end_date = schedule.date
                schedule.save()
                count += 1
        
        self.stdout.write(self.style.SUCCESS(f'Successfully updated {count} schedules')) 