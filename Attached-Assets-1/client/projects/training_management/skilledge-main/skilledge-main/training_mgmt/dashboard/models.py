from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import RegexValidator
import json
from django.forms.models import model_to_dict
from datetime import datetime, date, time
from django.db.models.fields.files import FieldFile
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.utils.html import format_html
import pandas as pd
import logging
import traceback

def serialize_datetime(obj):
    if isinstance(obj, (datetime, date, time)):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")

def model_to_dict_serializable(instance):
    """Convert model instance to a dictionary with serializable values"""
    if not instance:
        return {}
        
    data = {}
    for field in instance._meta.fields:
        value = getattr(instance, field.name)
        
        # Handle different field types
        if isinstance(value, (datetime, date)):
            data[field.name] = value.isoformat() if value else None
        elif isinstance(value, time):
            # Convert time objects to string in HH:MM:SS format
            data[field.name] = value.strftime('%H:%M:%S') if value else None
        elif isinstance(value, (models.Model, models.QuerySet)):
            # For related models, only store the ID
            if isinstance(value, models.Model):
                data[field.name] = value.id if value else None
            else:
                data[field.name] = list(value.values_list('id', flat=True))
        elif isinstance(value, (list, tuple)):
            # Handle lists/tuples of model instances
            data[field.name] = [item.id if isinstance(item, models.Model) else item for item in value]
        elif isinstance(value, (bool, int, float, str)):
            # Handle basic types directly
            data[field.name] = value
        elif value is None:
            data[field.name] = None
        else:
            # For any other type, convert to string
            try:
                data[field.name] = str(value)
            except:
                data[field.name] = None
            
    # Handle many-to-many fields
    for field in instance._meta.many_to_many:
        value = getattr(instance, field.name)
        if value:
            data[field.name] = list(value.values_list('id', flat=True))
        else:
            data[field.name] = []
            
    return data

# Create your models here.

class AuditLog(models.Model):
    """Model for tracking changes to records"""
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=50)  # create, update, delete
    model_name = models.CharField(max_length=100)
    record_id = models.IntegerField(null=True, default=0)
    changes = models.JSONField(default=dict)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.action} on {self.model_name} {self.record_id} by {self.user}"

    def save(self, *args, **kwargs):
        # Skip audit logging for AuditLog model to prevent recursion
        super().save(*args, **kwargs)

def log_audit(user, action, model_name, record_id, changes=None):
    """Log audit trail for model changes"""
    # Prevent recursion by not logging AuditLog model changes
    if model_name == 'AuditLog':
        return
        
    AuditLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        record_id=record_id,
        changes=changes or {}
    )

class Program(models.Model):
    CATEGORY_CHOICES = [
        ('SHE', 'SHE'),
        ('CB', 'CB'),
        ('F&T', 'F&T'),
        ('Induction', 'Induction'),
    ]
    PROGRAM_TYPES = [
        ('Calendar Program', 'Calendar Program'),
        ('Non Calendar Program', 'Non Calendar Program'),
    ]
    
    STATUS_CHOICES = [
        ('Planned', 'Planned'),
        ('Completed', 'Completed'),
        ('Postpone', 'Postpone'),
        ('Cancelled', 'Cancelled'),
    ]

    name = models.CharField(max_length=200)
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES, default='SHE')
    description = models.TextField()
    program_type = models.CharField(max_length=20, choices=PROGRAM_TYPES, default='Calendar Program')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='upcoming')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    document = models.FileField(upload_to='program_docs/', null=True, blank=True)

    def __str__(self):
        return self.name

    def get_status_display(self):
        return dict(self.STATUS_CHOICES).get(self.status, self.status)

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        if not is_new:
            old_instance = Program.objects.get(pk=self.pk)
            changes = {
                'old': model_to_dict_serializable(old_instance),
                'new': model_to_dict_serializable(self)
            }
        else:
            changes = {'new': model_to_dict_serializable(self)}
        
        super().save(*args, **kwargs)
        
        # Log the change
        log_audit(
            user=getattr(self, '_current_user', None),
            action='CREATE' if is_new else 'UPDATE',
            model_name='Program',
            record_id=self.pk,
            changes=changes
        )

    def delete(self, *args, **kwargs):
        changes = {'old': model_to_dict_serializable(self)}
        super().delete(*args, **kwargs)
        log_audit(
            user=getattr(self, '_current_user', None),
            action='DELETE',
            model_name='Program',
            record_id=self.pk,
            changes=changes
        )

