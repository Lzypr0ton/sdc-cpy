from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from .models import Training, Program

class Feedback(models.Model):
    training = models.ForeignKey(Training, on_delete=models.CASCADE, related_name='feedbacks')
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    content_relevance = models.BooleanField()
    content_quality = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    trainer_knowledge = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    trainer_presentation = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comments = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Feedback for {self.training} - {self.created_at}"

class PreAssessment(models.Model):
    training = models.ForeignKey(Training, on_delete=models.CASCADE, related_name='pre_assessments')
    current_knowledge = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    objectives = models.JSONField()  # Store multiple objectives as JSON array
    specific_areas = models.TextField()
    expectations = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Pre-assessment for {self.training} - {self.created_at}"

class PostAssessment(models.Model):
    training = models.ForeignKey(Training, on_delete=models.CASCADE, related_name='post_assessments')
    knowledge_level = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    outcomes = models.JSONField()  # Store multiple outcomes as JSON array
    effectiveness = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    improvement_areas = models.TextField()
    comments = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Post-assessment for {self.training} - {self.created_at}"

class ManagerChecklist(models.Model):
    training = models.ForeignKey(Training, on_delete=models.CASCADE, related_name='manager_checklists')
    performance_improvement = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    skill_application = models.JSONField()  # Store multiple skill applications as JSON array
    work_quality = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    team_impact = models.JSONField()  # Store multiple team impacts as JSON array
    observations = models.TextField()
    recommendations = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Manager checklist for {self.training} - {self.created_at}"

class ROIData(models.Model):
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name='roi_data')
    feedback_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(5)])
    learning_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    behavior_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    roi_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"ROI data for {self.program} - {self.created_at}"

class FeedbackExcelUpload(models.Model):
    CATEGORY_CHOICES = [
        ('feedback', 'Feedback'),
        ('pre', 'Pre Assessment'),
        ('post', 'Post Assessment'),
    ]
    training = models.ForeignKey(Training, on_delete=models.CASCADE, related_name='feedback_excel_uploads')
    schedule = models.ForeignKey('Schedule', on_delete=models.CASCADE, related_name='feedback_excel_uploads', null=True, blank=True)
    file = models.FileField(upload_to='feedback_excel/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    original_name = models.CharField(max_length=255)
    extracted_english_columns = models.JSONField(default=list, blank=True)
    category = models.CharField(max_length=16, choices=CATEGORY_CHOICES, default='feedback')

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"Excel Upload for {self.training} ({self.uploaded_at.strftime('%Y-%m-%d %H:%M')}) [{self.get_category_display()}]"

# Debug function to check model import and syntax

def debug_assessment_models():
    print("Feedback, PreAssessment, PostAssessment, ManagerChecklist, ROIData models loaded successfully.")
