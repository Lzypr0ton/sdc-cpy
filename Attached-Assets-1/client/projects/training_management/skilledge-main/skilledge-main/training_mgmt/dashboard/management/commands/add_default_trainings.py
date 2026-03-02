from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from dashboard.models import Program, Training

class Command(BaseCommand):
    help = 'Adds default trainings for CB, F&T, and SHE categories'

    def handle(self, *args, **options):
        with transaction.atomic():
            # Define training categories and their programs
            training_categories = {
                'CB': {
                    'name': 'Core Business',
                    'trainings': [
                        'Attendance Awareness',
                        'Culture Credo Workshop',
                        'Mission, Vision & Values',
                        'POSH',
                        'TCOC',
                    ]
                },
                'F&T': {
                    'name': 'Factory & Technology',
                    'trainings': [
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
                        'World Class Quality'
                    ]
                },
                'SHE': {
                    'name': 'Safety, Health & Environment',
                    'trainings': [
                        'Basic Environment Management',
                        'Behavior Based Safety (AECT)',
                        'Confined Space Entry',
                        'CPR & AED',
                        'Defensive Driving & Vehicle Traffic Safety',
                        'Electric Safety Management',
                        'Emergency Prependness Plan',
                        'Fire Safety Management System',
                        'First Aid Assistant Training',
                        'Hand & Cut Injury Prevention',
                        'Hazard identification and risk assessment',
                        'Hearing Conservation',
                        'Heat Stress',
                        'HIRA Refresher Training',
                        'Job Safety Analysis',
                        'Lifestyle Diseases',
                        'Lifting And support to load',
                        'Lock Out Tag Out',
                        'Machin Gaurding',
                        'Management of Change',
                        'Mansson Disease Prevention',
                        'Material Handaling',
                        'One To One Help, Masoon Dis',
                        'Overcoming Failures',
                        'Permit to Work',
                        'Personal Protective Equipments',
                        'preceution of heat stress disorder & importance of flu vaccinenation.',
                        'Prevention of Osteoporosis',
                        'Safe Driving & Vehicle Traffic Safety',
                        'Work At Height',
                    ]
                }
            }

            # Create trainings under existing programs
            for category_code, category_data in training_categories.items():
                self.stdout.write(f"Processing {category_data['name']} category...")
                
                # Get the existing program
                program = Program.objects.filter(category=category_code).first()
                self.stdout.write(f"Using existing program: {program.name}")

                # Create trainings
                for training_name in category_data['trainings']:
                    training, created = Training.objects.get_or_create(
                        training_name=training_name,
                        program=program,
                        defaults={
                            'program_type': 'Calendar Program',
                            'medium': 'Classroom',
                            'area': category_code,
                            'start_date': timezone.now().date(),
                            'end_date': timezone.now().date() + timedelta(days=30),
                            'start_time': timezone.now().time(),
                            'end_time': (timezone.now() + timedelta(hours=2)).time(),
                            'hours': 2,
                            'psi_Non_psi': 'PSI'
                        }
                    )
                    
                    if created:
                        self.stdout.write(self.style.SUCCESS(f"Created training: {training_name}"))
                    else:
                        self.stdout.write(f"Using existing training: {training_name}")

            self.stdout.write(self.style.SUCCESS('Successfully added all default trainings!')) 