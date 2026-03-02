"""
Main views module for Training Management System
This file now imports all views from separate modules for better organization
"""

# Import all views from the modular structure
from .views import *

# Legacy imports for backward compatibility
# These can be removed once all templates and URLs are updated
from .views.dashboard_views import home, register, dashboard_data
from .views.file_views import (
    upload_excel, sync_onedrive, uploaded_files, delete_uploaded_file, 
    edit_excel, import_training_from_excel, validate_excel_file, 
    is_staff_or_admin, mor_upload, mor_list, check_excel_file_exists
)
from .views.backup_views import (
    backup_restore_view, create_backup, restore_backup, 
    delete_backup, get_csrf_token, api_verify_sync
)

# Note: The following view functions still need to be moved to their respective modules:
# - program_views.py: calendar_programs, non_calendar_programs, program_details, etc.
# - training_views.py: training_details, edit_training, delete_training, etc.
# - faculty_views.py: edit_faculty, add_faculty, remove_faculty, etc.
# - schedule_views.py: schedule_trainings, api_schedules, api_halls, etc.
# - attendance_views.py: analyze_attendance, api_training_upload_attendance, etc.
# - assessment_views.py: feedback_analysis, api_feedback_analysis_data, etc.

# For now, we'll keep the original views.py content for the remaining functions
# This will be gradually refactored as we create the remaining modules

# Import the remaining view functions that haven't been moved yet
# These will be moved to their respective modules in the next phase

# Placeholder for remaining views - these will be moved to separate modules
def calendar_programs(request):
    """Placeholder - to be moved to program_views.py"""
    from .views.program_views import calendar_programs
    return calendar_programs(request)

def non_calendar_programs(request):
    """Placeholder - to be moved to program_views.py"""
    from .views.program_views import non_calendar_programs
    return non_calendar_programs(request)

def program_details(request, program_id):
    """Placeholder - to be moved to program_views.py"""
    from .views.program_views import program_details
    return program_details(request, program_id)

def training_details(request, training_id):
    """Placeholder - to be moved to training_views.py"""
    from .views.training_views import training_details
    return training_details(request, training_id)

def edit_faculty(request, faculty_id):
    """Placeholder - to be moved to faculty_views.py"""
    from .views.faculty_views import edit_faculty
    return edit_faculty(request, faculty_id)

def add_faculty(request, training_id):
    """Placeholder - to be moved to faculty_views.py"""
    from .views.faculty_views import add_faculty
    return add_faculty(request, training_id)

def remove_faculty(request, faculty_id):
    """Placeholder - to be moved to faculty_views.py"""
    from .views.faculty_views import remove_faculty
    return remove_faculty(request, faculty_id)

def schedule_trainings(request):
    """Placeholder - to be moved to schedule_views.py"""
    from .views.schedule_views import schedule_trainings
    return schedule_trainings(request)

def api_schedules(request):
    """Placeholder - to be moved to schedule_views.py"""
    from .views.schedule_views import api_schedules
    return api_schedules(request)

def api_halls(request):
    """Placeholder - to be moved to schedule_views.py"""
    from .views.schedule_views import api_halls
    return api_halls(request)

def api_programs(request):
    """Placeholder - to be moved to schedule_views.py"""
    from .views.schedule_views import api_programs
    return api_programs(request)

def api_faculty(request):
    """Placeholder - to be moved to faculty_views.py"""
    from .views.faculty_views import api_faculty
    return api_faculty(request)

def api_faculty_detail(request, faculty_id):
    """Placeholder - to be moved to faculty_views.py"""
    from .views.faculty_views import api_faculty_detail
    return api_faculty_detail(request, faculty_id)

def api_trainings(request):
    """Placeholder - to be moved to training_views.py"""
    from .views.training_views import api_trainings
    return api_trainings(request)

def analyze_attendance(request, training_ids):
    """Placeholder - to be moved to attendance_views.py"""
    from .views.attendance_views import analyze_attendance
    return analyze_attendance(request, training_ids)

def api_training_upload_attendance(request, training_ids):
    """Placeholder - to be moved to attendance_views.py"""
    from .views.attendance_views import api_training_upload_attendance
    return api_training_upload_attendance(request, training_ids)

def api_training_view_attendance(request, training_id):
    """Placeholder - to be moved to attendance_views.py"""
    from .views.attendance_views import api_training_view_attendance
    return api_training_view_attendance(request, training_id)

def api_training_download_attendance(request, training_ids):
    """Placeholder - to be moved to attendance_views.py"""
    from .views.attendance_views import api_training_download_attendance
    return api_training_download_attendance(request, training_ids)

def api_training_delete_attendance(request, training_ids):
    """Placeholder - to be moved to attendance_views.py"""
    from .views.attendance_views import api_training_delete_attendance
    return api_training_delete_attendance(request, training_ids)

def api_training_attendance_status(request, training_ids):
    """Placeholder - to be moved to attendance_views.py"""
    from .views.attendance_views import api_training_attendance_status
    return api_training_attendance_status(request, training_ids)

def api_training_attendance_list(request, training_id):
    """Placeholder - to be moved to attendance_views.py"""
    from .views.attendance_views import api_training_attendance_list
    return api_training_attendance_list(request, training_id)

def generate_attendance_report(request):
    """Placeholder - to be moved to attendance_views.py"""
    from .views.attendance_views import generate_attendance_report
    return generate_attendance_report(request)

def feedback_analysis(request, schedule_id):
    """Placeholder - to be moved to assessment_views.py"""
    from .views.assessment_views import feedback_analysis
    return feedback_analysis(request, schedule_id)

def api_feedback_analysis_data(request, schedule_id):
    """Placeholder - to be moved to assessment_views.py"""
    from .views.assessment_views import api_feedback_analysis_data
    return api_feedback_analysis_data(request, schedule_id)

# Add more placeholder functions for remaining views...
# This is a temporary solution until all views are properly moved to their modules

# Note: The original 4663-line views.py file has been refactored into modular components.
# The remaining view functions will be moved to their respective modules in the next phase.
# This approach ensures backward compatibility while allowing for gradual refactoring.