class Training(models.Model):
    PROGRAM_TYPES = [
        ('Calendar Program', 'Calendar Program'),
        ('Non Calendar Program', 'Non Calendar Program'),
    ]
    program_type = models.CharField(max_length=50, choices=PROGRAM_TYPES)
    training_name = models.CharField(max_length=200)
    medium = models.CharField(max_length=50, null=True, blank=True)
    psi_Non_psi = models.CharField(max_length=50, null=True, blank=True)
    area = models.CharField(max_length=100, null=True, blank=True)
    month = models.CharField(max_length=20, null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    hours = models.IntegerField(default=0)
    faculty_t_no = models.CharField(max_length=50, unique=True, null=True, blank=True)
    faculty_name = models.CharField(max_length=200, null=True, blank=True)
    faculty_dept = models.CharField(max_length=100, null=True, blank=True)
    gender = models.CharField(max_length=10, null=True, blank=True)
    trainee_name = models.CharField(max_length=200, null=True, blank=True)
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='trainings', null=True, blank=True)
    faculty = models.ManyToManyField('Faculty', related_name='trainings', blank=True)
    content = models.TextField(blank=True, null=True)
    benefits = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.training_name

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        try:
            if not is_new:
                old_instance = Training.objects.get(pk=self.pk)
                # Get serializable changes
                changes = {
                    'old': model_to_dict_serializable(old_instance),
                    'new': model_to_dict_serializable(self)
                }
            else:
                changes = {'new': model_to_dict_serializable(self)}
            
            super().save(*args, **kwargs)
            
            # Log the change with serializable data
            log_audit(
                user=getattr(self, '_current_user', None),
                action='CREATE' if is_new else 'UPDATE',
                model_name='Training',
                record_id=self.pk,
                changes=changes
            )
        except Exception as e:
            # Log the error but don't prevent the save
            print(f"Error in Training.save audit logging: {str(e)}")
            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        changes = {'old': model_to_dict_serializable(self)}
        super().delete(*args, **kwargs)
        log_audit(
            user=getattr(self, '_current_user', None),
            action='DELETE',
            model_name='Training',
            record_id=self.pk,
            changes=changes
        )

class Faculty(models.Model):
    name = models.CharField(max_length=100)
    faculty_dept = models.CharField(max_length=100)
    faculty_t_no = models.CharField(max_length=50, unique=True)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Additional fields from Employee model
    joining_date = models.DateField(null=True, blank=True)
    employee_group = models.CharField(max_length=50, blank=True, null=True)
    employee_subgroup = models.CharField(max_length=50, blank=True, null=True)
    cost_ctr = models.CharField(max_length=50, blank=True, null=True)
    cost_center = models.CharField(max_length=100, blank=True, null=True)
    psubarea = models.CharField(max_length=50, blank=True, null=True)
    personnel_subarea = models.CharField(max_length=100, blank=True, null=True)
    pa = models.CharField(max_length=50, blank=True, null=True)
    personal_area = models.CharField(max_length=100, blank=True, null=True)
    gender_key = models.CharField(max_length=10, blank=True, null=True)
    ccoty = models.CharField(max_length=50, blank=True, null=True)
    conveyance_type = models.CharField(max_length=50, blank=True, null=True)
    employment_status = models.CharField(max_length=50, blank=True, null=True)
    access_control_group = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        return f"{self.name} ({self.faculty_dept})"

class TrainingAttendance(models.Model):
    training = models.ForeignKey(Training, on_delete=models.CASCADE, related_name='attendance')
    employee = models.ForeignKey('Employee', on_delete=models.CASCADE)
    p_no = models.CharField(max_length=20, blank=True, null=True)
    attended = models.BooleanField(default=False)
    date = models.DateField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ('training', 'employee', 'date')

class TrainingMetrics(models.Model):
    training = models.ForeignKey(Training, on_delete=models.CASCADE, related_name='metrics')
    total_participants = models.IntegerField(default=0)
    male_count = models.IntegerField(default=0)
    female_count = models.IntegerField(default=0)
    attendance_rate = models.FloatField(default=0.0)
    date = models.DateField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ('training', 'date')

