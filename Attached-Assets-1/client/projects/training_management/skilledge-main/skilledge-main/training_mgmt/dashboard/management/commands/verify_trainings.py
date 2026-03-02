from django.core.management.base import BaseCommand
from django.db.models import Count
from dashboard.models import Program, Training

class Command(BaseCommand):
    help = 'Verifies the trainings in the database'

    def handle(self, *args, **options):
        # Get all programs
        programs = Program.objects.all()
        
        self.stdout.write("\n=== Program Statistics ===")
        for program in programs:
            training_count = program.trainings.count()
            self.stdout.write(f"\nProgram: {program.name}")
            self.stdout.write(f"Category: {program.category}")
            self.stdout.write(f"Type: {program.program_type}")
            self.stdout.write(f"Status: {program.status}")
            self.stdout.write(f"Number of trainings: {training_count}")
            
            # Get training statistics
            trainings = program.trainings.all()
            self.stdout.write("\nTrainings:")
            for training in trainings:
                self.stdout.write(f"- {training.training_name}")
                self.stdout.write(f"  Program Type: {training.program_type}")
                self.stdout.write(f"  Medium: {training.medium}")
                self.stdout.write(f"  Area: {training.area}")
                self.stdout.write(f"  Start Date: {training.start_date}")
                self.stdout.write(f"  End Date: {training.end_date}")
        
        # Overall statistics
        total_programs = programs.count()
        total_trainings = Training.objects.count()
        
        self.stdout.write("\n=== Overall Statistics ===")
        self.stdout.write(f"Total Programs: {total_programs}")
        self.stdout.write(f"Total Trainings: {total_trainings}")
        
        # Category-wise statistics
        self.stdout.write("\n=== Category-wise Statistics ===")
        category_stats = Training.objects.values('area').annotate(
            count=Count('id')
        ).order_by('area')
        
        for stat in category_stats:
            self.stdout.write(f"{stat['area']}: {stat['count']} trainings")
            
        # Program type statistics
        self.stdout.write("\n=== Program Type Statistics ===")
        program_type_stats = Training.objects.values('program_type').annotate(
            count=Count('id')
        ).order_by('program_type')
        
        for stat in program_type_stats:
            self.stdout.write(f"{stat['program_type']}: {stat['count']} trainings") 