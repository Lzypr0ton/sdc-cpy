from django.db import migrations

def sync_faculty_with_employees(apps, schema_editor):
    Faculty = apps.get_model('dashboard', 'Faculty')
    Employee = apps.get_model('dashboard', 'Employee')
    
    # Get all employees
    employees = Employee.objects.all()
    
    # For each employee, ensure there's a corresponding faculty record
    for employee in employees:
        faculty, created = Faculty.objects.update_or_create(
            faculty_t_no=employee.pers_no,  # Use the actual employee T.no
            defaults={
                'name': employee.name,
                'faculty_dept': employee.personnel_subarea,
                'email': '',  # Default empty email
                'phone': '',  # Default empty phone
                # Copy all other fields
                'joining_date': employee.joining_date,
                'employee_group': employee.employee_group,
                'employee_subgroup': employee.employee_subgroup,
                'cost_ctr': employee.cost_ctr,
                'cost_center': employee.cost_center,
                'psubarea': employee.psubarea,
                'personnel_subarea': employee.personnel_subarea,
                'pa': employee.pa,
                'personal_area': employee.personal_area,
                'gender_key': employee.gender_key,
                'ccoty': employee.ccoty,
                'conveyance_type': employee.conveyance_type,
                'employment_status': employee.employment_status,
                'access_control_group': employee.access_control_group
            }
        )

def reverse_sync(apps, schema_editor):
    # No need to reverse this migration as it only ensures data consistency
    pass

class Migration(migrations.Migration):
    dependencies = [
        ('dashboard', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(sync_faculty_with_employees, reverse_sync),
    ] 