class Hall(models.Model):
    name = models.CharField(max_length=100, unique=True)
    capacity = models.PositiveIntegerField()
    location = models.CharField(max_length=200, blank=True)
    def __str__(self):
        return f"{self.name} (Capacity: {self.capacity})"

class Schedule(models.Model):
    STATUS_CHOICES = [
        ('Planned', 'Planned'),
        ('Completed', 'Completed'),
        ('Postpone', 'Postpone'),
        ('Cancelled', 'Cancelled'),
    ]
    NOTIFICATION_STATUS_CHOICES = [
        ('', 'N/A'),
        ('Notified', 'Notified'),
        ('Unnotified', 'Unnotified'),
    ]
    program = models.ForeignKey(Program, on_delete=models.CASCADE)
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, null=True, blank=True)
    alt_faculty = models.ForeignKey(Faculty, on_delete=models.SET_NULL, null=True, blank=True, related_name='alt_schedules')
    hall = models.ForeignKey(Hall, on_delete=models.CASCADE, null=True, blank=True)
    training = models.ForeignKey(Training, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    duration = models.PositiveIntegerField(null=True, blank=True)
    students = models.PositiveIntegerField(null=True, blank=True)
    equipment = models.CharField(max_length=200, blank=True)
    document = models.FileField(upload_to='schedule_docs/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Planned')
    notified_status = models.CharField(max_length=20, choices=NOTIFICATION_STATUS_CHOICES, blank=True, null=True)
    program_type = models.CharField(max_length=50, choices=Training.PROGRAM_TYPES, default='Calendar Program')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    faculty_feedback_score = models.FloatField(null=True, blank=True, help_text='Weighted average faculty feedback score (1-5)')
    def __str__(self):
        return f"{self.program} - {self.date} - {self.faculty}"

    def get_actual_faculty(self):
        """
        Returns the faculty who actually conducted the session: alt_faculty if present and not 'N/A', else main faculty.
        """
        if self.alt_faculty and getattr(self.alt_faculty, 'name', '').strip().upper() not in ('', 'N/A'):
            return self.alt_faculty
        return self.faculty

    def update_faculty_feedback_score(self, feedback_list):
        """
        feedback_list: list of dicts with keys 'F1', 'F2', 'F3', 'F4' (all 1-5 or None)
        Updates the feedback score for the actual faculty (alt if present, else main).
        Uses weighted average: ((F1 * 0.30) + (F2 * 0.25) + (F3 * 0.25) + (F4 * 0.20)) / 1 per row, then averages these per-row scores.
        """
        if not feedback_list:
            self.faculty_feedback_score = None
            self.save()
            return
        weighted_scores = []
        for fb in feedback_list:
            f1, f2, f3, f4 = fb.get('F1'), fb.get('F2'), fb.get('F3'), fb.get('F4')
            if None not in (f1, f2, f3, f4):
                weighted = (f1 * 0.30) + (f2 * 0.25) + (f3 * 0.25) + (f4 * 0.20)
                weighted_scores.append(weighted)
        if not weighted_scores:
            self.faculty_feedback_score = None
            self.save()
            return
        self.faculty_feedback_score = round(sum(weighted_scores) / len(weighted_scores), 2)
        self.save()

class Employee(models.Model):
    pers_no = models.CharField(
        max_length=20, 
        unique=True,
        validators=[RegexValidator(r'^[A-Za-z0-9]+$', 'Only alphanumeric characters are allowed.')],
        help_text="Faculty T.no"
    )
    name = models.CharField(max_length=100)
    joining_date = models.DateField(null=True, blank=True)
    employee_group = models.CharField(max_length=50, null=True, blank=True)
    employee_subgroup = models.CharField(max_length=50, null=True, blank=True)
    cost_ctr = models.CharField(max_length=20, null=True, blank=True)
    cost_center = models.CharField(max_length=100, null=True, blank=True)
    psubarea = models.CharField(max_length=50, null=True, blank=True)
    personnel_subarea = models.CharField(max_length=100, null=True, blank=True)
    pa = models.CharField(max_length=50, null=True, blank=True)
    personal_area = models.CharField(max_length=100, null=True, blank=True)
    gender_key = models.CharField(max_length=10, null=True, blank=True)
    ccoty = models.CharField(max_length=50, null=True, blank=True)
    conveyance_type = models.CharField(max_length=100, null=True, blank=True)
    employment_status = models.CharField(max_length=50, null=True, blank=True)
    access_control_group = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['pers_no']),
            models.Index(fields=['name']),
            models.Index(fields=['employee_group']),
        ]

    def __str__(self):
        return f"{self.name} ({self.pers_no})"

    def clean(self):
        # Add any custom validation here
        super().clean()

