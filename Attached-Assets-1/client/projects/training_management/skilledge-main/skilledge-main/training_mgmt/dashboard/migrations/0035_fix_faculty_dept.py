from django.db import migrations

def fix_faculty_dept(apps, schema_editor):
    Faculty = apps.get_model('dashboard', 'Faculty')
    Employee = apps.get_model('dashboard', 'Employee')
    for faculty in Faculty.objects.all():
        emp = Employee.objects.filter(pers_no=faculty.faculty_t_no).first()
        if emp:
            faculty.faculty_dept = emp.personnel_subarea or emp.personal_area or 'Not Specified'
            faculty.save()

class Migration(migrations.Migration):

    dependencies = [
        ('dashboard', '0034_migrate_schedule_program_types'),
    ]

    operations = [
        migrations.RunPython(fix_faculty_dept),
    ] 