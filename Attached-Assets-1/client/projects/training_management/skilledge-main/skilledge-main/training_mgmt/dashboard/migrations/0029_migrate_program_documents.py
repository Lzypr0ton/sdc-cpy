from django.db import migrations

def move_program_documents(apps, schema_editor):
    Program = apps.get_model('dashboard', 'Program')
    ProgramDocument = apps.get_model('dashboard', 'ProgramDocument')
    db_alias = schema_editor.connection.alias

    for program in Program.objects.using(db_alias).all():
        if getattr(program, 'document', None):  # If the old document field exists and is not empty
            if program.document:  # Only migrate if there is a file
                # Create a new ProgramDocument
                ProgramDocument.objects.using(db_alias).create(
                    program=program,
                    document=program.document
                )
                # Clear the old field
                program.document = None
                program.save(update_fields=['document'])

class Migration(migrations.Migration):

    dependencies = [
        ('dashboard', '0028_training_faculty'),  # Update if a newer migration exists
    ]

    operations = [
        migrations.RunPython(move_program_documents),
    ]