from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from dashboard.models import Program, Faculty, Hall, Schedule
import random

class Command(BaseCommand):
    help = 'Creates synthetic test data for the HR Training Management System'

    def handle(self, *args, **kwargs):
        # Create Programs
        programs = [
            {'name': 'Leadership Training', 'category': 'SHE', 'program_type': 'Calendar Program', 'description': 'Leadership skills development program'},
            {'name': 'Communication Workshop', 'category': 'CB', 'program_type': 'Calendar Program', 'description': 'Effective communication techniques'},
            {'name': 'Safety Training', 'category': 'SHE', 'program_type': 'Non Calendar Program', 'description': 'Workplace safety protocols'},
            {'name': 'Technical Skills', 'category': 'F&T', 'program_type': 'Calendar Program', 'description': 'Advanced technical training'},
        ]
        
        for p in programs:
            Program.objects.get_or_create(
                name=p['name'],
                defaults={
                    'category': p['category'],
                    'program_type': p['program_type'],
                    'description': p['description']
                }
            )

        # Create Faculty
        faculty = [
            {'name': 'Dr. Smith', 'faculty_dept': 'HR', 'faculty_t_no': 'T001', 'email': 'smith@example.com', 'phone': '1234567890'},
            {'name': 'Ms. Jane', 'faculty_dept': 'Training', 'faculty_t_no': 'T002', 'email': 'jane@example.com', 'phone': '2345678901'},
            {'name': 'Prof. Brown', 'faculty_dept': 'Technical', 'faculty_t_no': 'T003', 'email': 'brown@example.com', 'phone': '3456789012'},
            {'name': 'Dr. Wilson', 'faculty_dept': 'Safety', 'faculty_t_no': 'T004', 'email': 'wilson@example.com', 'phone': '4567890123'},
        ]
        
        for f in faculty:
            Faculty.objects.get_or_create(
                name=f['name'],
                defaults={
                    'faculty_dept': f['faculty_dept'],
                    'faculty_t_no': f['faculty_t_no'],
                    'email': f['email'],
                    'phone': f['phone']
                }
            )

        # Create Halls
        halls = [
            {'name': 'Hall A', 'capacity': 50, 'location': 'Main Building'},
            {'name': 'Hall B', 'capacity': 30, 'location': 'Training Center'},
            {'name': 'Hall C', 'capacity': 40, 'location': 'Conference Center'},
            {'name': 'Hall D', 'capacity': 25, 'location': 'Main Building'},
        ]
        
        for h in halls:
            Hall.objects.get_or_create(
                name=h['name'],
                defaults={
                    'capacity': h['capacity'],
                    'location': h['location']
                }
            )

        # Create some sample schedules
        programs = list(Program.objects.all())
        faculty = list(Faculty.objects.all())
        halls = list(Hall.objects.all())
        
        # Create schedules for the next 30 days
        for i in range(20):  # Create 20 sample schedules
            date = timezone.now().date() + timedelta(days=random.randint(1, 30))
            start_time = timezone.now().time().replace(hour=random.randint(9, 16), minute=0)
            
            Schedule.objects.create(
                program=random.choice(programs),
                faculty=random.choice(faculty),
                hall=random.choice(halls),
                date=date,
                start_time=start_time,
                duration=random.randint(1, 4),
                students=random.randint(10, 40),
                status='Planned'
            )

        self.stdout.write(self.style.SUCCESS('Successfully created test data')) 