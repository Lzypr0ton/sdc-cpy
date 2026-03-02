from django.core.management.base import BaseCommand
from dashboard.models import Schedule, DetailedScheduleSnapshot

class Command(BaseCommand):
    help = 'Populate DetailedScheduleSnapshot from all existing Schedule records.'

    def handle(self, *args, **options):
        count = 0
        for sched in Schedule.objects.select_related('program', 'training', 'faculty', 'hall').all():
            # Extract all fields for the snapshot
            program = sched.program.name if sched.program else ''
            training = sched.training.training_name if sched.training else ''
            program_type = sched.program_type if hasattr(sched, 'program_type') else ''
            date = sched.date
            end_date = sched.end_date
            # Time: combine start and end time as in the table
            time = ''
            if sched.start_time and sched.end_time:
                time = f"{sched.start_time.strftime('%H:%M')} to {sched.end_time.strftime('%H:%M')}"
            elif sched.start_time:
                time = sched.start_time.strftime('%H:%M')
            elif sched.end_time:
                time = sched.end_time.strftime('%H:%M')
            duration_hrs = float(sched.duration) if sched.duration is not None else 0.0
            # Hrs Covered: duration * students
            hrs_covered = float(duration_hrs * (sched.students or 0)) if duration_hrs and sched.students else 0.0
            p_no = ''
            if sched.faculty and hasattr(sched.faculty, 'faculty_t_no'):
                p_no = sched.faculty.faculty_t_no or ''
            faculty = sched.faculty.name if sched.faculty else ''
            department = sched.faculty.faculty_dept if sched.faculty else ''
            gender = sched.faculty.gender_key if sched.faculty else ''
            hall = sched.hall.name if sched.hall else ''
            hall_capacity = sched.hall.capacity if sched.hall else 0
            students = sched.students or 0
            # These are not always available, so use 'N/A' as in the table
            p_no_count = 'N/A'
            wo_p_no = 'N/A'
            total_count = 'N/A'
            alt_faculty = ''  # Default empty for now
            alt_p_no = ''     # Default empty for now
            alt_faculty_gender = ''  # Default empty for now
            notified_status = sched.notified_status or ''
            status = sched.status or 'Planned'
            
            # Get alt faculty details if exists
            if sched.alt_faculty:
                alt_faculty = sched.alt_faculty.name
                alt_p_no = sched.alt_faculty.faculty_t_no or ''
                alt_faculty_gender = sched.alt_faculty.gender_key or ''
            
            # Create or update snapshot
            snapshot, created = DetailedScheduleSnapshot.objects.update_or_create(
                schedule=sched,
                defaults={
                    'program': program,
                    'training': training,
                    'program_type': program_type,
                    'date': date,
                    'end_date': end_date,
                    'time': time,
                    'duration_hrs': duration_hrs,
                    'hrs_covered': hrs_covered,
                    'p_no': p_no,
                    'faculty': faculty,
                    'department': department,
                    'gender': gender,
                    'hall': hall,
                    'hall_capacity': hall_capacity,
                    'students': students,
                    'p_no_count': p_no_count,
                    'wo_p_no': wo_p_no,
                    'total_count': total_count,
                    'alt_faculty': alt_faculty,
                    'alt_p_no': alt_p_no,
                    'alt_faculty_gender': alt_faculty_gender,
                    'notified_status': notified_status,
                    'status': status
                }
            )
            count += 1
        self.stdout.write(self.style.SUCCESS(f'Successfully created {count} DetailedScheduleSnapshot records.')) 