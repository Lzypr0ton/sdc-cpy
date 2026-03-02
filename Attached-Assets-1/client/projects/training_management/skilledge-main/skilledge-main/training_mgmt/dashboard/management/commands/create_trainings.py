from django.core.management.base import BaseCommand
from dashboard.models import Program, Training
from django.db import transaction

class Command(BaseCommand):
    help = 'Creates all trainings for CB, F&T, SHE programs.'

    def handle(self, *args, **kwargs):
        program_map = {
            'CB': [
                'Attendance Awareness',
                'Culture Credo Workshop',
                'Mission, Vision & Values',
                'POSH',
                'TCOC',
            ],
            'F&T': [
                '5s',
                'ADAS',
                'Basic CNC Machining Workshops',
                'COMMWIP',
                'DATA Driven Problem Solving',
                'Financial Management',
                "FST Trainer's Workshop",
                'Industry 4.0',
                'Leadership Board Document',
                'Mechatronic Module 1',
                'Mechatronic Module 2',
                'Mechatronic Module 3',
                'MS-Excel Workshop',
                'NOVA Punch EV Product Training',
                'Orientation to Automobile Electrical & Electronics',
                'Orientation to CESS',
                'PLC & VFD Training',
                'Self Directed Teams',
                'Smart Engine Sensors & Acutuators',
                'Understanding Modern Vehicle Features',
                'Upskilling In Auto Electrical & Electronics Module1',
                'Upskilling In Auto Electrical & Electronics Module 2',
                'Upskilling in auto electrical & electronics Module 3',
                'Upskilling In Auto Electrical & Electronics Module 4',
                'Welding Technology',
                'World Class Quality',
            ],
            'SHE': [
                'Basic First Aid',
                'Basic Life Support',
                'Chemical Safety',
                'Confined Space Entry',
                'Electrical Safety',
                'Emergency Response',
                'Fire Safety',
                'Hazard Communication',
                'Industrial Hygiene',
                'LOTO',
                'Machine Safety',
                'PPE',
                'Risk Assessment',
                'Safety Leadership',
                'Work at Height',
            ]
        }

        with transaction.atomic():
            # First, delete all existing trainings
            Training.objects.all().delete()
            
            # Create programs and trainings
            for category, trainings in program_map.items():
                # Get or create program by category
                program, created = Program.objects.get_or_create(
                    category=category,
                    defaults={
                        'name': category,
                        'description': f'{category} Program',
                        'program_type': 'Calendar Program',  # Default to Calendar Program
                    }
                )
                
                if created:
                    self.stdout.write(f"Created program: {category}")
                else:
                    self.stdout.write(f"Using existing program: {category}")
                
                # Create trainings for this program
                for training_name in trainings:
                    training, created = Training.objects.get_or_create(
                        training_name=training_name,
                        defaults={
                            'program': program,
                            'program_type': program.program_type,  # Use the program's program_type
                        }
                    )
                    
                    if created:
                        self.stdout.write(f"Created training: {training_name}")
                    else:
                        # Update existing training
                        training.program = program
                        training.program_type = program.program_type  # Use the program's program_type
                        training.save()
                        self.stdout.write(f"Updated training: {training_name}")

        self.stdout.write(self.style.SUCCESS('Successfully created/updated all trainings')) 