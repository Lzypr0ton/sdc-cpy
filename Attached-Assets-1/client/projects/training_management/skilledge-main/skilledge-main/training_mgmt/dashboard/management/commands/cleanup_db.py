from django.core.management.base import BaseCommand
from dashboard.models import Program, Training
from django.db import transaction
from django.db.models import Count

class Command(BaseCommand):
    help = 'Cleans up duplicate programs and trainings.'

    def handle(self, *args, **kwargs):
        with transaction.atomic():
            # First, find duplicate programs by category
            duplicate_programs = Program.objects.values('category').annotate(
                count=Count('id')
            ).filter(count__gt=1)
            
            for dup in duplicate_programs:
                category = dup['category']
                programs = Program.objects.filter(category=category).order_by('id')
                
                # Keep the first program, delete the rest
                first_program = programs.first()
                programs_to_delete = programs.exclude(id=first_program.id)
                
                # Move all trainings to the first program
                for program in programs_to_delete:
                    Training.objects.filter(program=program).update(program=first_program)
                    program.delete()
                
                self.stdout.write(f"Cleaned up duplicate programs for category: {category}")
            
            # Now clean up duplicate trainings
            duplicate_trainings = Training.objects.values('training_name').annotate(
                count=Count('id')
            ).filter(count__gt=1)
            
            for dup in duplicate_trainings:
                name = dup['training_name']
                trainings = Training.objects.filter(training_name=name).order_by('id')
                
                # Keep the first training, delete the rest
                first_training = trainings.first()
                trainings.exclude(id=first_training.id).delete()
                
                self.stdout.write(f"Cleaned up duplicate training: {name}")
            
            self.stdout.write(self.style.SUCCESS('Successfully cleaned up database')) 