from django.contrib import admin
from .models import Program, Training, Faculty, TrainingAttendance, TrainingMetrics, Hall, Schedule, Employee, MORUpload, ProgramScheduleDate, Participant, DetailedSchedule, DetailedScheduleSnapshot
from .assessment_models import Feedback, PreAssessment, PostAssessment, ManagerChecklist, ROIData, FeedbackExcelUpload
import pandas as pd
from django.utils.safestring import mark_safe

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        'pers_no', 'name', 'joining_date', 'employee_group', 'employee_subgroup',
        'cost_ctr', 'cost_center', 'psubarea', 'personnel_subarea', 'pa', 'personal_area',
        'gender_key', 'ccoty', 'conveyance_type', 'access_control_group', 'employment_status',
        'created_at', 'updated_at'
    )
    list_filter = ('employee_group', 'employee_subgroup', 'cost_center', 'personal_area', 'employment_status')
    search_fields = ('pers_no', 'name', 'employee_group', 'cost_center')
    ordering = ('name',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('pers_no', 'name', 'joining_date', 'employment_status')
        }),
        ('Group Information', {
            'fields': ('employee_group', 'employee_subgroup')
        }),
        ('Area Information', {
            'fields': ('cost_ctr', 'cost_center', 'psubarea', 'personnel_subarea', 'pa', 'personal_area')
        }),
        ('Additional Information', {
            'fields': ('gender_key', 'ccoty', 'conveyance_type', 'access_control_group')
        }),
        ('System Information', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(MORUpload)
class MORUploadAdmin(admin.ModelAdmin):
    list_display = ('month', 'file_name', 'upload_date', 'uploaded_by', 'is_current')
    list_filter = ('is_current', 'month')
    search_fields = ('file_name',)
    readonly_fields = ('upload_date',)
    ordering = ('-month',)
    
    def save_model(self, request, obj, form, change):
        if not change:  # Only set uploaded_by on creation
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)

@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'department', 'created_at')
    search_fields = ('name', 'email', 'phone', 'department')
    list_filter = ('department', 'created_at')
    ordering = ('name',)

# Register other models
admin.site.register(Program)
admin.site.register(Training)

admin.site.register(TrainingAttendance)
admin.site.register(TrainingMetrics)
admin.site.register(Hall)
admin.site.register(Schedule)

@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('training', 'rating', 'content_relevance', 'content_quality', 'trainer_knowledge', 'trainer_presentation', 'created_at')
    list_filter = ('rating', 'content_relevance', 'created_at')
    search_fields = ('training__name', 'comments')
    date_hierarchy = 'created_at'

@admin.register(PreAssessment)
class PreAssessmentAdmin(admin.ModelAdmin):
    list_display = ('training', 'current_knowledge', 'created_at')
    list_filter = ('current_knowledge', 'created_at')
    search_fields = ('training__name', 'specific_areas', 'expectations')
    date_hierarchy = 'created_at'

@admin.register(PostAssessment)
class PostAssessmentAdmin(admin.ModelAdmin):
    list_display = ('training', 'knowledge_level', 'effectiveness', 'created_at')
    list_filter = ('knowledge_level', 'effectiveness', 'created_at')
    search_fields = ('training__name', 'improvement_areas', 'comments')
    date_hierarchy = 'created_at'

@admin.register(ManagerChecklist)
class ManagerChecklistAdmin(admin.ModelAdmin):
    list_display = ('training', 'performance_improvement', 'work_quality', 'created_at')
    list_filter = ('performance_improvement', 'work_quality', 'created_at')
    search_fields = ('training__name', 'observations', 'recommendations')
    date_hierarchy = 'created_at'

@admin.register(ROIData)
class ROIDataAdmin(admin.ModelAdmin):
    list_display = ('program', 'feedback_score', 'learning_score', 'behavior_score', 'roi_score', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('program__name',)
    date_hierarchy = 'created_at'

@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('name', 'faculty_dept', 'faculty_t_no', 'email', 'phone', 'is_active', 'created_at', 'updated_at')
    list_filter = ('faculty_dept', 'is_active', 'created_at')
    search_fields = ('name', 'faculty_dept', 'faculty_t_no', 'email', 'phone')

@admin.register(DetailedSchedule)
class DetailedScheduleAdmin(admin.ModelAdmin):
    list_display = [field.name for field in DetailedSchedule._meta.fields]

@admin.register(DetailedScheduleSnapshot)
class DetailedScheduleSnapshotAdmin(admin.ModelAdmin):
    list_display = [field.name for field in DetailedScheduleSnapshot._meta.fields]
    list_filter = ('status', 'date', 'created_at', 'notified_status')
    search_fields = ('program', 'training', 'faculty', 'hall', 'alt_faculty', 'alt_p_no')
    date_hierarchy = 'date'

@admin.register(FeedbackExcelUpload)
class FeedbackExcelUploadAdmin(admin.ModelAdmin):
    list_display = ('training', 'schedule', 'uploaded_at', 'original_name', 'category')
    list_filter = ('training', 'schedule', 'category', 'uploaded_at')
    search_fields = ('original_name',)
    readonly_fields = ('uploaded_at', 'extracted_english_columns', 'category')

    def change_view(self, request, object_id, form_url='', extra_context=None):
        obj = self.get_object(request, object_id)
        extra_context = extra_context or {}
        if obj and obj.file:
            import pandas as pd
            import os
            file_path = obj.file.path
            try:
                df = pd.read_excel(file_path)
                english_columns = obj.extracted_english_columns or list(df.columns)
                df.columns = english_columns
                for col in df.columns:
                    df[col] = df[col].apply(lambda x: x.item() if hasattr(x, "item") else x)
                extra_context['excel_table'] = df.to_html(index=False, classes='excel-table')
            except Exception as e:
                extra_context['excel_table'] = f'<p>Error reading file: {e}</p>'
        return super().change_view(request, object_id, form_url, extra_context=extra_context)