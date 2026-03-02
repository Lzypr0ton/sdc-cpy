from django.core.management.base import BaseCommand
import pandas as pd
from dashboard.models import Employee
from django.db import transaction
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Load employees from Excel file'

    def add_arguments(self, parser):
        parser.add_argument('excel_file', type=str, help='Path to the Excel file')
        parser.add_argument('--sheet', type=str, default='Sheet1', help='Sheet name (default: Sheet1)')

    def handle(self, *args, **options):
        excel_file = options['excel_file']
        sheet_name = options['sheet']

        try:
            # Read Excel file
            df = pd.read_excel(excel_file, sheet_name=sheet_name)
            
            # Rename columns to match model fields
            column_mapping = {
                'Pers.no.': 'pers_no',
                'Name': 'name',
                'Joining Date': 'joining_date',
                'Employee Group': 'employee_group',
                'Employee Subgroup': 'employee_subgroup',
                'Cost ctr': 'cost_ctr',
                'Cost center': 'cost_center',
                'Cost Center': 'cost_center',  # Handle both variants
                'PSubarea': 'psubarea',
                'Personnel Subarea': 'personnel_subarea',
                'PA': 'pa',
                'Personal Area': 'personal_area',
                'Personnel Area': 'personal_area',  # Handle both variants
                'Gender Key': 'gender_key',
                'CCOTy': 'ccoty',
                'Codes for Conveyance type': 'conveyance_type',
                'Employment Status': 'employment_status',
                'Access control group': 'access_control_group'
            }
            
            df = df.rename(columns=column_mapping)
            
            # Convert date column to datetime
            df['joining_date'] = pd.to_datetime(df['joining_date'], errors='coerce')
            
            # Track statistics
            total_rows = len(df)
            success_count = 0
            error_count = 0
            errors = []

            # Use transaction to ensure data consistency
            with transaction.atomic():
                for index, row in df.iterrows():
                    try:
                        # Convert NaN to None
                        data = {k: (None if pd.isna(v) else v) for k, v in row.items()}
                        
                        # Create or update employee
                        employee, created = Employee.objects.update_or_create(
                            pers_no=data['pers_no'],
                            defaults=data
                        )
                        
                        success_count += 1
                        if created:
                            self.stdout.write(f"Created: {employee.name} ({employee.pers_no})")
                        else:
                            self.stdout.write(f"Updated: {employee.name} ({employee.pers_no})")
                            
                    except Exception as e:
                        error_count += 1
                        error_msg = f"Error on row {index + 2}: {str(e)}"
                        errors.append(error_msg)
                        logger.error(error_msg)
                        continue

            # Print summary
            self.stdout.write(self.style.SUCCESS(f"""
Import Summary:
--------------
Total rows processed: {total_rows}
Successfully imported: {success_count}
Errors: {error_count}
            """))

            if errors:
                self.stdout.write(self.style.WARNING("\nErrors encountered:"))
                for error in errors:
                    self.stdout.write(self.style.ERROR(error))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Failed to process Excel file: {str(e)}"))
            logger.error(f"Failed to process Excel file: {str(e)}") 