class MORUpload(models.Model):
    file_name = models.CharField(max_length=255)
    upload_date = models.DateTimeField(auto_now_add=True)
    month = models.DateField()  # Stores the month this MOR is for
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    is_current = models.BooleanField(default=False)  # Indicates if this is the current month's MOR
    
    class Meta:
        ordering = ['-month']
        verbose_name = "MOR Upload"
        verbose_name_plural = "MOR Uploads"
    
    def __str__(self):
        return f"MOR for {self.month.strftime('%B %Y')}"

    def save(self, *args, **kwargs):
        # If this MOR is set as current, unset all other current MORs
        if self.is_current:
            MORUpload.objects.filter(is_current=True).update(is_current=False)
        super().save(*args, **kwargs)

class ProgramScheduleDate(models.Model):
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='schedule_dates')
    date = models.DateField(null=True, blank=True)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.program.name} - {self.date} {self.start_time or ''} - {self.end_time or ''}"

class Participant(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
        verbose_name = 'Participant'
        verbose_name_plural = 'Participants'

class ProgramDocument(models.Model):
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='documents')
    document = models.FileField(upload_to='program_docs/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.document.name} for {self.program.name}"

class TrainingAttendanceFile(models.Model):
    training = models.ForeignKey(Training, on_delete=models.CASCADE, related_name='attendance_files')
    file = models.FileField(upload_to='attendance_files/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    date = models.DateField(null=True, blank=True) # New field for schedule date
    def __str__(self):
        return f"Attendance file for {self.training.training_name} ({self.training.id}) on {self.date}"

class Attendance(models.Model):
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name='attendance')
    p_no_count = models.IntegerField(default=0)
    wo_p_no = models.IntegerField(default=0)
    total_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Attendance for {self.schedule.training.training_name if self.schedule.training else 'Unknown'} on {self.schedule.date}"

    class Meta:
        unique_together = ('schedule',)

class DetailedSchedule(models.Model):
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name='details')
    notes = models.TextField(blank=True)
    attachment = models.FileField(upload_to='detailed_schedule_attachments/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Details for Schedule {self.schedule.id} ({self.created_at.strftime('%Y-%m-%d')})"

class DetailedScheduleSnapshot(models.Model):
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name='snapshots')
    program = models.CharField(max_length=200)
    training = models.CharField(max_length=200)
    program_type = models.CharField(max_length=50)
    date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    time = models.CharField(max_length=50)
    duration_hrs = models.FloatField()
    hrs_covered = models.FloatField()
    p_no = models.CharField(max_length=50)
    faculty = models.CharField(max_length=200)
    department = models.CharField(max_length=100)
    gender = models.CharField(max_length=20)
    hall = models.CharField(max_length=100)
    hall_capacity = models.PositiveIntegerField()
    students = models.PositiveIntegerField()
    p_no_count = models.CharField(max_length=20)
    wo_p_no = models.CharField(max_length=20)
    total_count = models.CharField(max_length=20)
    alt_faculty = models.CharField(max_length=200, blank=True)
    alt_p_no = models.CharField(max_length=50, blank=True)
    alt_faculty_gender = models.CharField(max_length=20, blank=True)
    notified_status = models.CharField(max_length=20, default='', blank=True, choices=[
        ('', 'N/A'),
        ('Notified', 'Notified'),
        ('Unnotified', 'Unnotified'),
    ])
    status = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Snapshot for Schedule {self.schedule.id} on {self.date}"

