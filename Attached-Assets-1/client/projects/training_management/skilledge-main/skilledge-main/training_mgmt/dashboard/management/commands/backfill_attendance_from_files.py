from django.core.management.base import BaseCommand
from dashboard.models import TrainingAttendanceFile, TrainingAttendance, Employee
from django.contrib.auth import get_user_model
import pandas as pd
from datetime import datetime
import re

class Command(BaseCommand):
    help = 'Backfill TrainingAttendance records from all uploaded attendance Excel files.'

    def handle(self, *args, **options):
        total_files = 0
        total_records = 0
        errors = 0
        User = get_user_model()
        files = TrainingAttendanceFile.objects.all()
        self.stdout.write(f'Found {files.count()} attendance files.')
        for att_file in files:
            total_files += 1
            try:
                df = pd.read_excel(att_file.file.path)
                df.columns = df.columns.str.strip()
                count = 0
                for idx, row in df.iterrows():
                    p_no = row.get('P No.')
                    if not p_no or pd.isna(p_no):
                        self.stdout.write(f'Row {idx}: Skipped (missing P No.)')
                        continue
                    p_no_str = str(int(float(p_no))) if isinstance(p_no, (int, float)) and not pd.isna(p_no) else str(p_no).strip()
                    employee = Employee.objects.filter(pers_no=p_no_str).first()
                    if not employee and hasattr(User, 'pers_no'):
                        employee = User.objects.filter(pers_no=p_no_str).first()
                    if not employee:
                        self.stdout.write(f'Row {idx}: P No. {p_no_str} - NOT FOUND in Employee/User')
                        continue
                    obj, created = TrainingAttendance.objects.update_or_create(
                        training=att_file.training,
                        employee=employee,
                        date=att_file.date,
                        defaults={'attended': True, 'p_no': p_no_str}
                    )
                    self.stdout.write(f'Row {idx}: P No. {p_no_str} - Attendance saved')
                    count += 1
                total_records += count
                self.stdout.write(f'Processed file {att_file.file.name}: {count} records.')
            except Exception as e:
                errors += 1
                self.stderr.write(f'Error processing {att_file.file.name}: {e}')
        self.stdout.write(self.style.SUCCESS(f'Backfill complete. Files: {total_files}, Records: {total_records}, Errors: {errors}')) 