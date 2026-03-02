from django.db import migrations

def migrate_schedule_program_types(apps, schema_editor):
    Schedule = apps.get_model('dashboard', 'Schedule')
    for schedule in Schedule.objects.all():
        if schedule.training:
            schedule.program_type = schedule.training.program_type
        else:
            schedule.program_type = 'Calendar Program'
        schedule.save()

class Migration(migrations.Migration):

    dependencies = [
        ('dashboard', '0033_schedule_program_type'),
    ]

    operations = [
        migrations.RunPython(migrate_schedule_program_types),
    ] 