@receiver(post_save, sender=Schedule)
def create_or_update_snapshot(sender, instance, **kwargs):
    # Remove old snapshot(s) for this schedule (optional, or keep for history)
    DetailedScheduleSnapshot.objects.filter(schedule=instance).delete()
    # Extract all fields for the snapshot
    program = instance.program.name if instance.program else ''
    training = instance.training.training_name if instance.training else ''
    program_type = instance.program_type if hasattr(instance, 'program_type') else ''
    date = instance.date
    end_date = instance.end_date
    time = ''
    if instance.start_time and instance.end_time:
        time = f"{instance.start_time.strftime('%H:%M')} to {instance.end_time.strftime('%H:%M')}"
    elif instance.start_time:
        time = instance.start_time.strftime('%H:%M')
    elif instance.end_time:
        time = instance.end_time.strftime('%H:%M')
    duration_hrs = float(instance.duration) if instance.duration is not None else 0.0
    hrs_covered = float(duration_hrs * (instance.students or 0)) if duration_hrs and instance.students else 0.0
    p_no = ''
    if instance.faculty and hasattr(instance.faculty, 'faculty_t_no'):
        p_no = instance.faculty.faculty_t_no or ''
    faculty = instance.faculty.name if instance.faculty else ''
    department = instance.faculty.faculty_dept if instance.faculty else ''
    gender = instance.faculty.gender_key if instance.faculty else ''
    hall = instance.hall.name if instance.hall else ''
    hall_capacity = instance.hall.capacity if instance.hall else 0
    students = instance.students or 0
    p_no_count = 'N/A'
    wo_p_no = 'N/A'
    total_count = 'N/A'
    alt_faculty = ''
    alt_p_no = ''
    alt_faculty_gender = ''
    notified_status = instance.notified_status or ''
    status = instance.status
    
    # Get alt faculty details if exists
    if instance.alt_faculty:
        alt_faculty = instance.alt_faculty.name
        alt_p_no = instance.alt_faculty.faculty_t_no or ''
        alt_faculty_gender = instance.alt_faculty.gender_key or ''
    
    DetailedScheduleSnapshot.objects.create(
        schedule=instance,
        program=program,
        training=training,
        program_type=program_type,
        date=date,
        end_date=end_date,
        time=time,
        duration_hrs=duration_hrs,
        hrs_covered=hrs_covered,
        p_no=p_no,
        faculty=faculty,
        department=department,
        gender=gender,
        hall=hall,
        hall_capacity=hall_capacity,
        students=students,
        p_no_count=p_no_count,
        wo_p_no=wo_p_no,
        total_count=total_count,
        alt_faculty=alt_faculty,
        alt_p_no=alt_p_no,
        alt_faculty_gender=alt_faculty_gender,
        notified_status=notified_status,
        status=status
    )

@receiver(post_delete, sender=Schedule)
def delete_snapshots_on_schedule_delete(sender, instance, **kwargs):
    DetailedScheduleSnapshot.objects.filter(schedule=instance).delete()

class ChartAnalysis(models.Model):
    training = models.ForeignKey('Training', on_delete=models.CASCADE)
    schedule = models.ForeignKey('Schedule', on_delete=models.CASCADE, null=True, blank=True)
    analysis_type = models.CharField(max_length=50)  # e.g., 'improvement', 'idi', 'normalized_gain'
    analysis_date = models.DateTimeField(auto_now_add=True)
    input_files = models.JSONField(null=True, blank=True)  # store file names/paths/ids
    chart_data = models.JSONField()  # the actual chart data as JSON
    notes = models.TextField(blank=True, null=True)
    run_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.training} | {self.analysis_type} | {self.analysis_date.strftime('%Y-%m-%d %H:%M')}"

    # Improvement chart tooltip fields
    def imp_rate(self):
        if self.analysis_type == 'improvement' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('rate')
    def imp_valid_students(self):
        if self.analysis_type == 'improvement' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('valid_students')
    def imp_faculty_names(self):
        if self.analysis_type == 'improvement' and 'Combined' in self.chart_data:
            return ', '.join(self.chart_data['Combined'].get('faculty_names', []))
    def imp_date(self):
        if self.analysis_type == 'improvement' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('date')
    def imp_improvement_count(self):
        if self.analysis_type == 'improvement' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('improvement_count')
    def imp_total_students(self):
        if self.analysis_type == 'improvement' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('total_students')

    # Normalized gain chart tooltip fields
    def ng_gain(self):
        if self.analysis_type == 'normalized_gain' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('gain')
    def ng_norm_pre(self):
        if self.analysis_type == 'normalized_gain' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('norm_pre')
    def ng_norm_post(self):
        if self.analysis_type == 'normalized_gain' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('norm_post')
    def ng_avg_pre_test(self):
        if self.analysis_type == 'normalized_gain' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('avg_pre_test')
    def ng_avg_post_test(self):
        if self.analysis_type == 'normalized_gain' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('avg_post_test')
    def ng_pre_max(self):
        if self.analysis_type == 'normalized_gain' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('pre_max')
    def ng_post_max(self):
        if self.analysis_type == 'normalized_gain' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('post_max')
    def ng_valid_students(self):
        if self.analysis_type == 'normalized_gain' and 'Combined' in self.chart_data:
            return self.chart_data['Combined'].get('valid_students')

    def pretty_chart_data(self):
        return json.dumps(self.chart_data, indent=2, ensure_ascii=False)
    pretty_chart_data.short_description = 'Chart Data (JSON)'

