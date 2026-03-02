from django.core.management.base import BaseCommand
from dashboard.models import Program

class Command(BaseCommand):
    help = 'Renames IDT program to Induction and deletes specified programs'

    def handle(self, *args, **options):
        # Rename IDT program to Induction
        idt_program = Program.objects.filter(category='IDT').first()
        if idt_program:
            idt_program.name = 'Induction'
            idt_program.save()
            self.stdout.write(self.style.SUCCESS(f"Renamed program 'IDT' to 'Induction'"))
        else:
            self.stdout.write(self.style.WARNING("Program 'IDT' not found"))

        # Delete specified programs
        programs_to_delete = [
            'Core Business Program',
            'Factory & Technology Program',
            'Safety, Health & Environment Program'
        ]
        for program_name in programs_to_delete:
            program = Program.objects.filter(name=program_name).first()
            if program:
                program.delete()
                self.stdout.write(self.style.SUCCESS(f"Deleted program: {program_name}"))
            else:
                self.stdout.write(self.style.WARNING(f"Program '{program_name}' not found"))

        self.stdout.write(self.style.SUCCESS('Operation completed successfully!')) 