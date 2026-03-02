from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('dashboard', '0002_ensure_faculty_data'),
    ]

    operations = [
        migrations.AlterField(
            model_name='faculty',
            name='faculty_t_no',
            field=models.CharField(max_length=50, unique=True),
        ),
    ] 