# Register in admin
from django.contrib import admin
@admin.register(ChartAnalysis)
class ChartAnalysisAdmin(admin.ModelAdmin):
    list_filter = ('analysis_type', 'analysis_date', 'training')
    search_fields = ('notes',)
    readonly_fields = ('analysis_date', 'pretty_chart_data')
    fieldsets = (
        (None, {
            'fields': ('training', 'schedule', 'analysis_type', 'analysis_date', 'input_files', 'run_by', 'notes')
        }),
        ('Chart Data', {
            'fields': ('pretty_chart_data',)
        }),
    )

    def get_list_display(self, request):
        analysis_type = request.GET.get('analysis_type__exact')
        if analysis_type == 'improvement':
            return (
                'id', 'training', 'schedule', 'analysis_type', 'analysis_date', 'run_by',
                'imp_rate', 'imp_valid_students', 'imp_faculty_names', 'imp_date', 'imp_improvement_count', 'imp_total_students',
            )
        elif analysis_type == 'normalized_gain':
            return (
                'id', 'training', 'schedule', 'analysis_type', 'analysis_date', 'run_by',
                'ng_gain', 'ng_norm_pre', 'ng_norm_post', 'ng_avg_pre_test', 'ng_avg_post_test', 'ng_pre_max', 'ng_post_max', 'ng_valid_students',
            )
        # Default: show minimal columns
        return ('id', 'training', 'schedule', 'analysis_type', 'analysis_date', 'run_by')

# --- Automated Attendance Backfill Logic ---
def process_attendance_file(att_file):
    from .models import TrainingAttendance, Employee
    import pandas as pd
    from django.contrib.auth import get_user_model
    logger = logging.getLogger(__name__)
    User = get_user_model()
    try:
        df = pd.read_excel(att_file.file.path)
        df.columns = df.columns.str.strip()
        for idx, row in df.iterrows():
            p_no = row.get('P No.')
            if not p_no or pd.isna(p_no):
                continue
            p_no_str = str(int(float(p_no))) if isinstance(p_no, (int, float)) and not pd.isna(p_no) else str(p_no).strip()
            employee = Employee.objects.filter(pers_no=p_no_str).first()
            if not employee and hasattr(User, 'pers_no'):
                employee = User.objects.filter(pers_no=p_no_str).first()
            if not employee:
                continue
            TrainingAttendance.objects.update_or_create(
                training=att_file.training,
                employee=employee,
                date=att_file.date,
                defaults={'attended': True, 'p_no': p_no_str}
            )
    except Exception as e:
        logger.error(f"Error processing attendance file {att_file.file.name}: {e}\n{traceback.format_exc()}")

@receiver(post_save, sender=TrainingAttendanceFile)
def auto_backfill_attendance(sender, instance, created, **kwargs):
    if created:
        process_attendance_file(instance)

class ScheduleDocument(models.Model):
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name='documents')
    document = models.FileField(upload_to='schedule_docs/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.document.name} for {self.schedule}"
