from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect
import os
import openpyxl
from collections import Counter
import json
from .forms import ExcelUploadForm, MORUploadForm
from .models import Training, Program, Faculty, TrainingAttendance, TrainingMetrics, Hall, Schedule, MORUpload, Employee, ProgramScheduleDate, Participant, ProgramDocument, TrainingAttendanceFile, Attendance, DetailedSchedule, DetailedScheduleSnapshot
from django.contrib import messages
from django.conf import settings
import datetime
from django.db.models import Count, Q, Sum, F
from django.http import HttpResponseRedirect, JsonResponse, HttpResponse, FileResponse
import shutil
from pathlib import Path
from django.views.decorators.http import require_POST, require_GET, require_http_methods
import pandas as pd
from django.urls import reverse
from datetime import datetime, timedelta
from django.db import models
from django.core.paginator import Paginator, EmptyPage
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.forms.models import model_to_dict
from django.utils import timezone
from django.db import transaction
from django.contrib.admin.views.decorators import staff_member_required
from django.core.management import call_command
from django.middleware.csrf import get_token
from django.core.exceptions import ValidationError
from django.core.validators import validate_email, MinValueValidator, MaxValueValidator
from django.core.files.storage import FileSystemStorage
from django.core.cache import cache
from .assessment_views import (
    feedback_form,
    pre_assessment,
    post_assessment,
    manager_checklist,
    roi_dashboard
)
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.utils.html import escape
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from .serializers import ScheduleTableSerializer
import re
from .assessment_models import FeedbackExcelUpload

# Create your views here.

# Add parse_time function at the top level of the file
def parse_time(t):
    if not t: return None
    try:
        return datetime.strptime(t, '%H:%M').time()
    except ValueError:
        try:
            return datetime.strptime(t, '%I:%M %p').time()
        except Exception:
            return None

def parse_date(date_str):
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except Exception:
        return None

@login_required
def home(request):
    # Get program counts and details
    total_programs = Program.objects.count()
    Calendar_programs = Program.objects.filter(program_type='Calendar').count()
    Non_Calendar_programs = Program.objects.filter(program_type='Non_Calendar').count()
    active_programs = Program.objects.filter(status='active').count()
    completed_programs = Program.objects.filter(status='completed').count()
    upcoming_programs = Program.objects.filter(status='upcoming').count()

    # Get training counts and details
    total_trainings = Training.objects.values('training_name').distinct().count()
    Calendar_trainings = Training.objects.filter(program_type='Calendar').values('training_name').distinct().count()
    Non_Calendar_trainings = Training.objects.filter(program_type='Non_Calendar').values('training_name').distinct().count()
    current_month_trainings = Training.objects.filter(
        start_date__month=datetime.now().month,
        start_date__year=datetime.now().year
    ).values('training_name').distinct().count()
    
    # Get faculty counts and details
    total_faculty = Faculty.objects.count()
    active_faculty = Faculty.objects.filter(is_active=True).count()
    inactive_faculty = Faculty.objects.filter(is_active=False).count()
    faculty_by_dept = Training.objects.values('faculty_dept').annotate(
        count=models.Count('faculty_name', distinct=True)
    ).exclude(faculty_dept__isnull=True).exclude(faculty_dept__exact='')

    # Get participant counts and details using the new Participant model
    total_participants = Participant.objects.count()
    monthly_participants = Participant.objects.filter(
        created_at__gte=datetime.now() - timedelta(days=30)
    ).count()
    participants_by_dept = Participant.objects.values('department').annotate(
        count=models.Count('id')
    ).exclude(department__isnull=True).exclude(department__exact='')

    # Get recent programs
    recent_programs = Program.objects.order_by('-created_at')[:5]

    # Get upcoming trainings
    upcoming_trainings = Training.objects.filter(
        start_date__gte=datetime.now().date()
    ).order_by('start_date')[:5]

    context = {
        # Program statistics
        'total_programs': total_programs,
        'Calendar_programs': Calendar_programs,
        'Non_Calendar_programs': Non_Calendar_programs,
        'active_programs': active_programs,
        'completed_programs': completed_programs,
        'upcoming_programs': upcoming_programs,
        
        # Training statistics
        'total_trainings': total_trainings,
        'Calendar_trainings': Calendar_trainings,
        'Non_Calendar_trainings': Non_Calendar_trainings,
        'current_month_trainings': current_month_trainings,
        
        # Faculty statistics
        'total_faculty': total_faculty,
        'active_faculty': active_faculty,
        'inactive_faculty': inactive_faculty,
        'faculty_by_dept': faculty_by_dept,
        
        # Participant statistics
        'total_participants': total_participants,
        'monthly_participants': monthly_participants,
        'participants_by_dept': participants_by_dept,
        
        # Lists
        'recent_programs': recent_programs,
        'upcoming_trainings': upcoming_trainings,

        
    }
    return render(request, 'dashboard/home.html', context)

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

# Helper to import Excel data into Training model
def import_training_from_excel(file_path):
    errors = []
    try:
        wb = openpyxl.load_workbook(file_path)
        ws = wb.active
        headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]
        print(f"[DEBUG] Headers found: {headers}")
        # Normalize headers for robust matching
        norm_headers = {str(h).strip().replace(' ', '').lower(): i for i, h in enumerate(headers) if h}
        def get_col_idx(name):
            return norm_headers.get(name.replace(' ', '').lower(), None)
        
        # Get indices for all fields
        idx_program_type = get_col_idx('program type')
        idx_program_name = get_col_idx('program name')
        idx_training_name = get_col_idx('training name')
        idx_medium = get_col_idx('medium')
        idx_psi_Non_psi = get_col_idx('psi / Non psi')
        idx_area = get_col_idx('area')
        idx_month = get_col_idx('month')
        idx_start_date = get_col_idx('start date')
        idx_end_date = get_col_idx('end date')
        idx_start_time = get_col_idx('start time')
        idx_end_time = get_col_idx('end time')
        idx_hours = get_col_idx('hours')
        idx_faculty_t_no = get_col_idx('faculty t. no')
        idx_faculty_name = get_col_idx('faculty name')
        idx_faculty_dept = get_col_idx('faculty dept')
        idx_gender = get_col_idx('gender')
        idx_trainee_name = get_col_idx('complete name')
        
        # Create a list to store new records
        new_records = []
        trainee_names_debug = []
        
        # Create a dictionary to store unique faculty members
        faculty_dict = {}
        
        # Create a dictionary to store unique participants
        participant_dict = {}
        
        for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            try:
                trainee_val = row[idx_trainee_name] if idx_trainee_name is not None else ''
                if trainee_val and str(trainee_val).strip():
                    # Create or get participant
                    participant_name = str(trainee_val).strip()
                    if participant_name not in participant_dict:
                        participant, created = Participant.objects.get_or_create(
                            name=participant_name,
                            defaults={
                                'department': row[idx_area] if idx_area is not None else None,
                            }
                        )
                        participant_dict[participant_name] = participant
                    
                program_type_val = row[idx_program_type] if idx_program_type is not None else ''
                program_name_val = row[idx_program_name] if idx_program_name is not None else row[idx_training_name] if idx_training_name is not None else ''
                
                if not program_type_val or str(program_type_val).strip() == '':
                    msg = f"[DEBUG] Skipping row {row_num} due to missing program_type: {row}"
                    print(msg)
                    errors.append(msg)
                    continue
                
                # Improved: Try to find program by name (case-insensitive, trimmed) and type
                program_qs = Program.objects.filter(
                    name__iexact=str(program_name_val).strip(),
                    program_type=program_type_val
                )
                if program_qs.exists():
                    program_obj = program_qs.first()
                    created = False
                else:
                    program_obj = Program.objects.create(
                        name=str(program_name_val).strip(),
                        program_type=program_type_val,
                        description=f'Auto-created for {program_name_val}',
                        start_date=row[idx_start_date] if idx_start_date is not None else datetime.date.today(),
                        end_date=row[idx_end_date] if idx_end_date is not None else datetime.date.today(),
                        status='active',
                    )
                    created = True
                if created:
                    print(f"[DEBUG] Created Program: {program_obj}")
                if len(trainee_names_debug) < 5:
                    trainee_names_debug.append(trainee_val)
                
                # Handle faculty data
                faculty_t_no = str(row[idx_faculty_t_no]).strip() if idx_faculty_t_no is not None and row[idx_faculty_t_no] else None
                faculty_name = str(row[idx_faculty_name]).strip() if idx_faculty_name is not None and row[idx_faculty_name] else None
                faculty_dept = str(row[idx_faculty_dept]).strip() if idx_faculty_dept is not None and row[idx_faculty_dept] else None
                
                # Create or get faculty member
                faculty = None
                if faculty_name and faculty_dept:  # Only create faculty if we have at least name and department
                    faculty_key = f"{faculty_name}_{faculty_dept}_{faculty_t_no}"
                    if faculty_key not in faculty_dict:
                        # Try to find existing faculty member
                        existing_faculty = Faculty.objects.filter(
                            name=faculty_name,
                            faculty_dept=faculty_dept,
                            faculty_t_no=faculty_t_no
                        ).first()
                        
                        if existing_faculty:
                            faculty = existing_faculty
                        else:
                            # Create new faculty member
                            faculty = Faculty.objects.create(
                                name=faculty_name,
                                faculty_dept=faculty_dept,
                                faculty_t_no=faculty_t_no,
                                email='',  # Default empty email
                                phone=''   # Default empty phone
                            )
                        faculty_dict[faculty_key] = faculty
                    else:
                        faculty = faculty_dict[faculty_key]
                
                # Create training record
                training = Training(
                    program_type=program_type_val,
                    training_name=row[idx_training_name] if idx_training_name is not None else '',
                    medium=row[idx_medium] if idx_medium is not None else '',
                    psi_Non_psi=row[idx_psi_Non_psi] if idx_psi_Non_psi is not None else '',
                    area=row[idx_area] if idx_area is not None else '',
                    month=row[idx_month] if idx_month is not None else '',
                    start_date=row[idx_start_date] if idx_start_date is not None else datetime.date.today(),
                    end_date=row[idx_end_date] if idx_end_date is not None else datetime.date.today(),
                    start_time=row[idx_start_time] if idx_start_time is not None else datetime.time(0,0),
                    end_time=row[idx_end_time] if idx_end_time is not None else datetime.time(0,0),
                    hours=row[idx_hours] if idx_hours is not None else 0,
                    gender=row[idx_gender] if idx_gender is not None else '',
                    trainee_name=trainee_val,
                    program=program_obj
                )
                training.save()
                
                # Add faculty to training if exists
                if faculty:
                    training.faculty.add(faculty)
                
                new_records.append(training)
                
            except Exception as e:
                msg = f"[DEBUG] Error on row {row_num}: {e}"
                print(msg)
                errors.append(msg)
                continue
                
        print(f"[DEBUG] First 5 trainee names imported: {trainee_names_debug}")
        print(f"[DEBUG] Imported {len(new_records)} Training records.")
        print(f"[DEBUG] Created/Updated {len(faculty_dict)} unique Faculty records.")
        print(f"[DEBUG] Created/Updated {len(participant_dict)} unique Participant records.")
        
        return errors
    except Exception as e:
        print(f"[DEBUG] Error importing Excel file: {e}")
        return [str(e)]

def is_staff_or_admin(user):
    return user.is_staff or user.is_superuser

ALLOWED_EXTENSIONS = {'xlsx', 'xls'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

def validate_excel_file(file):
    errors = []
    # Check file extension
    ext = os.path.splitext(file.name)[1].lower().lstrip('.')
    if ext not in ALLOWED_EXTENSIONS:
        errors.append(f'File type not allowed. Allowed types: {", ".join(ALLOWED_EXTENSIONS)}')
    
    # Check file size
    if file.size > MAX_FILE_SIZE:
        errors.append(f'File size exceeds maximum limit of {MAX_FILE_SIZE/1024/1024}MB')
    
    return errors

@staff_member_required
@login_required
def upload_excel(request):
    if request.method == 'POST':
        form = ExcelUploadForm(request.POST, request.FILES)
        if form.is_valid():
            excel_file = request.FILES['file']  # Changed from 'excel_file' to 'file'
            
            # Validate file
            errors = validate_excel_file(excel_file)
            if errors:
                for error in errors:
                    messages.error(request, error)
                return render(request, 'dashboard/upload_excel.html', {'form': form})
            
            # Save file with secure name
            fs = FileSystemStorage(location=settings.EXCEL_FILES_PATH)
            filename = fs.save(f"{timezone.now().strftime('%Y%m%d_%H%M%S')}_{excel_file.name}", excel_file)
            
            try:
                # Process file
                errors = import_training_from_excel(os.path.join(settings.EXCEL_FILES_PATH, filename))
                if errors:
                    for error in errors:
                        messages.error(request, error)
                else:
                    messages.success(request, 'File uploaded and processed successfully')
            except Exception as e:
                messages.error(request, f'Error processing file: {str(e)}')
                # Clean up file on error
                fs.delete(filename)
            
            return redirect('dashboard:uploaded-files')
    else:
        form = ExcelUploadForm()
    return render(request, 'dashboard/upload_excel.html', {'form': form})

@staff_member_required
@login_required
def sync_onedrive(request):
    if not settings.ONEDRIVE_ENABLED:
        messages.error(request, 'OneDrive sync is disabled')
        return redirect('dashboard:dashboard-home')
    
    folder = settings.ONEDRIVE_PATH
    success = True
    imported_files = []
    failed_files = []
    
    # Import from all Excel files
    for fname in os.listdir(folder):
        if fname.endswith('.xlsx'):
            try:
                file_path = os.path.join(folder, fname)
                if import_training_from_excel(file_path):
                    imported_files.append(fname)
                else:
                    failed_files.append(fname)
            except Exception as e:
                failed_files.append(fname)
                continue
    
    if imported_files:
        messages.success(request, f'Successfully imported {len(imported_files)} files')
    if failed_files:
        messages.warning(request, f'Failed to import {len(failed_files)} files')
    
    return redirect('dashboard:dashboard-home')

@login_required
def uploaded_files(request):
    files = []
    missing_files = []
    
    # Get local files
    local_files = [f.name for f in settings.EXCEL_FILES_PATH.glob('*.xlsx')]
    files.extend(local_files)
    
    # Get OneDrive files if enabled
    if settings.ONEDRIVE_ENABLED:
        onedrive_files = [f for f in os.listdir(settings.ONEDRIVE_PATH) if f.endswith('.xlsx')]
        for file in onedrive_files:
            if file not in local_files:
                # Copy from OneDrive to local storage if not present
                try:
                    onedrive_path = os.path.join(settings.ONEDRIVE_PATH, file)
                    local_path = settings.EXCEL_FILES_PATH / file
                    shutil.copy2(onedrive_path, local_path)
                    files.append(file)
                except Exception as e:
                    missing_files.append(file)
            else:
                files.append(file)
    
    # Remove duplicates and sort
    files = sorted(list(set(files)))
    
    return render(request, 'dashboard/uploaded_files.html', {
        'files': files,
        'missing_files': missing_files,
        'settings': settings
    })

@staff_member_required
@login_required
def delete_uploaded_file(request, filename):
    # Delete from local storage
    local_file_path = settings.EXCEL_FILES_PATH / filename
    if local_file_path.exists():
        local_file_path.unlink()
    
    # Delete from OneDrive if enabled
    if settings.ONEDRIVE_ENABLED:
        onedrive_file_path = os.path.join(settings.ONEDRIVE_PATH, filename)
        if os.path.exists(onedrive_file_path):
            os.remove(onedrive_file_path)
    
    # Clear all Training records
    Training.objects.all().delete()
    # Re-import all remaining Excel files
    for fname in settings.EXCEL_FILES_PATH.glob('*.xlsx'):
        import_training_from_excel(fname)
    if settings.ONEDRIVE_ENABLED:
        for fname in os.listdir(settings.ONEDRIVE_PATH):
            if fname.endswith('.xlsx'):
                file_path = os.path.join(settings.ONEDRIVE_PATH, fname)
                import_training_from_excel(file_path)

    messages.success(request, f'File {filename} deleted successfully')
    return redirect('dashboard:dashboard-home')

@staff_member_required
@login_required
def edit_excel(request, filename):
    if request.method == 'POST':
        try:
            # Get the file path
            file_path = settings.EXCEL_FILES_PATH / filename
            if not file_path.exists():
                # Try to copy from OneDrive if not in local storage
                if settings.ONEDRIVE_ENABLED:
                    onedrive_path = os.path.join(settings.ONEDRIVE_PATH, filename)
                    if os.path.exists(onedrive_path):
                        shutil.copy2(onedrive_path, file_path)
                    else:
                        return JsonResponse({
                            'success': False,
                            'error': f'File {filename} not found in local storage or OneDrive'
                        })
                else:
                    return JsonResponse({
                        'success': False,
                        'error': f'File {filename} not found'
                    })
            
            # Read the Excel file
            try:
                df = pd.read_excel(file_path)
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'error': f'Error reading Excel file: {str(e)}'
                })
            
            # Update the data
            try:
                for key, value in request.POST.items():
                    if key.startswith('cell_'):
                        _, row, col = key.split('_')
                        row, col = int(row), int(col)
                        if row < len(df) and col < len(df.columns):
                            df.iloc[row, col] = value
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'error': f'Error updating data: {str(e)}'
                })
            
            # Save the changes
            try:
                # Create a temporary file
                temp_file = file_path.with_suffix('.tmp')
                df.to_excel(temp_file, index=False)
                
                # If save was successful, replace the original file
                if temp_file.exists():
                    # Close any open handles to the original file
                    import gc
                    gc.collect()
                    
                    # Remove the original file and rename the temp file
                    file_path.unlink()
                    temp_file.rename(file_path)
                
                # If OneDrive is enabled, update there too
                if settings.ONEDRIVE_ENABLED:
                    onedrive_path = os.path.join(settings.ONEDRIVE_PATH, filename)
                    df.to_excel(onedrive_path, index=False)
                
                # Reimport the edited file
                import_training_from_excel(file_path)
                
                return JsonResponse({
                    'success': True,
                    'message': f'Changes to {filename} saved successfully',
                    'redirect_url': reverse('dashboard:uploaded-files')
                })
                
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'error': f'Error saving changes: {str(e)}'
                })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            })
    
    # GET request - show the form
    try:
        # Get the file path
        file_path = settings.EXCEL_FILES_PATH / filename
        if not file_path.exists():
            # Try to copy from OneDrive if not in local storage
            if settings.ONEDRIVE_ENABLED:
                onedrive_path = os.path.join(settings.ONEDRIVE_PATH, filename)
                if os.path.exists(onedrive_path):
                    shutil.copy2(onedrive_path, file_path)
                else:
                    messages.error(request, f'File {filename} not found in local storage or OneDrive')
                    return redirect('dashboard:uploaded-files')
            else:
                messages.error(request, f'File {filename} not found')
                return redirect('dashboard:uploaded-files')
        
        # Read the Excel file
        try:
            df = pd.read_excel(file_path)
        except Exception as e:
            messages.error(request, f'Error reading Excel file: {str(e)}')
            return redirect('dashboard:uploaded-files')
        
        # Convert to HTML table with editable cells
        table_html = '<table class="table table-bordered table-striped">'
        # Add headers
        table_html += '<thead><tr>'
        for col in df.columns:
            table_html += f'<th>{col}</th>'
        table_html += '</tr></thead>'
        # Add body
        table_html += '<tbody>'
        for i, row in df.iterrows():
            table_html += '<tr>'
            for j, value in enumerate(row):
                table_html += f'<td><input type="text" name="cell_{i}_{j}" value="{value}" class="form-control"></td>'
            table_html += '</tr>'
        table_html += '</tbody></table>'
        
        return render(request, 'dashboard/edit_excel.html', {
            'filename': filename,
            'table_html': table_html
        })
        
    except Exception as e:
        messages.error(request, f'Error reading file: {str(e)}')
        return redirect('dashboard:uploaded-files')

@require_GET
@login_required
def dashboard_data(request):
    try:
        trainings = Training.objects.all()
        program_types = list(trainings.values_list('program_type', flat=True).distinct())
        departments = list(trainings.values_list('faculty_dept', flat=True).distinct())
        months = list(trainings.values_list('month', flat=True).distinct())
        selected_program_type = request.GET.get('program_type')
        selected_department = request.GET.get('department')
        selected_month = request.GET.get('month')
        if selected_program_type:
            trainings = trainings.filter(program_type=selected_program_type)
        if selected_department:
            trainings = trainings.filter(faculty_dept=selected_department)
        if selected_month:
            trainings = trainings.filter(month=selected_month)
        summary = {
            'total_trainings': trainings.values('training_name').distinct().count(),
            'total_faculty': trainings.values('faculty_name').distinct().count(),
            'total_program_types': trainings.values('program_type').distinct().count(),
            'total_departments': trainings.values('faculty_dept').distinct().count(),
            'total_trainees': trainings.values('trainee_name').exclude(trainee_name__isnull=True).exclude(trainee_name__exact='').distinct().count(),
        }
        program_type_counts = trainings.values('program_type').annotate(count=Count('program_type')).order_by('-count')
        department_counts = trainings.values('faculty_dept').annotate(count=Count('faculty_dept')).order_by('-count')
        monthly_counts = trainings.values('month').annotate(count=Count('month')).order_by('month')
        summary['program_type_dist'] = {pt['program_type']: pt['count'] for pt in program_type_counts}
        summary['department_dist'] = {d['faculty_dept']: d['count'] for d in department_counts}
        summary['monthly_dist'] = {m['month']: m['count'] for m in monthly_counts}
        return JsonResponse({
            'summary': summary,
            'program_type_labels': list(summary['program_type_dist'].keys()),
            'program_type_values': list(summary['program_type_dist'].values()),
            'department_labels': list(summary['department_dist'].keys()),
            'department_values': list(summary['department_dist'].values()),
            'monthly_labels': list(summary['monthly_dist'].keys()),
            'monthly_values': list(summary['monthly_dist'].values()),
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def calendar_programs(request):
    # Get all trainings with program_type 'Calendar Program'
    trainings = Training.objects.filter(program_type='Calendar Program').order_by('training_name')
    return render(request, 'dashboard/programs.html', {
        'trainings': trainings,
        'program_type': 'Calendar Program',
    })

@login_required
def non_calendar_programs(request):
    # Get all trainings with program_type 'Non Calendar Program'
    trainings = Training.objects.filter(program_type='Non Calendar Program').order_by('training_name')
    return render(request, 'dashboard/programs.html', {
        'trainings': trainings,
        'program_type': 'Non Calendar Program',
    })

@login_required
def program_details(request, program_id):
    program = get_object_or_404(Program, id=program_id)
    schedules = Schedule.objects.filter(program=program).order_by('start_date')
    
    context = {
        'program': program,
        'schedules': schedules,
    }
    return render(request, 'dashboard/program_details.html', context)

@login_required
def training_details(request, training_id):
    training = get_object_or_404(Training, id=training_id)
    faculty = training.faculty.all()
    attendance = training.attendance.first()
    metrics = training.metrics.first()
    return render(request, 'dashboard/training_details.html', {
        'training': training,
        'faculty': faculty,
        'attendance': attendance,
        'metrics': metrics
    })

@require_http_methods(["POST"])
def edit_faculty(request, faculty_id):
    try:
        faculty = get_object_or_404(Faculty, id=faculty_id)
        data = json.loads(request.body)
        
        # Update faculty fields
        faculty.name = data.get('name', faculty.name)
        faculty.faculty_dept = data.get('faculty_dept', faculty.faculty_dept)
        faculty.faculty_t_no = data.get('faculty_t_no', faculty.faculty_t_no)
        faculty.email = data.get('email', faculty.email)
        faculty.phone = data.get('phone', faculty.phone)
        
        faculty.save()
        
        return JsonResponse({
            'success': True,
            'faculty': {
                'id': faculty.id,
                'name': faculty.name,
                'faculty_dept': faculty.faculty_dept,
                'faculty_t_no': faculty.faculty_t_no,
                'email': faculty.email,
                'phone': faculty.phone
            }
        })
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_http_methods(["POST"])
def add_faculty(request, training_id):
    try:
        training = get_object_or_404(Training, id=training_id)
        data = json.loads(request.body)
        # Try to find existing faculty by unique fields
        faculty = None
        faculty_t_no = data.get('faculty_t_no')
        name = data.get('name')
        faculty_dept = data.get('faculty_dept')
        if faculty_t_no:
            faculty = Faculty.objects.filter(faculty_t_no=faculty_t_no).first()
        if not faculty and name and faculty_dept:
            faculty = Faculty.objects.filter(name=name, faculty_dept=faculty_dept).first()
        if not faculty:
            faculty = Faculty.objects.create(
                name=name,
                faculty_dept=faculty_dept,
                faculty_t_no=faculty_t_no,
                email=data.get('email', ''),
                phone=data.get('phone', '')
            )
        # Add faculty to training if not already added
        training.faculty.add(faculty)
        return JsonResponse({
            'success': True,
            'faculty': {
                'id': faculty.id,
                'name': faculty.name,
                'faculty_dept': faculty.faculty_dept,
                'faculty_t_no': faculty.faculty_t_no,
                'email': faculty.email,
                'phone': faculty.phone
            }
        })
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
def remove_faculty(request, faculty_id):
    if request.method == 'POST':
        try:
            faculty = get_object_or_404(Faculty, id=faculty_id)
            # Check if faculty is associated with any training
            if faculty.trainings.exists():
                # Remove faculty from all associated trainings
                faculty.trainings.clear()
            # Now delete the faculty
            faculty.delete()
            return JsonResponse({
                'success': True,
                'message': 'Faculty member removed successfully'
            })
        except Faculty.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Faculty member not found'
            }, status=404)
        except Exception as e:
            import traceback
            print('Error removing faculty:', e)
            traceback.print_exc()
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)
    return JsonResponse({
        'success': False,
        'error': 'Invalid request method'
    }, status=405)

@login_required
def update_training(request, training_id):
    if request.method == 'POST':
        training = get_object_or_404(Training, id=training_id)
        try:
            if request.content_type == 'application/json':
                data = json.loads(request.body)
                # Update training fields
                if 'name' in data:
                    training.training_name = data['name']
                if 'content' in data:
                    training.content = data['content']
                if 'benefits' in data:
                    training.benefits = data['benefits']
                if 'program_type' in data:
                    if data['program_type'] not in [choice[0] for choice in Training.PROGRAM_TYPES]:
                        raise ValueError(f"Invalid program_type: {data['program_type']}")
                    training.program_type = data['program_type']
                if 'medium' in data:
                    training.medium = data['medium']
                if 'area' in data:
                    training.area = data['area']
            else:
                # Handle form data
                if 'name' in request.POST:
                    training.training_name = request.POST['name']
                if 'content' in request.POST:
                    training.content = request.POST['content']
                if 'benefits' in request.POST:
                    training.benefits = request.POST['benefits']
                if 'program_type' in request.POST:
                    if request.POST['program_type'] not in [choice[0] for choice in Training.PROGRAM_TYPES]:
                        raise ValueError(f"Invalid program_type: {request.POST['program_type']}")
                    training.program_type = request.POST['program_type']
                if 'medium' in request.POST:
                    training.medium = request.POST['medium']
                if 'area' in request.POST:
                    training.area = request.POST['area']

            training.save()
            return JsonResponse({
                'success': True,
                'training': {
                    'id': training.id,
                    'name': training.training_name,
                    'content': training.content,
                    'benefits': training.benefits,
                    'program_type': training.program_type,
                    'medium': training.medium,
                    'area': training.area
                }
            })
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'error': 'Invalid request'}, status=400)

@login_required
def generate_report(request, training_id):
    training = get_object_or_404(Training, id=training_id)
    metrics = TrainingMetrics.objects.filter(training=training).order_by('-date')
    context = {
        'training': training,
        'metrics': metrics
    }
    return render(request, 'dashboard/training_report.html', context)

@login_required
def edit_training(request, training_id):
    if request.method == 'POST':
        training = get_object_or_404(Training, id=training_id)
        try:
            training.training_name = request.POST.get('training_name')
            training.program_type = request.POST.get('program_type')
            training.medium = request.POST.get('medium')
            training.area = request.POST.get('area')
            training.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@staff_member_required
@login_required
def delete_training(request, training_id):
    if request.method == 'POST':
        training = get_object_or_404(Training, id=training_id)
        try:
            training.delete()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def update_training_content(request, training_id):
    if request.method == 'POST':
        training = get_object_or_404(Training, id=training_id)
        try:
            # Accept 'content' field
            training.content = request.POST.get('content')
            training.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def update_training_benefits(request, training_id):
    if request.method == 'POST':
        training = get_object_or_404(Training, id=training_id)
        try:
            # Accept 'benefits' field
            training.benefits = request.POST.get('benefits')
            training.save()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@require_http_methods(["POST"])
@login_required
def add_program(request):
    if not request.headers.get('X-CSRFToken'):
        return JsonResponse({'error': 'CSRF token missing'}, status=403)
    
    try:
        data = json.loads(request.body)
        print("\nParsed request data:")
        print(f"Name: {data.get('name')}")
        print(f"Description: {data.get('description')}")
        print(f"Category: {data.get('category')}")
        print(f"Program Type: {data.get('program_type')}")
        print(f"Start Date: {data.get('start_date')}")
        print(f"End Date: {data.get('end_date')}")
        print(f"Faculty Name: {data.get('faculty_name')}")
        print(f"Faculty T. No: {data.get('faculty_t_no')}")
        print(f"Faculty Dept: {data.get('faculty_dept')}")

        name = data.get('name')
        description = data.get('description')
        category = data.get('category')
        program_type = data.get('program_type', 'Calendar Program')  # Default to Calendar Program if not specified
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        faculty_name = data.get('faculty_name', '')
        faculty_t_no = data.get('faculty_t_no', '')
        faculty_dept = data.get('faculty_dept', '')

        if not all([name, category, program_type]):
            print("\nValidation Error: Missing required fields")
            print(f"Name provided: {bool(name)}")
            print(f"Category provided: {bool(category)}")
            print(f"Program Type provided: {bool(program_type)}")
            return JsonResponse({'success': False, 'error': 'Name, category, and program type are required fields.'}, status=400)

        print("\nCreating program with data:")
        program_data = {
            'name': name,
            'category': category,
            'description': description,
            'program_type': program_type,
            'start_date': start_date if start_date else None,
            'end_date': end_date if end_date else None,
            'status': 'active'
        }
        print(f"Program data: {program_data}")

        existing = Program.objects.filter(
            name=name,
            category=category,
            program_type=program_type
        ).first()
        if existing:
            program = existing
            created = False
        else:
            program = Program.objects.create(**program_data)
            created = True

        # If faculty info is provided, create a Training for this program with faculty fields
        if faculty_name:
            print("\nCreating training with faculty info...")
            try:
                Training.objects.create(
                    program=program,
                    program_type=program_type,  # Use the same program_type as the program
                    training_name=name,
                    faculty_name=faculty_name,
                    faculty_t_no=faculty_t_no,
                    faculty_dept=faculty_dept,
                    start_date=start_date if start_date else None,
                    end_date=end_date if end_date else None
                )
                print("Training created successfully.")
            except Exception as e:
                print(f"\nError creating training: {str(e)}")
                print(f"Error type: {type(e)}")
                # Don't raise here, as program was created successfully

        response_data = {
            'success': True,
            'program': {
                'id': program.id,
                'name': program.name,
                'category': program.category,
                'description': program.description,
                'program_type': program.program_type,
                'start_date': str(program.start_date) if program.start_date else None,
                'end_date': str(program.end_date) if program.end_date else None,
                'status': program.status
            }
        }
        print("\nSending response:")
        print(f"Response data: {response_data}")
        return JsonResponse(response_data)
    except json.JSONDecodeError as e:
        print(f"\nJSON Decode Error: {str(e)}")
        return JsonResponse({'success': False, 'error': f'Invalid JSON data: {str(e)}'}, status=400)
    except Exception as e:
        print(f"\nUnexpected Error: {str(e)}")
        print(f"Error type: {type(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

print(list(Training.objects.values_list('program_type', flat=True).distinct()))

@login_required
def all_programs(request):
    programs = Program.objects.all().order_by('-created_at')
    context = {
        'programs': programs,
    }
    return render(request, 'dashboard/all_programs.html', context)

@staff_member_required
@login_required
def delete_program(request, program_id):
    try:
        program = get_object_or_404(Program, id=program_id)
        program.delete()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_http_methods(["POST"])
@login_required
def create_training(request):
    if not request.headers.get('X-CSRFToken'):
        return JsonResponse({'error': 'CSRF token missing'}, status=403)
    
    try:
        data = json.loads(request.body)
        program_id = data.get('program_id')
        training_name = data.get('training_name', 'Default Training')
        faculty_name = data.get('faculty_name', '')
        faculty_t_no = data.get('faculty_t_no', '')
        faculty_dept = data.get('faculty_dept', '')
        program = get_object_or_404(Program, id=program_id)
        training = Training.objects.create(
            program=program,
            program_type=program.program_type,  # Use the program's program_type
            training_name=training_name,
            faculty_name=faculty_name,
            faculty_t_no=faculty_t_no,
            faculty_dept=faculty_dept
        )
        return JsonResponse({'success': True, 'training_id': training.id})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@require_POST
@login_required
def update_program(request, program_id):
    try:
        program = get_object_or_404(Program, id=program_id)
        data = json.loads(request.body)
        name = data.get('name')
        description = data.get('description')
        category = data.get('category')
        if name:
            program.name = name
        if description is not None:
            program.description = description
        if category:
            program.category = category
        program.save()
        return JsonResponse({'success': True, 'program': {'id': program.id, 'name': program.name, 'description': program.description, 'category': program.category}})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

def calendar_view(request):
    """View for the calendar page."""
    return render(request, 'dashboard/scheduling.html')

@login_required
@csrf_exempt  # Add CSRF exemption since we're handling it in the template
def schedule_trainings(request):
    """View for scheduling trainings for a specific program."""
    from datetime import datetime
    try:
        program_id = request.GET.get('program_id')
        trainings = request.GET.get('trainings', '').split(',')
        # Remove empty strings and non-numeric values
        trainings = [t for t in trainings if str(t).isdigit()]
        program_type = request.GET.get('program_type')
        selected_date_str = request.GET.get('selected_date')
        selected_date = None
        if selected_date_str:
            try:
                selected_date = datetime.strptime(selected_date_str, "%Y-%m-%d").date()
            except ValueError:
                selected_date = None
        print(f"Debug - Received request with program_id: {program_id}, trainings: {trainings}, program_type: {program_type}, selected_date: {selected_date}")
        if not program_id:
            print("Debug - No program_id provided, redirecting to calendar")
            return JsonResponse({'error': 'Program ID is required'}, status=400)
        try:
            program = Program.objects.get(id=program_id)
            print(f"Debug - Found program: {program.name}")
            
            # Get selected trainings
            if not trainings:
                selected_trainings = Training.objects.filter(program=program)
            else:
                selected_trainings = Training.objects.filter(id__in=trainings)
            print(f"Debug - Found {len(selected_trainings)} trainings")
            
            # Get all faculty with their details
            faculty = list(Faculty.objects.all().values('id', 'name', 'faculty_dept', 'faculty_t_no'))
            halls = list(Hall.objects.all().values('id', 'name', 'capacity'))
            
            # Use selected_date directly, or today's date as fallback
            default_date = selected_date or datetime.now().date()
            
            # Get existing schedules for these trainings
            existing_schedules = Schedule.objects.filter(
                training__in=selected_trainings,
                date=default_date  # Only get schedules for the selected date
            ).select_related('faculty', 'hall', 'training', 'program').prefetch_related('training__faculty')
            
            # Convert existing_schedules to list and format dates/times
            existing_schedules_list = []
            for sched in existing_schedules:
                print(f"\n[DEBUG] Processing schedule {sched.id} for training {sched.training.id if sched.training else 'None'}")
                # Get all faculty P No. for this training (if available)
                faculty_pnos = []
                if sched.training:
                    # Get all faculty associated with this training
                    faculty_qs = sched.training.faculty.all()
                    print(f"[DEBUG] Found {faculty_qs.count()} faculty members for training")
                    for f in faculty_qs:
                        print(f"[DEBUG] Processing faculty {f.id}: {f.name}")
                        # First try to get P No. from Employee model
                        fac_tno = (f.faculty_t_no or '').strip().upper()
                        print(f"[DEBUG] Faculty T No: '{fac_tno}'")
                        emp = Employee.objects.filter(pers_no__iexact=fac_tno).first() if fac_tno else None
                        print(f"[DEBUG] Found Employee: {emp.pers_no if emp else 'None'}")
                        
                        # Use Employee P No. if available, otherwise use faculty_t_no, or 'N/A'
                        p_no = emp.pers_no if emp and emp.pers_no else fac_tno if fac_tno else 'N/A'
                        print(f"[DEBUG] Final P No: '{p_no}'")
                        if p_no != 'N/A':  # Only add non-N/A P No.s
                            faculty_pnos.append(p_no)
                
                # If no valid P No.s found, use 'N/A'
                if not faculty_pnos:
                    faculty_pnos = ['N/A']
                print(f"[DEBUG] Final faculty_pnos list: {faculty_pnos}")
                
                schedule_dict = {
                    'id': sched.id,
                    'training_id': sched.training.id if sched.training else None,
                    'faculty_id': sched.faculty.id if sched.faculty else None,
                    'hall_id': sched.hall.id if sched.hall else None,
                    'date': sched.date.strftime('%Y-%m-%d') if sched.date else None,
                    'start_time': sched.start_time.strftime('%H:%M') if sched.start_time else None,
                    'end_time': sched.end_time.strftime('%H:%M') if sched.end_time else None,
                    'duration': sched.duration,
                    'students': sched.students,
                    'equipment': sched.equipment,
                    'status': sched.status,
                    'faculty_name': sched.faculty.name if sched.faculty else '',
                    'faculty_dept': sched.faculty.faculty_dept if sched.faculty else 'N/A',
                    'faculty_gender': sched.faculty.gender_key if sched.faculty else 'N/A',
                    'hall': sched.hall.name if sched.hall else '',
                    'hall_id': sched.hall.id if sched.hall else None,
                    'hall_capacity': sched.hall.capacity if sched.hall and hasattr(sched.hall, 'capacity') else 'N/A',
                    'program_type': sched.program_type if hasattr(sched, 'program_type') else 'Calendar Program',
                    'program': sched.program.name if sched.program else '',
                    'training_name': sched.training.training_name if sched.training else '',
                    'document_url': sched.document.url if sched.document else None,
                    'faculty_t_nos': faculty_pnos,
                    'faculty_alt': sched.alt_faculty.name if sched.alt_faculty else 'N/A',
                    'p_no_alt': sched.alt_faculty.faculty_t_no if sched.alt_faculty else 'N/A',
                    'alt_faculty_gender': sched.alt_faculty.gender_key if sched.alt_faculty else 'N/A',
                    'notified_unnotified': 'Unnotified'  # Default value for now
                }
                # Convert Python None to JavaScript null
                for key, value in schedule_dict.items():
                    if value is None:
                        schedule_dict[key] = None
                existing_schedules_list.append(schedule_dict)
            
            # Convert to JSON string to ensure proper serialization
            import json
            existing_schedules_json = json.dumps(existing_schedules_list)
            
            # Convert selected_trainings to list of dicts for JSON
            trainings_list = [{
                'id': t.id,
                'name': t.training_name,
                'program_type': t.program_type
            } for t in selected_trainings]
            
            # Annotate each training with its schedule for the selected date
            for training in selected_trainings:
                training.schedule_for_selected_date = None
                for sched in existing_schedules_list:
                    if sched['training_id'] == training.id and sched['date'] == default_date.strftime('%Y-%m-%d'):
                        training.schedule_for_selected_date = sched
                        break
            
            # Return JSON response for API requests
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'program': {
                        'id': program.id,
                        'name': program.name,
                        'program_type': program.program_type
                    },
                    'trainings': trainings_list,
                    'faculty': faculty,
                    'halls': halls,
                    'selected_date': default_date.strftime('%Y-%m-%d'),
                    'existing_schedules': existing_schedules_list
                })
            
            # Return HTML template for regular requests
            context = {
                'program': program,
                'trainings': selected_trainings,
                'faculty': faculty,
                'halls': halls,
                'selected_date': default_date.strftime('%Y-%m-%d'),
                'existing_schedules': existing_schedules_list,  # For template rendering
                'existing_schedules_json': existing_schedules_json,  # For JS
                'default_start_date': default_date,
                'default_end_date': default_date,
                'scheduleData': existing_schedules_list  # Add this line for FullCalendar
            }
            
            return render(request, 'dashboard/schedule_trainings.html', context)
            
        except Program.DoesNotExist:
            print("Debug - Program not found, redirecting to calendar")
            return JsonResponse({'error': 'Program not found'}, status=404)
            
    except Exception as e:
        print(f"Debug - Error in schedule_trainings: {str(e)}")
        import traceback
        print(traceback.format_exc())
        # Return a JSON error response
        return JsonResponse({
            'error': 'An error occurred while loading the schedule page',
            'details': str(e)
        }, status=500)

@login_required
@csrf_exempt
def api_halls(request):
    if request.method == 'GET':
        halls = Hall.objects.all().values('id', 'name', 'capacity', 'location')
        return JsonResponse(list(halls), safe=False)
    elif request.method == 'POST':
        if not request.headers.get('X-CSRFToken'):
            return JsonResponse({'error': 'CSRF token missing'}, status=403)
        import json
        data = json.loads(request.body)
        try:
            hall = Hall.objects.create(
                name=data['name'],
                capacity=data['capacity'],
                location=data.get('location', '')
            )
            return JsonResponse({'success': True, 'hall': {'id': hall.id, 'name': hall.name, 'capacity': hall.capacity, 'location': hall.location}})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)

@login_required
@csrf_exempt
def api_programs(request):
    if request.method == 'GET':
        programs = Program.objects.all().values('id', 'name', 'category', 'description', 'program_type')
        return JsonResponse(list(programs), safe=False)
    elif request.method == 'POST':
        if not request.headers.get('X-CSRFToken'):
            return JsonResponse({'error': 'CSRF token missing'}, status=403)
        try:
            data = json.loads(request.body)
            print(f"Received program data: {data}")  # Debug log
            
            # Validate required fields
            required_fields = ['name', 'category', 'program_type']
            missing_fields = [field for field in required_fields if not data.get(field)]
            if missing_fields:
                return JsonResponse({
                    'success': False,
                    'error': f'Missing required fields: {", ".join(missing_fields)}'
                }, status=400)
            
            # Use transaction to ensure atomicity
            with transaction.atomic():
                # Create the program
                existing = Program.objects.filter(
                    name=data['name'],
                    category=data['category'],
                    program_type=data['program_type']
                ).first()
                if existing:
                    program = existing
                else:
                    program = Program.objects.create(
                        name=data['name'],
                        category=data['category'],
                        description=data.get('description', ''),
                        program_type=data['program_type'],
                        start_date=datetime.strptime(data['start_date'], '%Y-%m-%d').date() if data.get('start_date') else None,
                        end_date=datetime.strptime(data['end_date'], '%Y-%m-%d').date() if data.get('end_date') else None,
                        status='active'
                    )
                
                # Create trainings for this program if provided
                trainings = []
                if 'trainings' in data and isinstance(data['trainings'], list):
                    for training_id in data['trainings']:
                        try:
                            training = Training.objects.get(id=training_id)
                            training.program = program
                            training.save()
                            trainings.append({
                                'id': training.id,
                                'name': training.training_name
                            })
                        except Training.DoesNotExist:
                            print(f"Training with ID {training_id} not found")  # Debug log
                            continue
                
                response_data = {
                    'success': True,
                    'program': {
                        'id': program.id,
                        'name': program.name,
                        'category': program.category,
                        'description': program.description,
                        'program_type': program.program_type,
                        'start_date': program.start_date.isoformat() if program.start_date else None,
                        'end_date': program.end_date.isoformat() if program.end_date else None,
                        'trainings': trainings
                    }
                }
                print(f"Sending response: {response_data}")  # Debug log
                return JsonResponse(response_data)
            
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {str(e)}")  # Debug log
            return JsonResponse({
                'success': False,
                'error': f'Invalid JSON data: {str(e)}'
            }, status=400)
        except ValueError as e:
            print(f"Value error: {str(e)}")  # Debug log
            return JsonResponse({
                'success': False,
                'error': f'Invalid data format: {str(e)}'
            }, status=400)
        except Exception as e:
            print(f"Unexpected error: {str(e)}")  # Debug log
            import traceback
            print(f"Traceback: {traceback.format_exc()}")  # Debug log
            return JsonResponse({
                'success': False,
                'error': f'Error creating program: {str(e)}'
            }, status=500)
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)

@login_required
@csrf_exempt
def api_faculty(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
        
    if request.method == 'GET':
        try:
            # Return all unique departments if requested
            if request.GET.get('all_departments') == '1':
                depts = Faculty.objects.values_list('faculty_dept', flat=True).distinct()
                return JsonResponse(list(filter(None, depts)), safe=False)
            # Return all unique genders if requested
            if request.GET.get('all_genders') == '1':
                genders = Faculty.objects.values_list('gender_key', flat=True).distinct()
                return JsonResponse(list(filter(None, genders)), safe=False)
            # Get search parameter
            search = request.GET.get('search', '').strip()
            faculty = Faculty.objects.all()
            # Filter by department if provided
            faculty_dept = request.GET.get('faculty_dept')
            if faculty_dept:
                faculty = faculty.filter(faculty_dept=faculty_dept)
            # Filter by gender if provided (use gender_key field)
            gender = request.GET.get('gender')
            if gender:
                faculty = faculty.filter(gender_key=gender)
            # Apply search filter if search term exists
            if search:
                words = search.split()
                for word in words:
                    faculty = faculty.filter(name__icontains=word)
                # Still allow search by t_no or dept as before
                faculty = faculty | Faculty.objects.filter(
                    Q(faculty_t_no__icontains=search) |
                    Q(faculty_dept__icontains=search)
                )
            faculty = faculty.order_by('name')
            data = []
            for f in faculty:
                data.append({
                    'id': f.id,
                    'name': f.name,
                    'faculty_dept': f.faculty_dept,
                    'faculty_t_no': f.faculty_t_no,
                    'email': f.email,
                    'phone': f.phone,
                    'gender': getattr(f, 'gender_key', None)
                })
            return JsonResponse(data, safe=False)
        except Exception as e:
            print(f"Error in api_faculty GET: {str(e)}")
            return JsonResponse({'error': str(e)}, status=500)
            
    elif request.method == 'POST':
        if not request.headers.get('X-CSRFToken'):
            return JsonResponse({'error': 'CSRF token missing'}, status=403)
        try:
            data = json.loads(request.body)
            errors = validate_faculty_data(data)
            if errors:
                return JsonResponse({'error': errors}, status=400)
            # Check if faculty with this Pers.No already exists
            faculty_t_no = data.get('faculty_t_no', '').strip()
            name = data.get('name', '').strip()
            faculty_dept = data.get('faculty_dept', '').strip()
            
            if not name or not faculty_dept:
                return JsonResponse({
                    'success': False,
                    'error': 'Name and Department are required fields'
                }, status=400)
            
            # Try to find existing faculty by T.No or name+dept combination
            existing_faculty = None
            if faculty_t_no:
                existing_faculty = Faculty.objects.filter(faculty_t_no=faculty_t_no).first()
            if not existing_faculty:
                existing_faculty = Faculty.objects.filter(
                    name=name,
                    faculty_dept=faculty_dept
                ).first()
            
            if existing_faculty:
                # Update existing faculty
                existing_faculty.name = name
                existing_faculty.faculty_dept = faculty_dept
                if faculty_t_no:
                    existing_faculty.faculty_t_no = faculty_t_no
                existing_faculty.email = data.get('email', existing_faculty.email)
                existing_faculty.phone = data.get('phone', existing_faculty.phone)
                existing_faculty.save()
                
                return JsonResponse({
                    'success': True, 
                    'faculty': {
                        'id': existing_faculty.id,
                        'name': existing_faculty.name,
                        'faculty_dept': existing_faculty.faculty_dept,
                        'faculty_t_no': existing_faculty.faculty_t_no,
                        'email': existing_faculty.email,
                        'phone': existing_faculty.phone
                    }
                })
            else:
                # Create new faculty
                faculty = Faculty.objects.create(
                    name=name,
                    faculty_dept=faculty_dept,
                    faculty_t_no=faculty_t_no,
                    email=data.get('email', ''),
                    phone=data.get('phone', '')
                )
                return JsonResponse({
                    'success': True, 
                    'faculty': {
                        'id': faculty.id,
                        'name': faculty.name,
                        'faculty_dept': faculty.faculty_dept,
                        'faculty_t_no': faculty.faculty_t_no,
                        'email': faculty.email,
                        'phone': faculty.phone
                    }
                })
        except Exception as e:
            print(f"Error in faculty creation/update: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)})
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)

def validate_faculty_data(data):
    errors = []
    if not data.get('name'):
        errors.append('Name is required')
    if not data.get('faculty_dept'):
        errors.append('Department is required')
    if data.get('email'):
        try:
            validate_email(data['email'])
        except ValidationError:
            errors.append('Invalid email format')
    if data.get('phone'):
        if not data['phone'].isdigit() or len(data['phone']) < 10:
            errors.append('Invalid phone number format')
    return errors

@staff_member_required
@login_required
def api_verify_sync(request):
    if request.method == 'POST':
        try:
            # Get all employees
            employees = Employee.objects.all()
            total_employees = employees.count()
            total_faculty = Faculty.objects.count()
            
            # Track changes
            created = 0
            updated = 0
            errors = []
            
            # For each employee, ensure there's an exact matching faculty record
            for employee in employees:
                try:
                    faculty, created_flag = Faculty.objects.update_or_create(
                        faculty_t_no=employee.pers_no,  # Use T.no as unique identifier
                        defaults={
                            'name': employee.name,
                            'faculty_dept': employee.personnel_subarea or 'Not Specified',
                            'email': '',  # Default empty email
                            'phone': '',  # Default empty phone
                            # Copy ALL fields from Employee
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
                    
                    if created_flag:
                        created += 1
                    else:
                        updated += 1
                        
                except Exception as e:
                    errors.append(f"Error processing {employee.name}: {str(e)}")
            
            # Remove any faculty records that don't have a corresponding employee
            orphaned_faculty = Faculty.objects.exclude(faculty_t_no__in=employees.values_list('pers_no', flat=True))
            deleted_count = orphaned_faculty.count()
            orphaned_faculty.delete()
            
            return JsonResponse({
                'success': True,
                'stats': {
                    'total_employees': total_employees,
                    'total_faculty': total_faculty,
                    'created': created,
                    'updated': updated,
                    'deleted': deleted_count,
                    'errors': errors
                }
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)

def rate_limit(key, limit=60, period=60):
    """
    Rate limiting decorator
    :param key: Cache key for rate limiting
    :param limit: Number of requests allowed in the period
    :param period: Time period in seconds
    """
    def decorator(view_func):
        def wrapped_view(request, *args, **kwargs):
            # Get client IP
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip = x_forwarded_for.split(',')[0]
            else:
                ip = request.META.get('REMOTE_ADDR')
            
            # Create cache key
            cache_key = f'rate_limit_{key}_{ip}'
            
            # Get current count
            count = cache.get(cache_key, 0)
            
            if count >= limit:
                return HttpResponse('Rate limit exceeded', status=429)
            
            # Increment count
            cache.set(cache_key, count + 1, period)
            
            return view_func(request, *args, **kwargs)
        return wrapped_view
    return decorator

@rate_limit('api_schedules', limit=120, period=60)  # Increased from 60 to 120 requests per minute
@login_required
def api_schedules(request):
    # Check if user is authenticated
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
        
    if request.method == 'GET':
        try:
            # Get filter parameters
            program_type = request.GET.get('program_type', 'all')
            program_id = request.GET.get('program_id')
            training_id = request.GET.get('training_id')
            date = request.GET.get('date')
            month = request.GET.get('month')  # New parameter for month filtering
            year = request.GET.get('year')    # New parameter for year filtering
            
            # Base queryset with select_related to optimize queries
            schedules = Schedule.objects.select_related(
                'program', 'faculty', 'alt_faculty', 'hall', 'training'  # Added alt_faculty to select_related
            ).prefetch_related('training__faculty').all()  # Added prefetch_related for training faculty
            
            # Apply filters
            if program_type != 'all':
                schedules = schedules.filter(training__program_type=program_type)  # Changed to use training's program_type
            if program_id:
                schedules = schedules.filter(program_id=program_id)
            if training_id:
                schedules = schedules.filter(training_id=training_id)
            if date:
                try:
                    date_obj = datetime.strptime(date, '%Y-%m-%d').date()
                    schedules = schedules.filter(date=date_obj)
                except ValueError:
                    return JsonResponse({'error': 'Invalid date format'}, status=400)
            
            # Apply month and year filtering for status counts
            status_schedules = schedules
            if month and year:
                try:
                    month_int = int(month)
                    year_int = int(year)
                    # Filter schedules for the specific month and year
                    status_schedules = schedules.filter(
                        date__year=year_int,
                        date__month=month_int
                    )
                except ValueError:
                    return JsonResponse({'error': 'Invalid month or year format'}, status=400)
            
            schedule_data = []
            status_counts = {'Planned': 0, 'Completed': 0, 'Cancelled': 0, 'Postponed': 0}
            
            # Count statuses for the filtered month
            for schedule in status_schedules:
                # Count statuses
                status = (schedule.status or '').capitalize()
                if status == 'Postpone':
                    status = 'Postponed'
                if status in status_counts:
                    status_counts[status] += 1
            
            # Process all schedules for the main data (not just month-filtered)
            for schedule in schedules:
                # Get faculty name and ID
                faculty_name = schedule.faculty.name if schedule.faculty else 'N/A'
                faculty_id = schedule.faculty.id if schedule.faculty else None
                
                # Get faculty P No.s
                faculty_pnos = []
                if schedule.training:
                    for faculty in schedule.training.faculty.all():
                        # First try to get P No. from Employee model
                        fac_tno = (faculty.faculty_t_no or '').strip().upper()
                        emp = Employee.objects.filter(pers_no__iexact=fac_tno).first() if fac_tno else None
                        
                        # Use Employee P No. if available, otherwise use faculty_t_no, or 'N/A'
                        p_no = emp.pers_no if emp and emp.pers_no else fac_tno if fac_tno else 'N/A'
                        if p_no != 'N/A':  # Only add non-N/A P No.s
                            faculty_pnos.append(p_no)
                
                # If no valid P No.s found, use 'N/A'
                if not faculty_pnos:
                    faculty_pnos = ['N/A']
                
                schedule_data.append({
                    'id': schedule.id,
                    'program': schedule.program.name if schedule.program else '',
                    'program_id': schedule.program.id if schedule.program else None,
                    'program_category': schedule.program.category if schedule.program else '',
                    'program_type': schedule.program_type if hasattr(schedule, 'program_type') and schedule.program_type else 'Calendar Program',
                    'training_id': schedule.training.id if schedule.training else None,
                    'training_name': schedule.training.training_name if schedule.training else '',
                    'faculty': faculty_name,  # Use schedule's faculty name
                    'faculty_id': faculty_id,  # Use schedule's faculty ID
                    'department': schedule.faculty.faculty_dept if schedule.faculty else 'N/A',
                    'faculty_gender': schedule.faculty.gender_key if schedule.faculty else 'N/A',
                    'hall': schedule.hall.name if schedule.hall else '',
                    'hall_id': schedule.hall.id if schedule.hall else None,
                    'hall_capacity': schedule.hall.capacity if schedule.hall and hasattr(schedule.hall, 'capacity') else 'N/A',
                    'date': schedule.date.strftime('%Y-%m-%d') if schedule.date else None,
                    'end_date': schedule.end_date.strftime('%Y-%m-%d') if hasattr(schedule, 'end_date') and schedule.end_date else '',
                    'start_time': schedule.start_time.strftime('%H:%M') if schedule.start_time else '',
                    'end_time': schedule.end_time.strftime('%H:%M') if hasattr(schedule, 'end_time') and schedule.end_time else '',
                    'duration': int(schedule.duration) if schedule.duration is not None else None,
                    'students': schedule.students,
                    'equipment': schedule.equipment,
                    'status': schedule.status,
                    'notified_status': schedule.notified_status,
                    'occupancy': f"{schedule.students}/{schedule.hall.capacity} ({int((schedule.students/schedule.hall.capacity)*100)}%)" if schedule.hall and schedule.hall.capacity and schedule.students else '',
                    'faculty_t_nos': faculty_pnos,  # Use the collected faculty P No.s
                    'faculty_alt': schedule.alt_faculty.name if schedule.alt_faculty else 'N/A',
                    'p_no_alt': schedule.alt_faculty.faculty_t_no if schedule.alt_faculty else 'N/A',
                    'alt_faculty_gender': schedule.alt_faculty.gender_key if schedule.alt_faculty else 'N/A',
                    'notified_unnotified': schedule.notified_status if schedule.notified_status else 'N/A'
                })
            
            # Always return a list, even if empty
            return JsonResponse({'schedules': schedule_data, 'status_counts': status_counts}, safe=False)
        except Exception as e:
            import traceback
            print(f"Error in api_schedules GET: {str(e)}")
            print(traceback.format_exc())
            # Always return a JSON object with error key on failure
            return JsonResponse({'error': str(e)}, status=500)
    
    elif request.method == 'POST':
        try:
            data = json.loads(request.body)
            errors = validate_schedule_data(data)
            if errors:
                return JsonResponse({'error': errors}, status=400)
            # Validate required fields
            if not data.get('date'):
                return JsonResponse({'error': 'Date is required.'}, status=400)
            
            # Convert date string to date object
            try:
                date_obj = datetime.strptime(data['date'], '%Y-%m-%d').date()
            except ValueError:
                return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD.'}, status=400)
            
            # Convert time string to time object if provided
            start_time = None
            if data.get('start_time'):
                try:
                    start_time = datetime.strptime(data['start_time'], '%H:%M').time()
                except ValueError:
                    return JsonResponse({'error': 'Invalid time format. Use HH:MM.'}, status=400)
            
            # Create schedule with validated data
            schedule = Schedule.objects.create(
                program_id=data.get('program_id'),
                training_id=data.get('training_id'),
                faculty_id=data.get('faculty_id'),
                hall_id=data.get('hall_id'),
                date=date_obj,
                end_date=date_obj,  # Set end_date equal to date by default
                start_time=start_time,
                duration=data.get('duration'),
                students=data.get('students'),
                equipment=data.get('equipment', ''),
                status=data.get('status', 'Planned')
            )
            
            return JsonResponse({
                'success': True,
                'schedule': {
                    'id': schedule.id,
                    'program': schedule.program.name if schedule.program else '',
                    'program_type': schedule.program.program_type if schedule.program else '',
                    'training_id': schedule.training.id if schedule.training else None,
                    'training_name': schedule.training.training_name if schedule.training else '',
                    'faculty': schedule.faculty.name if schedule.faculty else '',
                    'hall': schedule.hall.name if schedule.hall else '',
                    'date': schedule.date.strftime('%Y-%m-%d') if schedule.date else '',
                    'start_time': schedule.start_time.strftime('%H:%M') if schedule.start_time else '',
                    'duration': schedule.duration,
                    'students': schedule.students,
                    'equipment': schedule.equipment,
                    'status': schedule.status,
                    'notified_status': schedule.notified_status,
                    'occupancy': f"{schedule.students}/{schedule.hall.capacity} ({int((schedule.students/schedule.hall.capacity)*100)}%)" if schedule.hall and schedule.hall.capacity and schedule.students else ''
                }
            })
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON data'}, status=400)
        except Exception as e:
            print(f"Error in api_schedules POST: {str(e)}")
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

def validate_schedule_data(data):
    errors = []
    if not data.get('date'):
        errors.append('Date is required')
    if not data.get('start_time'):
        errors.append('Start time is required')
    if data.get('duration'):
        try:
            duration = int(data['duration'])
            if duration < 1 or duration > 8:
                errors.append('Duration must be between 1 and 8 hours')
        except ValueError:
            errors.append('Duration must be a valid number')
    if data.get('students'):
        try:
            students = int(data['students'])
            if students < 1:
                errors.append('Number of students must be positive')
        except ValueError:
            errors.append('Number of students must be a valid number')
    return errors

@rate_limit('api_trainings', limit=60, period=60)
@login_required
def api_trainings(request):
    program_id = request.GET.get('program_id')
    category = request.GET.get('category')
    try:
        trainings = Training.objects.all()
        
        if program_id:
            trainings = trainings.filter(program_id=program_id)
        
        if category:
            # Filter trainings based on category using the program_map
            program_map = {
                'CB': [
                    'Attendance Awareness',
                    'Culture Credo Workshop',
                    'Mission, Vision & Values',
                    'POSH',
                    'TCOC',
                ],
                'F&T': [
                    '5s',
                    'ADAS',
                    'Basic CNC Machining Workshops',
                    'COMMWIP',
                    'DATA Driven Problem Solving',
                    'Financial Management',
                    "FST Trainer's Workshop",
                    'Industry 4.0',
                    'Leadership Board Document',
                    'Mechatronic Module 1',
                    'Mechatronic Module 2',
                    'Mechatronic Module 3',
                    'MS-Excel Workshop',
                    'NOVA Punch EV Product Training',
                    'Orientation to Automobile Electrical & Electronics',
                    'Orientation to CESS',
                    'PLC & VFD Training',
                    'Self Directed Teams',
                    'Smart Engine Sensors & Acutuators',
                    'Understanding Modern Vehicle Features',
                    'Upskilling In Auto Electrical & Electronics Module1',
                    'Upskilling In Auto Electrical & Electronics Module 2',
                    'Upskilling in auto electrical & electronics Module 3',
                    'Upskilling In Auto Electrical & Electronics Module 4',
                    'Welding Technology',
                    'World Class Quality'
                ],
                'SHE': [
                    'Basic Environment Management',
                    'Behavior Based Safety (AECT)',
                    'Confined Space Entry',
                    'CPR & AED',
                    'Defensive Driving & Vehicle Traffic Safety',
                    'Electric Safety Management',
                    'Emergency Prependness Plan',
                    'Fire Safety Management System',
                    'First Aid Assistant Training',
                    'Hand & Cut Injury Prevention',
                    'Hazard identification and risk assessment',
                    'Hearing Conservation',
                    'Heat Stress',
                    'HIRA Refresher Training',
                    'Job Safety Analysis',
                    'Lifestyle Diseases',
                    'Lifting And support to load',
                    'Lock Out Tag Out',
                    'Machin Gaurding',
                    'Management of Change',
                    'Mansson Disease Prevention',
                    'Material Handaling',
                    'One To One Help, Masoon Dis',
                    'Overcoming Failures',
                    'Permit to Work',
                    'Personal Protective Equipments',
                    'preceution of heat stress disorder & importance of flu vaccinenation.',
                    'Prevention of Osteoporosis',
                    'Safe Driving & Vehicle Traffic Safety',
                    'Work At Height',
                ]
            }
            
            if category in program_map:
                trainings = trainings.filter(
                    training_name__in=program_map[category]
                )
        
        # Deduplicate by training_name in Python
        seen_names = set()
        data = []
        for training in trainings:
            if training.training_name not in seen_names:
                seen_names.add(training.training_name)
                data.append({
                    'id': training.id,
                    'training_name': training.training_name,
                    'program_id': training.program_id
                })
        
        return JsonResponse(data, safe=False)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@login_required
@csrf_exempt
def api_schedules_batch(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            program_id = data.get('program_id')
            schedules_data = data.get('schedules', [])
            
            if not program_id:
                return JsonResponse({'success': False, 'error': 'Program ID is required'}, status=400)
            
            try:
                program = Program.objects.get(id=program_id)
            except Program.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Program not found'}, status=404)
            
            saved_schedules = []
            
            for sched in schedules_data:
                try:
                    # Get training
                    training_id = sched.get('training_id')
                    if not training_id:
                        print('[DEBUG] Missing training_id in schedule:', sched)
                        continue
                    
                    try:
                        training = Training.objects.get(id=training_id)
                    except Training.DoesNotExist:
                        print('[DEBUG] Training not found:', training_id)
                        continue

                    # Parse dates
                    date = parse_date(sched.get('date'))
                    end_date = parse_date(sched.get('end_date')) if sched.get('end_date') else None
                    
                    if not date:
                        print('[DEBUG] Invalid date in schedule:', sched)
                        continue

                    # Parse times
                    st = parse_time(sched.get('start_time'))
                    et = parse_time(sched.get('end_time'))
                    print('[DEBUG] Parsed times:', {
                        'start_time': sched.get('start_time'),
                        'parsed_start': st,
                        'end_time': sched.get('end_time'),
                        'parsed_end': et
                    })

                    # Handle hall
                    hall = None
                    hall_id = sched.get('hall_id')
                    if hall_id:
                        try:
                            hall = Hall.objects.get(id=hall_id)
                            print('[DEBUG] Found hall:', hall.id, hall.name)
                        except Hall.DoesNotExist:
                            print('[DEBUG] Hall not found:', hall_id)
                            continue

                    # Handle faculty
                    faculty = None
                    faculty_ids = sched.get('faculty_ids', [])
                    if faculty_ids:
                        try:
                            faculty = Faculty.objects.get(id=faculty_ids[0])  # Get first faculty member
                            print('[DEBUG] Found faculty:', faculty.id, faculty.name)
                            
                            # Update both the schedule's faculty and the training's faculty
                            if schedule_id := sched.get('id'):
                                try:
                                    schedule = Schedule.objects.get(id=schedule_id)
                                    # Preserve the document field
                                    existing_document = schedule.document
                                    # Update all schedule fields except document
                                    schedule.program = program
                                    schedule.training = training
                                    schedule.faculty = faculty
                                    schedule.hall = hall
                                    schedule.date = date
                                    schedule.start_time = st
                                    schedule.end_time = et
                                    schedule.duration = int(sched.get('duration')) if sched.get('duration') else None
                                    schedule.students = int(sched.get('students')) if sched.get('students') else None
                                    schedule.equipment = sched.get('equipment', '')
                                    schedule.status = sched.get('status', 'Planned')
                                    schedule.end_date = end_date or date  # Use provided end_date or fallback to date
                                    # Only update document if a new file is provided (not in batch form)
                                    schedule.document = existing_document
                                    schedule.save()
                                    
                                    # Also update training's faculty
                                    training.faculty.clear()
                                    for faculty_id in faculty_ids:
                                        try:
                                            faculty_member = Faculty.objects.get(id=faculty_id)
                                            training.faculty.add(faculty_member)
                                        except Faculty.DoesNotExist:
                                            print('[DEBUG] Faculty not found:', faculty_id)
                                            continue
                                    
                                    print('[DEBUG] Updated existing schedule:', {
                                        'id': schedule.id,
                                        'date': schedule.date,
                                        'start_time': schedule.start_time,
                                        'end_time': schedule.end_time,
                                        'faculty': schedule.faculty.id if schedule.faculty else None,
                                        'hall': schedule.hall.id if schedule.hall else None,
                                        'students': schedule.students
                                    })
                                except Schedule.DoesNotExist:
                                    print('[DEBUG] Schedule not found for update:', schedule_id)
                                    continue
                            else:
                                # This is a new schedule
                                # Check if a schedule already exists for this training and date
                                existing_schedule = Schedule.objects.filter(
                                    program=program,
                                    training=training,
                                    date=date
                                ).first()
                                
                                if existing_schedule:
                                    # Update the existing schedule (preserve document)
                                    existing_document = existing_schedule.document
                                    existing_schedule.program = program
                                    existing_schedule.training = training
                                    existing_schedule.faculty = faculty
                                    existing_schedule.hall = hall
                                    existing_schedule.date = date
                                    existing_schedule.start_time = st
                                    existing_schedule.end_time = et
                                    existing_schedule.duration = int(sched.get('duration')) if sched.get('duration') else None
                                    existing_schedule.students = int(sched.get('students')) if sched.get('students') else None
                                    existing_schedule.equipment = sched.get('equipment', '')
                                    existing_schedule.status = sched.get('status', 'Planned')
                                    existing_schedule.end_date = end_date or date  # Use provided end_date or fallback to date
                                    # Never overwrite document in batch save
                                    existing_schedule.document = existing_document
                                    existing_schedule.save()
                                    schedule = existing_schedule
                                    
                                    # Also update training's faculty
                                    training.faculty.clear()
                                    for faculty_id in faculty_ids:
                                        try:
                                            faculty_member = Faculty.objects.get(id=faculty_id)
                                            training.faculty.add(faculty_member)
                                        except Faculty.DoesNotExist:
                                            print('[DEBUG] Faculty not found:', faculty_id)
                                            continue
                                    
                                    print('[DEBUG] Updated existing schedule:', {
                                        'id': schedule.id,
                                        'date': schedule.date,
                                        'start_time': schedule.start_time,
                                        'end_time': schedule.end_time,
                                        'faculty': schedule.faculty.id if schedule.faculty else None,
                                        'hall': schedule.hall.id if schedule.hall else None,
                                        'students': schedule.students
                                    })
                                else:
                                    # Create a new schedule (do not set document)
                                    schedule = Schedule.objects.create(
                                        program=program,
                                        training=training,
                                        faculty=faculty,  # Set schedule's faculty
                                        hall=hall,
                                        date=date,
                                        start_time=st,
                                        end_time=et,
                                        duration=int(sched.get('duration')) if sched.get('duration') else None,
                                        students=int(sched.get('students')) if sched.get('students') else None,
                                        equipment=sched.get('equipment', ''),
                                        status=sched.get('status', 'Planned'),
                                        end_date=end_date or date  # Use provided end_date or fallback to date
                                        # document is not set here
                                    )
                                    
                                    # Also update training's faculty
                                    training.faculty.clear()
                                    for faculty_id in faculty_ids:
                                        try:
                                            faculty_member = Faculty.objects.get(id=faculty_id)
                                            training.faculty.add(faculty_member)
                                        except Faculty.DoesNotExist:
                                            print('[DEBUG] Faculty not found:', faculty_id)
                                            continue
                                    
                                    print('[DEBUG] Created new schedule:', {
                                        'id': schedule.id,
                                        'date': schedule.date,
                                        'start_time': schedule.start_time,
                                        'end_time': schedule.end_time,
                                        'faculty': schedule.faculty.id if schedule.faculty else None,
                                        'hall': schedule.hall.id if schedule.hall else None,
                                        'students': schedule.students
                                    })
                            
                            print('[DEBUG] Updated faculty for schedule:', {
                                'schedule_id': schedule.id,
                                'faculty_id': faculty.id,
                                'faculty_name': faculty.name,
                                'training_faculty': list(training.faculty.values_list('id', flat=True))
                            })
                            
                        except Faculty.DoesNotExist:
                            print('[DEBUG] Primary faculty not found:', faculty_ids[0])
                            continue

                    saved_schedules.append(schedule)

                except Exception as e:
                    print('[DEBUG] Error saving schedule:', str(e))
                    continue

            if not saved_schedules:
                return JsonResponse({
                    'success': False,
                    'error': 'No schedules were saved. Please check the data and try again.'
                }, status=400)

            return JsonResponse({
                'success': True,
                'message': f'Successfully saved {len(saved_schedules)} schedules',
                'schedules': [{
                    'id': s.id,
                    'training_id': s.training.id if s.training else None,
                    'faculty_ids': list(s.training.faculty.values_list('id', flat=True)) if s.training else [],
                    'hall_id': s.hall.id if s.hall else None,
                    'date': s.date.isoformat() if s.date else None,
                    'start_time': s.start_time.strftime('%H:%M') if s.start_time else None,
                    'end_time': s.end_time.strftime('%H:%M') if s.end_time else None,
                    'students': s.students,
                    'status': s.status
                } for s in saved_schedules]
            })

        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
        except Exception as e:
            print('[DEBUG] Unexpected error in api_schedules_batch:', str(e))
            return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
def schedule_program_view(request, program_id):
    try:
        program = Program.objects.get(id=program_id)
        print(f"Debug - Program: {program.name}, Type: {program.program_type}, Category: {program.category}")
        
        # Get all trainings for this program
        trainings = Training.objects.filter(
            program=program,
            program_type=program.program_type  # Ensure we get trainings with matching program type
        )
        print(f"Debug - Found {trainings.count()} trainings for program {program.name}")
        
        # Get all faculty and halls
        faculty = Faculty.objects.all()
        halls = Hall.objects.all()
        
        context = {
            'program': program,
            'trainings': trainings,
            'faculty': faculty,
            'halls': halls,
        }
        
        return render(request, 'dashboard/schedule_trainings.html', context)
        
    except Program.DoesNotExist:
        messages.error(request, 'Program not found')
        return redirect('dashboard:dashboard-home')
    except Exception as e:
        print(f"Error in schedule_program_view: {str(e)}")
        messages.error(request, f'Error loading program: {str(e)}')
        return redirect('dashboard:dashboard-home')

@login_required
@csrf_exempt
@require_http_methods(["POST"])
def api_program_dates_create(request):
    try:
        data = json.loads(request.body)
        program_id = data.get('program_id')
        date = data.get('date')
        start_time = data.get('start_time')
        end_time = data.get('end_time')
        if not program_id:
            return JsonResponse({'success': False, 'error': 'Program ID is required.'}, status=400)
        program = Program.objects.get(id=program_id)
        sched = ProgramScheduleDate.objects.create(
            program=program,
            date=date or None,
            start_time=start_time or None,
            end_time=end_time or None
        )
        return JsonResponse({'success': True, 'id': sched.id})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
@csrf_exempt
@require_http_methods(["PUT"])
def api_program_dates_update(request, sched_id):
    try:
        data = json.loads(request.body)
        sched = ProgramScheduleDate.objects.get(id=sched_id)
        sched.date = data.get('date') or None
        sched.start_time = data.get('start_time') or None
        sched.end_time = data.get('end_time') or None
        sched.save()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
@csrf_exempt
@require_http_methods(["DELETE"])
def api_program_dates_delete(request, sched_id):
    try:
        sched = ProgramScheduleDate.objects.get(id=sched_id)
        sched.delete()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@login_required
def api_schedule_detail(request, schedule_id):
    try:
        schedule = Schedule.objects.select_related('program', 'faculty', 'hall', 'training').get(id=schedule_id)
    except Schedule.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Schedule not found'}, status=404)

    if request.method == 'GET':
        # Get faculty details for response
        faculty_data = []
        if schedule.training:
            for faculty_member in schedule.training.faculty.all():
                faculty_data.append({
                    'id': faculty_member.id,
                    'name': faculty_member.name,
                    'department': faculty_member.faculty_dept,
                    't_no': faculty_member.faculty_t_no
                })

        return JsonResponse({
            'success': True,
            'schedule': {
                'id': schedule.id,
                'program': schedule.program.name if schedule.program else '',
                'program_id': schedule.program.id if schedule.program else None,
                'program_type': schedule.program.program_type if schedule.program else 'Calendar Program',
                'training_id': schedule.training.id if schedule.training else None,
                'training_name': schedule.training.training_name if schedule.training else '',
                'faculty': schedule.faculty.name if schedule.faculty else '',
                'faculty_id': schedule.faculty.id if schedule.faculty else None,
                'alt_faculty': schedule.alt_faculty.name if schedule.alt_faculty else '',
                'alt_faculty_id': schedule.alt_faculty.id if schedule.alt_faculty else None,
                'hall': schedule.hall.name if schedule.hall else '',
                'hall_id': schedule.hall.id if schedule.hall else None,
                'date': schedule.date.strftime('%Y-%m-%d') if schedule.date else None,
                'end_date': schedule.end_date.strftime('%Y-%m-%d') if schedule.end_date else None,
                'start_time': schedule.start_time.strftime('%H:%M') if schedule.start_time else None,
                'end_time': schedule.end_time.strftime('%H:%M') if schedule.end_time else None,
                'duration': schedule.duration,
                'students': schedule.students,
                'equipment': schedule.equipment,
                'status': schedule.status,
                'notified_status': schedule.notified_status,
                'occupancy': f"{schedule.students}/{schedule.hall.capacity} ({int((schedule.students/schedule.hall.capacity)*100)}%)" if schedule.hall and schedule.hall.capacity and schedule.students else ''
            }
        })

    elif request.method == 'PUT':
        try:
            data = json.loads(request.body)
            
            # Handle date fields with proper validation
            if 'date' in data:
                try:
                    date_str = data['date']
                    if date_str:
                        schedule.date = datetime.strptime(date_str, '%Y-%m-%d').date()
                    else:
                        schedule.date = None
                except ValueError:
                    return JsonResponse({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD.'}, status=400)
            
            if 'end_date' in data:
                try:
                    end_date_str = data['end_date']
                    if end_date_str:
                        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
                        if schedule.date and end_date < schedule.date:
                            return JsonResponse({'success': False, 'error': 'End date cannot be before start date'}, status=400)
                        schedule.end_date = end_date
                    else:
                        schedule.end_date = None
                except ValueError:
                    return JsonResponse({'success': False, 'error': 'Invalid end date format. Use YYYY-MM-DD.'}, status=400)

            # Handle time fields with proper validation
            if 'start_time' in data:
                try:
                    start_time_str = data['start_time']
                    if start_time_str:
                        schedule.start_time = datetime.strptime(start_time_str, '%H:%M').time()
                    else:
                        schedule.start_time = None
                except ValueError:
                    return JsonResponse({'success': False, 'error': 'Invalid start time format. Use HH:MM.'}, status=400)

            if 'end_time' in data:
                try:
                    end_time_str = data['end_time']
                    if end_time_str:
                        schedule.end_time = datetime.strptime(end_time_str, '%H:%M').time()
                    else:
                        schedule.end_time = None
                except ValueError:
                    return JsonResponse({'success': False, 'error': 'Invalid end time format. Use HH:MM.'}, status=400)

            # Add faculty_ids support with proper faculty assignment
            if 'faculty_ids' in data:
                faculty_ids = data.get('faculty_ids', [])
                if faculty_ids:
                    try:
                        # Get the first faculty member for the schedule
                        faculty = Faculty.objects.get(id=faculty_ids[0])
                        schedule.faculty = faculty
                        # Update the training's faculty with all selected faculty members
                        if schedule.training:
                            schedule.training.faculty.clear()  # Clear existing faculty assignments
                            for faculty_id in faculty_ids:
                                try:
                                    faculty_member = Faculty.objects.get(id=faculty_id)
                                    schedule.training.faculty.add(faculty_member)
                                except Faculty.DoesNotExist:
                                    continue
                    except Faculty.DoesNotExist:
                        schedule.faculty = None
                else:
                    schedule.faculty = None
                    if schedule.training:
                        schedule.training.faculty.clear()

            # Add hall_id support
            if 'hall_id' in data:
                hall_id = data.get('hall_id')
                if hall_id:
                    try:
                        schedule.hall = Hall.objects.get(id=hall_id)
                    except Hall.DoesNotExist:
                        return JsonResponse({'success': False, 'error': 'Invalid hall ID'}, status=400)
                else:
                    schedule.hall = None

            # Add alt_faculty_id support
            if 'alt_faculty_id' in data:
                alt_faculty_id = data.get('alt_faculty_id')
                if alt_faculty_id:
                    try:
                        schedule.alt_faculty = Faculty.objects.get(id=alt_faculty_id)
                    except Faculty.DoesNotExist:
                        return JsonResponse({'success': False, 'error': 'Invalid alt faculty ID'}, status=400)
                else:
                    schedule.alt_faculty = None

            # Safely handle numeric fields
            if 'duration' in data:
                duration_val = data['duration']
                if duration_val is not None and str(duration_val).strip() != '':
                    try:
                        duration = int(duration_val)
                        if duration < 1 or duration > 8:
                            return JsonResponse({'success': False, 'error': 'Duration must be between 1 and 8 hours'}, status=400)
                        schedule.duration = duration
                    except ValueError:
                        return JsonResponse({'success': False, 'error': 'Duration must be a valid number'}, status=400)
                else:
                    schedule.duration = None

            if 'students' in data:
                students_val = data['students']
                if students_val is not None and str(students_val).strip() != '':
                    try:
                        students = int(students_val)
                        if students < 1:
                            return JsonResponse({'success': False, 'error': 'Number of students must be positive'}, status=400)
                        schedule.students = students
                    except ValueError:
                        return JsonResponse({'success': False, 'error': 'Number of students must be a valid number'}, status=400)
                else:
                    schedule.students = None

            # Handle other fields
            if 'equipment' in data:
                schedule.equipment = data['equipment']
            if 'status' in data:
                schedule.status = data['status']
            # In the api_schedule_detail view, add this to the PUT method
            if 'notified_status' in data:
                print(f"[DEBUG] Received notified_status: {data['notified_status']}")
                schedule.notified_status = data['notified_status']
                print(f"[DEBUG] Saved notified_status: {schedule.notified_status}")

            # Save the schedule
            schedule.save()
            print(f"[DEBUG] After save, notified_status: {schedule.notified_status}")

            # Get faculty details for response
            faculty_data = []
            if schedule.training:
                for faculty_member in schedule.training.faculty.all():
                    faculty_data.append({
                        'id': faculty_member.id,
                        'name': faculty_member.name,
                        'department': faculty_member.faculty_dept,
                        't_no': faculty_member.faculty_t_no
                    })

            # Return the updated schedule data
            response_data = {
                'success': True,
                'schedule': {
                    'id': schedule.id,
                    'program': schedule.program.name if schedule.program else '',
                    'program_id': schedule.program.id if schedule.program else None,
                    'program_type': schedule.program.program_type if schedule.program else 'Calendar Program',
                    'training_id': schedule.training.id if schedule.training else None,
                    'training_name': schedule.training.training_name if schedule.training else '',
                    'faculty': schedule.faculty.name if schedule.faculty else '',
                    'faculty_id': schedule.faculty.id if schedule.faculty else None,
                    'alt_faculty': schedule.alt_faculty.name if schedule.alt_faculty else '',
                    'alt_faculty_id': schedule.alt_faculty.id if schedule.alt_faculty else None,
                    'hall': schedule.hall.name if schedule.hall else '',
                    'hall_id': schedule.hall.id if schedule.hall else None,
                    'date': schedule.date.strftime('%Y-%m-%d') if schedule.date else None,
                    'end_date': schedule.end_date.strftime('%Y-%m-%d') if schedule.end_date else None,
                    'start_time': schedule.start_time.strftime('%H:%M') if schedule.start_time else None,
                    'end_time': schedule.end_time.strftime('%H:%M') if schedule.end_time else None,
                    'duration': schedule.duration,
                    'students': schedule.students,
                    'equipment': schedule.equipment,
                    'status': schedule.status,
                    'notified_status': schedule.notified_status,
                    'occupancy': f"{schedule.students}/{schedule.hall.capacity} ({int((schedule.students/schedule.hall.capacity)*100)}%)" if schedule.hall and schedule.hall.capacity and schedule.students else ''
                }
            }
            print(f"[DEBUG] Sending response: {response_data}")
            return JsonResponse(response_data)

        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
        except Exception as e:
            import traceback
            print(f"Error updating schedule: {str(e)}")
            print(traceback.format_exc())
            return JsonResponse({'success': False, 'error': str(e)}, status=500)

    elif request.method == 'DELETE':
        schedule.delete()
        return JsonResponse({'success': True})
    else:
        return JsonResponse({'error': 'Invalid method'}, status=405)

@staff_member_required
def backup_restore_view(request):
    """View for the backup and restore page"""
    # Get list of backups
    backup_dir = Path(settings.BASE_DIR) / 'backups'
    backups = []
    
    if backup_dir.exists():
        for item in backup_dir.iterdir():
            if item.is_dir() and item.name.startswith('backup_'):
                backup_id = item.name.replace('backup_', '')
                created_at = datetime.strptime(backup_id, '%Y%m%d_%H%M%S')
                size = sum(f.stat().st_size for f in item.rglob('*') if f.is_file())
                
                backups.append({
                    'id': backup_id,
                    'created_at': created_at,
                    'size': size
                })
    
    # Sort backups by creation date (newest first)
    backups.sort(key=lambda x: x['created_at'], reverse=True)
    
    return render(request, 'dashboard/backup_restore.html', {
        'backups': backups
    })

@staff_member_required
def create_backup(request):
    """Create a new backup"""
    if request.method == 'POST':
        try:
            call_command('backup_restore', action='backup')
            messages.success(request, 'Backup created successfully')
        except Exception as e:
            messages.error(request, f'Error creating backup: {str(e)}')
    
    return redirect('backup_restore')

@staff_member_required
def restore_backup(request):
    """Restore from a backup"""
    if request.method == 'POST':
        backup_id = request.POST.get('backup_id')
        if backup_id:
            try:
                call_command('backup_restore', action='restore', backup_id=backup_id)
                messages.success(request, 'Backup restored successfully')
            except Exception as e:
                messages.error(request, f'Error restoring backup: {str(e)}')
        else:
            messages.error(request, 'No backup ID provided')
    
    return redirect('backup_restore')

@staff_member_required
def delete_backup(request):
    """Delete a backup"""
    if request.method == 'POST':
        backup_id = request.POST.get('backup_id')
        if backup_id:
            backup_path = Path(settings.BASE_DIR) / 'backups' / f'backup_{backup_id}'
            try:
                if backup_path.exists():
                    shutil.rmtree(backup_path)
                    messages.success(request, 'Backup deleted successfully')
                else:
                    messages.error(request, 'Backup not found')
            except Exception as e:
                messages.error(request, f'Error deleting backup: {str(e)}')
        else:
            messages.error(request, 'No backup ID provided')
    
    return redirect('backup_restore')

@ensure_csrf_cookie
def get_csrf_token(request):
    return JsonResponse({'csrfToken': get_token(request)})

@login_required
def mor_upload(request):
    if request.method == 'POST':
        form = MORUploadForm(request.POST, request.FILES)
        if form.is_valid():
            mor_file = request.FILES['mor_file']
            month = form.cleaned_data['month']
            
            # Create new MOR upload record
            mor_upload = MORUpload(
                file_name=mor_file.name,
                month=month,
                uploaded_by=request.user,
                is_current=True  # Set as current MOR
            )
            mor_upload.save()
            
            messages.success(request, 'MOR file uploaded successfully.')
            return redirect('dashboard:mor_list')
    else:
        form = MORUploadForm()
    
    return render(request, 'dashboard/mor_upload.html', {'form': form})

@login_required
def mor_list(request):
    mor_uploads = MORUpload.objects.all()
    current_mor = MORUpload.objects.filter(is_current=True).first()
    
    return render(request, 'dashboard/mor_list.html', {
        'mor_uploads': mor_uploads,
        'current_mor': current_mor
    })

@require_http_methods(["POST"])
@login_required
def update_program_type(request, program_id):
    try:
        data = json.loads(request.body)
        program_type = data.get('program_type')
        training_ids = data.get('training_ids', [])
        if program_type not in ['Calendar Program', 'Non Calendar Program']:
            return JsonResponse({'success': False, 'error': 'Invalid program type'}, status=400)
        if not isinstance(training_ids, list) or not all(isinstance(tid, int) for tid in training_ids):
            return JsonResponse({'success': False, 'error': 'Invalid training_ids'}, status=400)
        # Only update the specified trainings (do NOT update the program's program_type)
        updated = Training.objects.filter(id__in=training_ids, program_id=program_id).update(program_type=program_type)
        return JsonResponse({'success': True, 'updated_count': updated})
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@login_required
@require_http_methods(["POST"])
def api_program_upload_document(request, program_id):
    from .models import ProgramDocument
    try:
        program = Program.objects.get(id=program_id)
        files = request.FILES.getlist('document')
        if not files:
            # Fallback to single file for backward compatibility
            file = request.FILES.get('document')
            if not file:
                return JsonResponse({'success': False, 'error': 'No file provided.'}, status=400)
            files = [file]
        uploaded_docs = []
        for file in files:
            if file.content_type != 'application/pdf':
                return JsonResponse({'success': False, 'error': 'Please upload a valid PDF file.'}, status=400)
            doc = ProgramDocument.objects.create(program=program, document=file)
            uploaded_docs.append({'id': doc.id, 'url': doc.document.url, 'name': doc.document.name})
        return JsonResponse({'success': True, 'documents': uploaded_docs})
    except Program.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Program not found.'}, status=404)
    except Exception as e:
        import traceback
        print("Error uploading document:", repr(e))
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred while uploading the document.'}, status=500)

@require_POST
@login_required
def api_program_delete_document(request, program_id):
    try:
        program = Program.objects.get(id=program_id)
        if program.document:
            program.document.delete(save=False)
            program.document = None
            program.save()
        return JsonResponse({'success': True})
    except Program.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Program not found.'}, status=404)
    except Exception as e:
        import traceback
        print("Error deleting document:", repr(e))
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred while deleting the document.'}, status=500)

@require_GET
@login_required
def api_program_list_documents(request, program_id):
    try:
        from .models import ProgramDocument
        program = Program.objects.get(id=program_id)
        docs = program.documents.all()
        doc_list = [{'id': d.id, 'url': d.document.url, 'name': d.document.name} for d in docs]
        return JsonResponse({'success': True, 'documents': doc_list})
    except Program.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Program not found.'}, status=404)
    except Exception as e:
        import traceback
        print("Error listing documents:", repr(e))
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred while listing documents.'}, status=500)

@csrf_exempt
@require_POST
@login_required
def api_program_delete_document(request, program_id):
    from .models import ProgramDocument
    import json
    try:
        program = Program.objects.get(id=program_id)
        data = {}
        if request.body:
            try:
                data = json.loads(request.body)
            except Exception:
                data = {}
        doc_id = data.get('doc_id')
        if doc_id:
            # Delete a specific document
            doc = ProgramDocument.objects.filter(id=doc_id, program=program).first()
            if doc:
                doc.document.delete(save=False)
                doc.delete()
                return JsonResponse({'success': True})
            else:
                return JsonResponse({'success': False, 'error': 'Document not found.'}, status=404)
        # Fallback: delete all documents (legacy, not recommended)
        for doc in program.documents.all():
            doc.document.delete(save=False)
            doc.delete()
        return JsonResponse({'success': True})
    except Program.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Program not found.'}, status=404)
    except Exception as e:
        import traceback
        print("Error deleting document:", repr(e))
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred while deleting the document.'}, status=500)

def import_programs(request):
    if request.method == 'POST' and request.FILES.get('file'):
        file = request.FILES['file']
        if not file.name.endswith('.xlsx'):
            messages.error(request, 'Please upload an Excel file (.xlsx)')
            return redirect('programs')

        try:
            df = pd.read_excel(file)
            required_columns = ['name', 'category', 'description', 'program type', 'status']
            missing_columns = [col for col in required_columns if col.lower() not in [c.lower() for c in df.columns]]
            
            if missing_columns:
                messages.error(request, f'Missing required columns: {", ".join(missing_columns)}')
                return redirect('programs')

            # Get column indices
            idx_name = get_col_idx('name')
            idx_category = get_col_idx('category')
            idx_description = get_col_idx('description')
            idx_program_type = get_col_idx('program type')
            idx_status = get_col_idx('status')

            success_count = 0
            error_count = 0
            error_messages = []

            for index, row in df.iterrows():
                try:
                    # Validate required fields
                    if pd.isna(row[idx_name]) or pd.isna(row[idx_category]) or pd.isna(row[idx_description]):
                        error_messages.append(f"Row {index + 2}: Missing required fields")
                        error_count += 1
                        continue

                    # Create program
                    program = Program.objects.create(
                        name=row[idx_name],
                        category=row[idx_category],
                        description=row[idx_description],
                        program_type=row[idx_program_type] if idx_program_type is not None else 'Calendar Program',
                        status=row[idx_status] if idx_status is not None else 'upcoming'
                    )
                    success_count += 1

                except Exception as e:
                    error_messages.append(f"Row {index + 2}: {str(e)}")
                    error_count += 1

            if success_count > 0:
                messages.success(request, f'Successfully imported {success_count} programs')
            if error_count > 0:
                messages.error(request, f'Failed to import {error_count} programs. See details below.')
                for msg in error_messages:
                    messages.error(request, msg)

        except Exception as e:
            messages.error(request, f'Error processing file: {str(e)}')
            return redirect('programs')

    return redirect('programs')

def schedule_program(request):
    if request.method == 'POST':
        program_id = request.POST.get('program')
        program = get_object_or_404(Program, id=program_id)
        
        # Create schedule
        schedule = Schedule.objects.create(
            program=program,
            start_date=request.POST.get('start_date'),
            end_date=request.POST.get('end_date'),
            location=request.POST.get('location'),
            faculty_name=request.POST.get('faculty_name'),
            faculty_dept=request.POST.get('faculty_dept')
        )
        
        messages.success(request, 'Program scheduled successfully!')
        return redirect('program_details', program_id=program_id)
    
    programs = Program.objects.all()
    context = {
        'programs': programs,
    }
    return render(request, 'dashboard/schedule_program.html', context)

@require_POST
def upload_program_document(request, program_id):
    from .models import Program
    program = get_object_or_404(Program, id=program_id)
    file = request.FILES.get('program_document')
    if not file or file.content_type != 'application/pdf':
        messages.error(request, 'Please upload a valid PDF file.')
        return redirect(request.META.get('HTTP_REFERER', '/'))
    # Remove old file if exists
    if program.document:
        program.document.delete(save=False)
    program.document = file
    program.save()
    messages.success(request, 'Document uploaded successfully.')
    return redirect(request.META.get('HTTP_REFERER', '/'))

@login_required
@require_http_methods(["POST"])
def analyze_attendance(request, training_ids):
    try:
        # Split the training_ids string and get the first training
        # Remove any potential URL encoding
        training_id = training_ids.split(',')[0].strip()
        try:
            training_id = int(training_id)
        except ValueError:
            return JsonResponse({'success': False, 'error': 'Invalid training ID format'})
            
        training = get_object_or_404(Training, id=training_id)
        file = request.FILES.get('file')
        
        if not file:
            return JsonResponse({'success': False, 'error': 'No file uploaded'})
            
        if not file.name.endswith(('.xlsx', '.xls')):
            return JsonResponse({'success': False, 'error': 'Please upload an Excel file'})
            
        # Read the Excel file
        df = pd.read_excel(file)
        
        # Normalize column names (remove extra spaces, convert to lowercase)
        df.columns = [str(col).strip().lower() for col in df.columns]
        
        # Define expected columns with their possible variations
        column_mappings = {
            'sr no': ['sr no', 'srno', 'sr. no', 'sr. no.'],
            'p no.': ['p no.', 'pno', 'p no', 'pers no', 'persno'],
            'name': ['name', 'employee name', 'emp name'],
            'grade': ['grade', 'emp grade'],
            'department': ['department', 'dept', 'department name'],
            'company/contractor': ['company/contractor', 'company /contractor', 'company/ contractor', 'company / contractor', 'company', 'contractor'],
            'mobile no': ['mobile no', 'mobile no.', 'mobile', 'phone', 'contact no']
        }
        
        # Check for required columns using flexible matching
        missing_columns = []
        found_columns = {}
        
        for expected_col, variations in column_mappings.items():
            found = False
            for col in df.columns:
                if any(var in col for var in variations):
                    found_columns[expected_col] = col
                    found = True
                    break
            if not found:
                missing_columns.append(expected_col)
        
        if missing_columns:
            return JsonResponse({
                'success': False, 
                'error': f'Could not find columns: {", ".join(missing_columns)}. Available columns are: {", ".join(df.columns)}'
            })
        
        # Use the found column name for P No.
        p_no_col = found_columns['p no.']
        
        # Count rows with and without P No.
        p_no_count = int(df[p_no_col].notna().sum())
        without_p_no_count = int(df[p_no_col].isna().sum())
        total_count = int(len(df))
        
        # Update the most recent schedule's students count
        schedule = Schedule.objects.filter(training=training).order_by('-date', '-created_at').first()
        if schedule:
            schedule.students = p_no_count
            schedule.save()
        
        # Return only serializable data
        return JsonResponse({
            'success': True,
            'p_no_count': p_no_count,
            'without_p_no_count': without_p_no_count,
            'total_count': total_count,
            'message': f'Found {p_no_count} entries with P No. and {without_p_no_count} entries without P No.',
            'columns_found': found_columns  # Include this for debugging
        })
        
    except Exception as e:
        import traceback
        print(f"Error in analyze_attendance: {str(e)}")
        print(traceback.format_exc())
        return JsonResponse({'success': False, 'error': str(e)})

@csrf_exempt
@login_required
def api_training_upload_attendance(request, training_ids):
    if request.method == 'POST':
        try:
            # Get the first training ID from the comma-separated list
            training_id = training_ids.split(',')[0].strip()
            try:
                training_id = int(training_id)
            except ValueError:
                return JsonResponse({'success': False, 'error': 'Invalid training ID format'})
                
            training = get_object_or_404(Training, id=training_id)
            file = request.FILES.get('file') or request.FILES.get('attendance_file')
            date_str = request.POST.get('date') or request.GET.get('date')
            from datetime import datetime
            if not date_str:
                return JsonResponse({'success': False, 'error': 'Date is required for attendance upload'})
            try:
                date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except Exception:
                return JsonResponse({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD.'})
            if not file:
                return JsonResponse({'success': False, 'error': 'No file uploaded'})
            if not file.name.endswith(('.xlsx', '.xls')):
                return JsonResponse({'success': False, 'error': 'Invalid file format. Please upload an Excel file.'})
            # Delete any existing attendance files for this training and date
            existing_files = TrainingAttendanceFile.objects.filter(training=training, date=date)
            for existing_file in existing_files:
                if existing_file.file:
                    existing_file.file.delete(save=False)
                existing_file.delete()
            # Create new attendance file
            att_file = TrainingAttendanceFile.objects.create(training=training, file=file, date=date)
            return JsonResponse({
                'success': True,
                'file_id': att_file.id,
                'file_url': att_file.file.url,
                'file_name': att_file.file.name,
                'uploaded_at': att_file.uploaded_at.isoformat()
            })
        except Exception as e:
            print(f"Error in api_training_upload_attendance: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'error': 'Invalid method'}, status=405)

@login_required
def api_training_view_attendance(request, training_id):
    """View the attendance file in a new tab"""
    training = get_object_or_404(Training, id=training_id)
    att_file = training.attendance_files.order_by('-uploaded_at').first()
    if not att_file or not att_file.file:
        return JsonResponse({'success': False, 'error': 'No attendance file found'}, status=404)
    
    # Open file in browser without forcing download
    response = FileResponse(att_file.file.open('rb'), as_attachment=False)
    
    # Set headers to ensure Excel opens in browser
    filename = att_file.file.name.split('/')[-1]
    response['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response['Content-Disposition'] = f'inline; filename="{filename}"'
    response['X-Content-Type-Options'] = 'nosniff'
    
    return response

@login_required
def api_training_download_attendance(request, training_ids):
    """Download the attendance file"""
    # Get the first training ID from the comma-separated list
    training_id = training_ids.split(',')[0].strip()
    try:
        training_id = int(training_id)
    except ValueError:
        return JsonResponse({'success': False, 'error': 'Invalid training ID format'})
        
    training = get_object_or_404(Training, id=training_id)
    date_str = request.GET.get('date')
    from datetime import datetime
    att_file = None
    if date_str:
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
            att_file = training.attendance_files.filter(date=date).order_by('-uploaded_at').first()
        except Exception:
            att_file = training.attendance_files.order_by('-uploaded_at').first()
    else:
        att_file = training.attendance_files.order_by('-uploaded_at').first()
    if not att_file or not att_file.file:
        return JsonResponse({'success': False, 'error': 'No attendance file found'}, status=404)
    
    # Build a user-friendly filename: ProgramName_TrainingName_YYYY-MM-DD.xlsx
    program_name = training.program.name.replace(' ', '_') if training.program else ''
    training_name = training.training_name.replace(' ', '_')
    date_part = att_file.date.strftime('%Y-%m-%d') if att_file.date else ''
    ext = att_file.file.name.split('.')[-1]
    
    # Construct filename with program name if available
    if program_name:
        download_name = f"{program_name}_{training_name}_{date_part}.{ext}" if date_part else f"{program_name}_{training_name}.{ext}"
    else:
        download_name = f"{training_name}_{date_part}.{ext}" if date_part else f"{training_name}.{ext}"
    
    # Force download of the file
    response = FileResponse(att_file.file.open('rb'), as_attachment=True, filename=download_name)
    return response

@csrf_exempt
@login_required
def api_training_delete_attendance(request, training_ids):
    if request.method == 'POST':
        # Get the first training ID from the comma-separated list
        training_id = training_ids.split(',')[0].strip()
        try:
            training_id = int(training_id)
        except ValueError:
            return JsonResponse({'success': False, 'error': 'Invalid training ID format'})
            
        training = get_object_or_404(Training, id=training_id)
        date_str = request.POST.get('date') or request.GET.get('date')
        from datetime import datetime
        if not date_str:
            return JsonResponse({'success': False, 'error': 'Date is required for attendance delete'})
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except Exception:
            return JsonResponse({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD.'})
        att_file = TrainingAttendanceFile.objects.filter(training=training, date=date).order_by('-uploaded_at').first()
        if not att_file:
            return JsonResponse({'success': False, 'error': 'No attendance file to delete'})
        import os
        from django.core.files.storage import default_storage
        try:
            att_file.delete()
            try:
                if default_storage.exists(att_file.file.name):
                    default_storage.delete(att_file.file.name)
            except Exception as e:
                print(f"Warning: Could not delete physical file: {str(e)}")
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    return JsonResponse({'success': False, 'error': 'Invalid method'}, status=405)

@login_required
def api_training_attendance_status(request, training_ids):
    """Get the current status of attendance files for a training and date"""
    # Get the first training ID from the comma-separated list
    training_id = training_ids.split(',')[0].strip()
    try:
        training_id = int(training_id)
    except ValueError:
        return JsonResponse({'success': False, 'error': 'Invalid training ID format'})
        
    training = get_object_or_404(Training, id=training_id)
    date_str = request.GET.get('date')
    from datetime import datetime
    if not date_str:
        return JsonResponse({'success': True, 'has_file': False, 'file_info': None, 'p_no_count': 0, 'without_p_no_count': 0, 'total_count': 0})
    try:
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except Exception:
        return JsonResponse({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD.'})
    att_file = TrainingAttendanceFile.objects.filter(training=training, date=date).order_by('-uploaded_at').first()
    if not att_file:
        return JsonResponse({
            'success': True,
            'has_file': False,
            'file_info': None,
            'p_no_count': 0,
            'without_p_no_count': 0,
            'total_count': 0,
        })
    import pandas as pd
    import os
    from django.core.files.storage import default_storage
    p_no_count = 0
    without_p_no_count = 0
    total_count = 0
    try:
        file_path = att_file.file.path
        if not os.path.exists(file_path):
            return JsonResponse({
                'success': True,
                'has_file': False,
                'file_info': None,
                'p_no_count': 0,
                'without_p_no_count': 0,
                'total_count': 0,
            })
        with default_storage.open(att_file.file.name, 'rb') as f:
            df = pd.read_excel(f)
            df.columns = [str(c).strip() for c in df.columns]
            if 'P No.' in df.columns:
                p_no_count = int(df['P No.'].notnull().sum())
                without_p_no_count = int(df['P No.'].isnull().sum())
                total_count = int(len(df))
            else:
                total_count = int(len(df))
    except Exception as e:
        print(f"Error reading attendance file: {str(e)}")
        return JsonResponse({
            'success': True,
            'has_file': True,
            'file_info': {
                'name': os.path.basename(att_file.file.name),
                'url': att_file.file.url,
            },
            'p_no_count': 0,
            'without_p_no_count': 0,
            'total_count': 0,
            'error': str(e)
        })
    return JsonResponse({
        'success': True,
        'has_file': True,
        'file_info': {
            'name': os.path.basename(att_file.file.name),
            'url': att_file.file.url,
        },
        'p_no_count': p_no_count,
        'without_p_no_count': without_p_no_count,
        'total_count': total_count,
    })

@login_required
def api_training_attendance_list(request, training_id):
    """Get a list of all attendance files for a training"""
    training = get_object_or_404(Training, id=training_id)
    att_files = training.attendance_files.order_by('-uploaded_at')
    
    files_list = [{
        'id': att_file.id,
        'name': att_file.file.name.split('/')[-1],
        'url': att_file.file.url,
        'uploaded_at': att_file.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
    } for att_file in att_files]
    
    return JsonResponse({
        'success': True,
        'files': files_list
    })

@require_GET
@login_required
def api_faculty_detail(request, faculty_id):
    try:
        faculty = Faculty.objects.get(pk=faculty_id)
        data = {
            "success": True,
            "faculty": {
                "id": faculty.id,
                "name": faculty.name,
                "faculty_dept": faculty.faculty_dept,
                "faculty_t_no": faculty.faculty_t_no,
                # Add other fields as needed
            }
        }
        return JsonResponse(data)
    except Faculty.DoesNotExist:
        return JsonResponse({"success": False, "error": "Faculty not found"}, status=404)

@require_http_methods(["POST"])
@login_required
def update_training_type(request, training_id):
    try:
        data = json.loads(request.body)
        program_type = data.get('program_type')
        
        # Validate program type
        if program_type not in ['Calendar Program', 'Non Calendar Program']:
            return JsonResponse({'success': False, 'error': 'Invalid program type'}, status=400)
            
        # Get the training and verify it exists
        training = get_object_or_404(Training, id=training_id)
        
        # Update only this training's program type
        training.program_type = program_type
        training.save()
        
        # Return only serializable data
        return JsonResponse({
            'success': True,
            'message': f'Training type updated to {program_type}',
            'training': {
                'id': training.id,
                'name': training.training_name,
                'program_type': training.program_type
            }
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        # Log the full error for debugging
        import traceback
        print(f"Error in update_training_type: {str(e)}")
        print(traceback.format_exc())
        # Return a clean error message
        return JsonResponse({'success': False, 'error': 'An error occurred while updating the training type'}, status=500)

@require_http_methods(["GET"])
@login_required
def get_training_schedule(request, training_id):
    """API endpoint to get a single training's schedule"""
    try:
        # Get the training
        training = get_object_or_404(Training, id=training_id)
        
        # Get the date parameter
        date_str = request.GET.get('date')
        if not date_str:
            return JsonResponse({'error': 'Date parameter is required'}, status=400)
            
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return JsonResponse({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)
        
        # Get the schedule for this training and date
        schedule = Schedule.objects.filter(
            training=training,
            date=date
        ).select_related('faculty', 'hall', 'program').first()
        
        if not schedule:
            # Return a response indicating no schedule exists
            return JsonResponse({
                'success': True,
                'schedule_id': None,
                'message': 'No schedule found for this training and date'
            })
            
        # Format the schedule data
        schedule_data = {
            'success': True,
            'schedule_id': schedule.id,
            'program_id': training.program.id if training.program else None,
            'program': training.program.name if training.program else None,
            'program_type': training.program_type,
            'training_id': training.id,
            'training_name': training.training_name,
            'date': schedule.date.strftime('%Y-%m-%d'),
            'start_time': schedule.start_time.strftime('%H:%M') if schedule.start_time else None,
            'end_time': schedule.end_time.strftime('%H:%M') if schedule.end_time else None,
            'duration': schedule.duration,
            'faculty': schedule.faculty.name if schedule.faculty else None,
            'faculty_id': schedule.faculty.id if schedule.faculty else None,
            'faculty_dept': schedule.faculty.faculty_dept if schedule.faculty else None,
            'hall': schedule.hall.name if schedule.hall else None,
            'hall_id': schedule.hall.id if schedule.hall else None,
            'capacity': schedule.hall.capacity if schedule.hall else None,
            'students': schedule.students,
            'status': schedule.status,
            'document_url': schedule.document.url if schedule.document else None
        }
        
        return JsonResponse(schedule_data)
        
    except Exception as e:
        print(f"[DEBUG] Error in get_training_schedule: {str(e)}")
        import traceback
        print(traceback.format_exc())
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@csrf_exempt
@require_http_methods(["POST"])
def api_update_training_type(request, training_id):
    try:
        data = json.loads(request.body)
        program_type = data.get('program_type')
        
        if not program_type:
            return JsonResponse({'success': False, 'error': 'Program type is required'}, status=400)
            
        try:
            training = Training.objects.get(id=training_id)
        except Training.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Training not found'}, status=404)
            
        training.program_type = program_type
        training.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Training type updated successfully',
            'training': {
                'id': training.id,
                'program_type': training.program_type
            }
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        print('[DEBUG] Error updating training type:', str(e))
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@csrf_exempt
@login_required
@require_http_methods(["POST", "DELETE"])
def api_schedule_upload_document(request, schedule_id):
    try:
        schedule = get_object_or_404(Schedule, id=schedule_id)
        if request.method == "POST":
            files = request.FILES.getlist('document')
            if not files:
                return JsonResponse({'success': False, 'error': 'No files uploaded'}, status=400)
            uploaded_files = []
            for file in files:
                if not file.name.lower().endswith('.pdf'):
                    return JsonResponse({'success': False, 'error': 'Only PDF files are allowed'}, status=400)
                # Delete existing document if any
                if schedule.document:
                    schedule.document.delete(save=False)
                # Save new document
                schedule.document = file
                schedule.save()
                uploaded_files.append({
                    'name': file.name,
                    'url': schedule.document.url if schedule.document else None
                })
            return JsonResponse({
                'success': True,
                'message': f'Successfully uploaded {len(uploaded_files)} document(s)',
                'files': uploaded_files
            })
        elif request.method == "DELETE":
            if schedule.document:
                schedule.document.delete(save=False)
                schedule.document = None
                schedule.save()
                return JsonResponse({'success': True, 'message': 'Document deleted successfully'})
            else:
                return JsonResponse({'success': False, 'error': 'No document to delete'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_http_methods(["POST"])
@login_required
def api_schedule_update_type(request, schedule_id):
    try:
        data = json.loads(request.body)
        program_type = data.get('program_type')
        
        if not program_type:
            return JsonResponse({'success': False, 'error': 'Program type is required'}, status=400)
            
        try:
            schedule = Schedule.objects.get(id=schedule_id)
        except Schedule.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Schedule not found'}, status=404)
            
        schedule.program_type = program_type
        schedule.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Schedule type updated successfully',
            'schedule': {
                'id': schedule.id,
                'program_type': schedule.program_type
            }
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        print('[DEBUG] Error updating schedule type:', str(e))
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_GET
def api_program_trainings(request):
    categories = Program.objects.values_list('category', flat=True).distinct()
    data = []
    for category in categories:
        trainings = Training.objects.filter(program__category=category).values_list('training_name', flat=True).distinct()
        data.append({
            'category': category,
            'trainings': list(trainings)
        })
    return JsonResponse(data, safe=False)

def scheduling(request):
    schedules = Schedule.objects.all().order_by('-date')
    halls = Hall.objects.all().order_by('name')  # Get all halls ordered by name
    
    context = {
        'schedules': schedules,
        'halls': halls,  # Add halls to context
    }
    return render(request, 'dashboard/scheduling.html', context)

@login_required
def generate_attendance_report(request):
    try:
        program_id = request.GET.get('program_id')
        training_ids = request.GET.get('training_ids', '').split(',')
        
        if not program_id or not training_ids:
            return JsonResponse({'error': 'Missing program_id or training_ids'}, status=400)
            
        program = Program.objects.get(id=program_id)
        trainings = Training.objects.filter(id__in=training_ids)
        
        # Create a new Excel workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Attendance Report"
        
        # Add headers
        headers = [
            'Sr. No.', 'P No.', 'Employee Name', 'Employee Grade', 'Employee Department',
            'Company/Contractor', 'Mobile No', 'Program Type', 'Training Name',
            'Start Date', 'End Date', 'Start Time', 'End Time', 'Faculty T No.', 'Faculty', 'Hall', 'Gender'
        ]
        ws.append(headers)
        
        # Style the header row
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
        
        row_num = 2  # Start from row 2 (after headers)
        
        # Process each training
        for training in trainings:
            # Get the schedule for this training
            schedule = Schedule.objects.filter(training=training).first()
            
            # Get faculty T No. if faculty exists
            faculty_t_no = ''
            if schedule and schedule.faculty:
                faculty_employee = Employee.objects.filter(name=schedule.faculty.name).first()
                if faculty_employee:
                    faculty_t_no = faculty_employee.pers_no
            
            # Get the attendance file for this training
            att_file = TrainingAttendanceFile.objects.filter(training=training).first()
            
            if att_file and att_file.file:
                # Read the uploaded Excel file
                df = pd.read_excel(att_file.file.path)
                
                # Clean column names by stripping spaces
                df.columns = df.columns.str.strip()
                
                # Print column names for debugging
                print("Available columns in attendance file:", df.columns.tolist())
                
                # Process each row in the attendance file
                for index, row in df.iterrows():
                    # Get P No. from the row and convert from float to integer string
                    p_no = row.get('P No.', '') or row.get('P No', '') or row.get('PNo', '')
                    if p_no and not pd.isna(p_no):  # Check if p_no is not NaN
                        p_no = str(int(float(p_no)))  # Convert float to int to string
                    else:
                        p_no = ''
                    print(f"Processing P No: {p_no}")
                    
                    # Try to find employee by P No. matching pers_no
                    employee = None
                    if p_no:
                        employee = Employee.objects.filter(pers_no=p_no).first()
                        print(f"Found employee: {employee.name if employee else 'None'}")
                        if employee:
                            print(f"Employee gender: {employee.gender_key}")
                    
                    # Get employee name, handling different possible column names
                    employee_name = row.get('Name', '') or row.get('name', '') or row.get('NAME', '')
                    
                    ws.append([
                        row_num - 1,  # Sr. No.
                        p_no,  # P No.
                        employee_name,  # Employee Name
                        row.get('Grade', '') or row.get('grade', '') or row.get('GRADE', ''),  # Employee Grade
                        row.get('Department', '') or row.get('department', '') or row.get('DEPARTMENT', ''),  # Employee Department
                        row.get('Company /Contractor', '') or row.get('Company/Contractor', '') or row.get('Company', ''),  # Company/Contractor
                        row.get('Mobile No', '') or row.get('Mobile No.', '') or row.get('Mobile', ''),  # Mobile No
                        program.program_type,  # Program Type
                        training.training_name,  # Training Name
                        schedule.date if schedule else '',  # Start Date
                        schedule.end_date if schedule else '',  # End Date
                        schedule.start_time if schedule else '',  # Start Time
                        schedule.end_time if schedule else '',  # End Time
                        faculty_t_no,  # Faculty T No.
                        schedule.faculty.name if schedule and schedule.faculty else '',  # Faculty
                        schedule.hall.name if schedule and schedule.hall else '',  # Hall
                        employee.gender_key if employee else ''  # Gender from Employee model
                    ])
                    row_num += 1
        
        # 6. Save and return the Excel file
        response = HttpResponse(
            content_type='application/vnd.openpyxl.formats-officedocument.spreadsheetml.sheet'
        )
        # Get the start date from the schedule
        start_date = schedule.date if schedule else datetime.now()
        filename = f'{program.name}_{training.training_name}_{start_date.strftime("%d_%m_%Y")}.xlsx'
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        wb.save(response)
        return response
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@csrf_exempt
@login_required
def api_detailed_schedule(request):
    if request.method == 'GET':
        schedule_id = request.GET.get('schedule_id')
        if schedule_id:
            details = DetailedSchedule.objects.filter(schedule_id=schedule_id)
        else:
            details = DetailedSchedule.objects.all()
        data = [model_to_dict(d) for d in details]
        return JsonResponse({'details': data})
    elif request.method == 'POST':
        import json
        data = json.loads(request.body)
        schedule_id = data.get('schedule')
        notes = data.get('notes', '')
        attachment = None  # File uploads should use FormData/multipart, not JSON
        detail = DetailedSchedule.objects.create(schedule_id=schedule_id, notes=notes)
        return JsonResponse({'success': True, 'detail': model_to_dict(detail)})
    else:
        return JsonResponse({'error': 'Method not allowed'}, status=405)

@csrf_exempt
@login_required
def api_detailed_schedule_detail(request, pk):
    try:
        detail = DetailedSchedule.objects.get(pk=pk)
    except DetailedSchedule.DoesNotExist:
        return JsonResponse({'error': 'Not found'}, status=404)
    if request.method == 'GET':
        return JsonResponse({'detail': model_to_dict(detail)})
    elif request.method in ['PUT', 'PATCH']:
        import json
        data = json.loads(request.body)
        detail.notes = data.get('notes', detail.notes)
        detail.save()
        return JsonResponse({'success': True, 'detail': model_to_dict(detail)})
    elif request.method == 'DELETE':
        detail.delete()
        return JsonResponse({'success': True})
    else:
        return JsonResponse({'error': 'Method not allowed'}, status=405)

def check_excel_file_exists(schedule_id):
    """Check if an Excel file exists for a given schedule"""
    try:
        excel_dir = settings.MEDIA_ROOT / 'feedback_excel'
        if not excel_dir.exists():
            return False
        
        # Look for files that start with the schedule ID
        pattern = f"schedule_{schedule_id}_*"
        matching_files = list(excel_dir.glob(pattern))
        return len(matching_files) > 0
    except Exception:
        return False

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def schedule_table_api(request):
    paginator = PageNumberPagination()
    paginator.page_size = 15
    snapshots = DetailedScheduleSnapshot.objects.order_by('-date')
    result_page = paginator.paginate_queryset(snapshots, request)
    serializer = ScheduleTableSerializer(result_page, many=True)
    
    # Add Excel file existence information to each schedule
    data = serializer.data
    for item in data:
        item['has_excel_file'] = check_excel_file_exists(item['id'])
    
    return paginator.get_paginated_response(data)

@csrf_exempt
@login_required
@require_http_methods(["POST"])
def api_schedule_upload_excel(request, schedule_id):
    """Upload Excel file for schedule analysis, with category validation"""
    try:
        schedule = get_object_or_404(Schedule, id=schedule_id)
        file = request.FILES.get('file')
        category = request.POST.get('category') or request.GET.get('category')
        valid_categories = ['feedback', 'pre', 'post']
        if not category or category not in valid_categories:
            return JsonResponse({'success': False, 'error': f"Invalid or missing category. Must be one of: {', '.join(valid_categories)}"}, status=400)
        if not file:
            return JsonResponse({'success': False, 'error': 'No file uploaded'})
        if not file.name.endswith(('.xlsx', '.xls')):
            return JsonResponse({'success': False, 'error': 'Please upload an Excel file'})
        
        # Save the file
        fs = FileSystemStorage(location=settings.MEDIA_ROOT / 'feedback_excel')
        filename = fs.save(f"schedule_{schedule_id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}_{file.name}", file)
        
        # Store file info in session for analysis
        request.session[f'feedback_excel_{schedule_id}'] = {
            'filename': filename,
            'original_name': file.name,
            'uploaded_at': timezone.now().isoformat()
        }
        
        # Extract English columns for admin model
        import pandas as pd
        import re
        def extract_english(col):
            match = re.search(r'\(([^)]+)\)', col)
            return match.group(1).strip() if match else col
        try:
            df = pd.read_excel(fs.path(filename))
            english_columns = [extract_english(col) for col in df.columns]
        except Exception:
            english_columns = []
        # Create FeedbackExcelUpload record
        FeedbackExcelUpload.objects.create(
            training=schedule.training,
            schedule=schedule,
            file=f'feedback_excel/{filename}',
            original_name=file.name,
            extracted_english_columns=english_columns,
            category=category
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Excel file uploaded successfully',
            'filename': filename,
            'schedule_id': schedule_id
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
def feedback_analysis(request, schedule_id):
    """Display analysis page for uploaded Excel file"""
    import re
    def extract_english(col):
        match = re.search(r'\(([^)]+)\)', col)
        return match.group(1).strip() if match else col
    try:
        schedule = get_object_or_404(Schedule, id=schedule_id)
        training = schedule.training
        excel_upload = FeedbackExcelUpload.objects.filter(
            training=training,
            schedule=schedule,
            category='feedback',
        ).order_by('-uploaded_at').first()
        if not excel_upload or not excel_upload.file:
            return render(request, 'dashboard/assessment/analysis_error.html', {
                'error_message': 'No Excel file found for analysis for this schedule.'
            })
        file_path = excel_upload.file.path
        import pandas as pd
        df = pd.read_excel(file_path)
        original_columns = list(df.columns)
        english_columns = excel_upload.extracted_english_columns if excel_upload.extracted_english_columns else [extract_english(col) for col in df.columns]
        data_rows = df.to_dict(orient='records') if not df.empty else []
        
        total_rows = int(len(df))
        total_columns = int(len(df.columns))
        column_info = []
        for col in df.columns:
            col_data = df[col].dropna()
            column_info.append({
                'name': str(col),
                'type': str(df[col].dtype),
                'non_null_count': int(len(col_data)),
                'null_count': int(df[col].isnull().sum()),
                'unique_values': int(df[col].nunique()) if df[col].dtype in ['object', 'string'] else None
            })
        data_quality = {
            'total_cells': int(total_rows * total_columns),
            'null_cells': int(df.isnull().sum().sum()),
            'completeness_rate': float(((total_rows * total_columns) - df.isnull().sum().sum()) / (total_rows * total_columns) * 100)
        }
        chart_data = {
            'column_types': {},
            'null_distribution': {},
            'top_values': {}
        }
        for col in df.columns:
            dtype = str(df[col].dtype)
            chart_data['column_types'][dtype] = int(chart_data['column_types'].get(dtype, 0)) + 1
        null_counts = df.isnull().sum()
        chart_data['null_distribution'] = {str(col): int(count) for col, count in null_counts.items()}
        for col in df.columns:
            if df[col].dtype in ['object', 'string']:
                top_vals = df[col].value_counts().head(5)
                chart_data['top_values'][str(col)] = {str(k): int(v) for k, v in top_vals.items()}
        custom_metrics = []
        
        # Use dynamic category detection
        column_categories = detect_column_categories(english_columns)
        
        # Create custom metrics based on detected categories
        if len(column_categories['satisfaction']) >= 2:
            try:
                actual_cols = []
                for eng_col in column_categories['satisfaction']:
                    for orig_col in df.columns:
                        if eng_col and eng_col.lower() in str(orig_col).lower():
                            actual_cols.append(orig_col)
                            break
                if len(actual_cols) >= 2:
                    df['Total Satisfaction'] = df[actual_cols].mean(axis=1)
                    custom_metrics.append({'label': 'Total Satisfaction (Mean)', 'value': 'Total Satisfaction'})
            except Exception as e:
                print(f"Error creating Total Satisfaction metric: {e}")
        
        if column_categories['attendance']:
            custom_metrics.append({'label': 'Attendance Rate', 'value': 'Attendance'})
        
        if column_categories['score']:
            custom_metrics.append({'label': 'Average Score', 'value': 'Score'})
        
        if column_categories['knowledge']:
            custom_metrics.append({'label': 'Knowledge Assessment', 'value': 'Knowledge'})
        
        if column_categories['skill']:
            custom_metrics.append({'label': 'Skill Assessment', 'value': 'Skill'})
        
        if column_categories['behavior']:
            custom_metrics.append({'label': 'Behavior Assessment', 'value': 'Behavior'})
        
        dropdown_options = [{'label': col, 'value': col} for col in english_columns]
        dropdown_options = custom_metrics + dropdown_options
        context = {
            'schedule': schedule,
            'excel_info': {
                'original_name': excel_upload.original_name,
                'filename': excel_upload.file.name,
                'uploaded_at': excel_upload.uploaded_at,
            },
            'analysis_data': {
                'total_rows': total_rows,
                'total_columns': total_columns,
                'column_info': column_info,
                'data_quality': data_quality,
                'chart_data': chart_data
            },
            'original_columns': original_columns,
            'english_columns': english_columns,
            'dropdown_options': dropdown_options,
            'data_rows': data_rows,
        }
        return render(request, 'dashboard/assessment/feedback_analysis.html', context)
    except Exception as e:
        messages.error(request, f'Error analyzing Excel file: {str(e)}')
        return redirect('dashboard:feedback_form')

@login_required
def api_feedback_analysis_data(request, schedule_id):
    """API endpoint to get analysis data for charts"""
    try:
        schedule = get_object_or_404(Schedule, id=schedule_id)
        excel_info = request.session.get(f'feedback_excel_{schedule_id}')
        
        if not excel_info:
            return JsonResponse({'success': False, 'error': 'No Excel file found'})
        
        file_path = settings.MEDIA_ROOT / 'feedback_excel' / excel_info['filename']
        
        if not file_path.exists():
            return JsonResponse({'success': False, 'error': 'Excel file not found'})
        
        df = pd.read_excel(file_path)
        
        # Prepare detailed analysis data
        analysis_data = {
            'column_analysis': [],
            'data_distribution': {},
            'correlation_data': {},
            'summary_stats': {}
        }
        
        # Column analysis
        for col in df.columns:
            col_data = df[col].dropna()
            analysis_data['column_analysis'].append({
                'column': str(col),
                'type': str(df[col].dtype),
                'count': len(col_data),
                'null_count': df[col].isnull().sum(),
                'unique_count': df[col].nunique(),
                'min': float(col_data.min()) if df[col].dtype in ['int64', 'float64'] else None,
                'max': float(col_data.max()) if df[col].dtype in ['int64', 'float64'] else None,
                'mean': float(col_data.mean()) if df[col].dtype in ['int64', 'float64'] else None,
                'std': float(col_data.std()) if df[col].dtype in ['int64', 'float64'] else None
            })
        
        # Data distribution for categorical columns
        for col in df.columns:
            if df[col].dtype in ['object', 'string']:
                value_counts = df[col].value_counts().head(10)
                analysis_data['data_distribution'][str(col)] = {
                    'labels': list(value_counts.index),
                    'values': list(value_counts.values)
                }
        
        # Correlation matrix for numerical columns
        numerical_cols = df.select_dtypes(include=['int64', 'float64']).columns
        if len(numerical_cols) > 1:
            corr_matrix = df[numerical_cols].corr()
            analysis_data['correlation_data'] = {
                'columns': list(corr_matrix.columns),
                'correlation_matrix': corr_matrix.values.tolist()
            }
        
        # Summary statistics
        analysis_data['summary_stats'] = {
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'numerical_columns': len(numerical_cols),
            'categorical_columns': len(df.select_dtypes(include=['object', 'string']).columns),
            'total_missing_values': df.isnull().sum().sum(),
            'completeness_percentage': ((len(df) * len(df.columns)) - df.isnull().sum().sum()) / (len(df) * len(df.columns)) * 100
        }
        
        return JsonResponse({
            'success': True,
            'analysis_data': analysis_data
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@csrf_exempt
@login_required
def api_schedule_delete_excel(request, schedule_id):
    """Delete the uploaded Excel file for a schedule"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method'})
    try:
        excel_info = request.session.get(f'feedback_excel_{schedule_id}')
        if not excel_info:
            return JsonResponse({'success': False, 'error': 'No Excel file found for this schedule'})
        file_path = settings.MEDIA_ROOT / 'feedback_excel' / excel_info['filename']
        # Remove file from disk
        if file_path.exists():
            file_path.unlink()
        # Remove from session
        del request.session[f'feedback_excel_{schedule_id}']
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

def upload_feedback_excel(request, training_id, schedule_id=None):
    from .models import Training, Schedule
    training = Training.objects.get(id=training_id)
    schedule = None
    if schedule_id:
        schedule = Schedule.objects.get(id=schedule_id)
    # ... existing code ...
    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        import pandas as pd
        import re
        def extract_english(col):
            match = re.search(r'\(([^)]+)\)', col)
            return match.group(1).strip() if match else col
        try:
            df = pd.read_excel(excel_file)
            english_columns = [extract_english(col) for col in df.columns]
        except Exception:
            english_columns = []

        # ... existing code ...
        FeedbackExcelUpload.objects.create(
            training=training,
            schedule=schedule,
            file=excel_file,
            original_name=excel_file.name,
            extracted_english_columns=english_columns,
            category='feedback',
        )
        # ... existing code ...

def upload_pre_assessment_excel(request, training_id, schedule_id=None):
    from .models import Training
    training = Training.objects.get(id=training_id)
    # ... existing code ...
    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        import pandas as pd
        import re
        def extract_english(col):
            match = re.search(r'\(([^)]+)\)', col)
            return match.group(1).strip() if match else col
        try:
            df = pd.read_excel(excel_file)
            english_columns = [extract_english(col) for col in df.columns]
        except Exception:
            english_columns = []
        schedule = None
        if schedule_id:
            from .models import Schedule
            schedule = Schedule.objects.get(id=schedule_id)
        FeedbackExcelUpload.objects.create(
            training=training,
            schedule=schedule,
            file=excel_file,
            original_name=excel_file.name,
            extracted_english_columns=english_columns,
            category='pre',
        )
        # ... existing code ...

def upload_post_assessment_excel(request, training_id, schedule_id=None):
    from .models import Training
    training = Training.objects.get(id=training_id)
    # ... existing code ...
    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        import pandas as pd
        import re
        def extract_english(col):
            match = re.search(r'\(([^)]+)\)', col)
            return match.group(1).strip() if match else col
        try:
            df = pd.read_excel(excel_file)
            english_columns = [extract_english(col) for col in df.columns]
        except Exception:
            english_columns = []
        schedule = None
        if schedule_id:
            from .models import Schedule
            schedule = Schedule.objects.get(id=schedule_id)
        FeedbackExcelUpload.objects.create(
            training=training,
            schedule=schedule,
            file=excel_file,
            original_name=excel_file.name,
            extracted_english_columns=english_columns,
            category='post',
        )
        # ... existing code ...



@login_required
def pre_post_improvement_analysis(request, schedule_id):
    # Find the schedule and associated training
    schedule = get_object_or_404(Schedule, id=schedule_id)
    training = schedule.training
    # Find the pre and post assessment Excel uploads for this training/schedule
    from .assessment_models import FeedbackExcelUpload
    pre_upload = FeedbackExcelUpload.objects.filter(training=training, schedule=schedule, category='pre').order_by('-uploaded_at').first()
    post_upload = FeedbackExcelUpload.objects.filter(training=training, schedule=schedule, category='post').order_by('-uploaded_at').first()
    if not pre_upload or not post_upload or not pre_upload.file or not post_upload.file:
        return render(request, 'dashboard/assessment/analysis_error.html', {'error_message': 'Pre or post assessment Excel file not found for this schedule.'})
    import pandas as pd
    pre_df = pd.read_excel(pre_upload.file.path)
    post_df = pd.read_excel(post_upload.file.path)
    # Use Pers No. as the unique identifier
    pers_no_col = None
    for col in pre_df.columns:
        if 'pers no' in col.lower():
            pers_no_col = col
            break
    if not pers_no_col:
        return render(request, 'dashboard/assessment/analysis_error.html', {'error_message': 'Could not find Pers No. column in pre assessment file.'})
    
    # Force string conversion for Pers No. column to avoid merge issues
    pre_df[pers_no_col] = pre_df[pers_no_col].astype(str)
    post_df[pers_no_col] = post_df[pers_no_col].astype(str)
    
    # Use new standardized naming convention for questions and points
    pre_questions, pre_points = detect_question_and_points_columns(pre_df.columns)
    post_questions, post_points = detect_question_and_points_columns(post_df.columns)
    
    # Find matching question columns between pre and post files
    matching_questions = [q for q in pre_questions if q in post_questions]
    
    if not matching_questions:
        return render(request, 'dashboard/assessment/analysis_error.html', 
                     {'error_message': 'No matching question columns found between pre and post assessment files.'})
    
    # Merge pre and post on Pers No.
    merged = pd.merge(pre_df[[pers_no_col] + matching_questions], 
                    post_df[[pers_no_col] + matching_questions], 
                    on=pers_no_col, suffixes=('_pre', '_post'))
    
    improvement_rates = {}
    for question in matching_questions:
        pre_scores = merged[f'{question}_pre']
        post_scores = merged[f'{question}_post']
        valid = pre_scores.notnull() & post_scores.notnull()
        improvement_count = ((post_scores[valid] > pre_scores[valid])).sum()
        total_students = valid.sum()
        rate = (improvement_count / total_students * 100) if total_students > 0 else 0
        
        # Use the question text (without "Que -" prefix) as the key
        question_text = extract_question_text(question)
        improvement_rates[question_text] = round(rate, 2)
    context = {
        'category': 'pre',
        'improvement_rates': improvement_rates,
        'improvement_rates_json': json.dumps(improvement_rates) if improvement_rates else '{}',  # Properly serialize for JavaScript
        'show_improvement_chart': True,
        'schedule': schedule,
        'excel_info': {
            'original_name': pre_upload.original_name,
            'filename': pre_upload.file.name,
            'uploaded_at': pre_upload.uploaded_at,
        },
    }
    return render(request, 'dashboard/assessment/feedback_analysis.html', context)

def is_english_only(text):
    return all(c.isascii() and (c.isalpha() or c.isdigit() or c in ' .,-()[]') for c in text) and any(c.isalpha() for c in text)
def extract_english(col):
    match = re.search(r'\(([^)]+)\)', col)
    if match and is_english_only(match.group(1)):
        return match.group(1).strip()
    if is_english_only(col):
        return col.strip()
    if '-' in col:
        parts = [p.strip() for p in col.split('-')]
        for part in parts:
            if is_english_only(part):
                return part
    return None

def get_metadata_columns(pers_no_col):
    """Get metadata columns based on common patterns"""
    metadata_patterns = [
        pers_no_col,
        'Name', 'Email', 'Employee Name', 'Employee Name',
        'पदनाम क्रमांक', 'नाम', 'ईमेल',  # Hindi/Marathi equivalents
        'ID', 'Employee ID', 'Staff ID', 'Student ID',
        'Department', 'Dept', 'Division', 'Unit',
        'Designation', 'Position', 'Role',
        'Phone', 'Mobile', 'Contact',
        'Address', 'Location', 'City', 'State',
        'Date', 'Time', 'Timestamp', 'Created', 'Updated'
    ]
    return set(metadata_patterns)

def detect_column_categories(english_columns):
    """Dynamically detect column categories based on content"""
    categories = {
        'satisfaction': [],
        'score': [],
        'attendance': [],
        'knowledge': [],
        'skill': [],
        'behavior': [],
        'understanding': [],
        'application': [],
        'feedback': [],
        'rating': []
    }
    
    for col in english_columns:
        col_lower = col.lower()
        for category, keywords in {
            'satisfaction': ['satisfaction', 'satisfied', 'happy', 'content'],
            'score': ['score', 'mark', 'grade', 'point', 'total'],
            'attendance': ['attendance', 'present', 'absent', 'participation'],
            'knowledge': ['knowledge', 'know', 'understand', 'comprehend'],
            'skill': ['skill', 'ability', 'capability', 'proficiency'],
            'behavior': ['behavior', 'behaviour', 'conduct', 'attitude'],
            'understanding': ['understanding', 'comprehension', 'grasp'],
            'application': ['application', 'apply', 'implement', 'use'],
            'feedback': ['feedback', 'comment', 'suggestion', 'opinion'],
            'rating': ['rating', 'rate', 'evaluate', 'assess']
        }.items():
            if any(keyword in col_lower for keyword in keywords):
                categories[category].append(col)
    
    return categories

def detect_question_and_points_columns(columns):
    """Detect question and points columns using standardized naming convention"""
    questions = []
    points = []
    
    for col in columns:
        col_str = str(col).strip()
        if col_str.startswith('Que -'):
            questions.append(col)
        elif col_str.startswith('Points -'):
            points.append(col)
    
    return questions, points
    
def extract_question_text(column_name):
    """Extract the question text from a column name"""
    col_str = str(column_name).strip()
    if col_str.startswith('Que -'):
        return col_str[5:].strip()  # Remove "Que -" prefix
    return col_str
    
def extract_points_text(column_name):
    """Extract the points text from a column name"""
    col_str = str(column_name).strip()
    if col_str.startswith('Points -'):
        return col_str[8:].strip()  # Remove "Points -" prefix
    return col_str

def find_col(df, search):
    for col in df.columns:
        if search in col.lower().replace(' ', ''):
            return col
    return None

@login_required
def idi_analysis(request, schedule_id):
    """Calculate and display Item Difficulty Index (IDI) for pre and post assessments"""
    try:
        schedule = get_object_or_404(Schedule, id=schedule_id)
        training = schedule.training
        
        # Find the pre and post assessment Excel uploads
        from .assessment_models import FeedbackExcelUpload
        pre_upload = FeedbackExcelUpload.objects.filter(
            training=training, 
            schedule=schedule, 
            category='pre'
        ).order_by('-uploaded_at').first()
        
        post_upload = FeedbackExcelUpload.objects.filter(
            training=training, 
            schedule=schedule, 
            category='post'
        ).order_by('-uploaded_at').first()
        
        if not pre_upload or not post_upload or not pre_upload.file or not post_upload.file:
            return render(request, 'dashboard/assessment/analysis_error.html', {
                'error_message': 'Pre or post assessment Excel file not found for this schedule.'
            })
        
        import pandas as pd
        pre_df = pd.read_excel(pre_upload.file.path)
        post_df = pd.read_excel(post_upload.file.path)
        
        # Find Pers No. column for student identification
        pers_no_col = None
        for col in pre_df.columns:
            if 'pers no' in col.lower():
                pers_no_col = col
                break
        
        if not pers_no_col:
            return render(request, 'dashboard/assessment/analysis_error.html', {
                'error_message': 'Could not find Pers No. column in pre assessment file.'
            })
        
        # Force string conversion for Pers No. column to avoid merge issues
        pre_df[pers_no_col] = pre_df[pers_no_col].astype(str)
        post_df[pers_no_col] = post_df[pers_no_col].astype(str)
        
        # Detect Points columns (not Questions) for IDI calculation
        pre_points, _ = detect_question_and_points_columns(pre_df.columns)
        post_points, _ = detect_question_and_points_columns(post_df.columns)
        
        # Find matching points columns between pre and post files
        matching_points = [p for p in pre_points if p in post_points]
        
        if not matching_points:
            return render(request, 'dashboard/assessment/analysis_error.html', {
                'error_message': 'No matching Points columns found between pre and post assessment files.'
            })
        
        # Calculate IDI for each question
        idi_data = {}
        
        for points_col in matching_points:
            # Get the corresponding question text for display
            question_text = extract_question_text(points_col.replace('Points -', 'Que -'))
            
            # Use the same logic as improvement chart - only count students in both files
            # Merge pre and post data for this specific question
            merged_question = pd.merge(
                pre_df[[pers_no_col, points_col]], 
                post_df[[pers_no_col, points_col]], 
                on=pers_no_col, suffixes=('_pre', '_post')
            )
            
            # Calculate Pre-test IDI using only students in both files
            pre_scores = merged_question[f'{points_col}_pre']
            pre_valid = pre_scores.notnull()
            pre_correct = (pre_scores[pre_valid] == 1).sum()  # Count students who scored 1 (correct)
            pre_total = pre_valid.sum()  # Count students with valid scores in both files
            pre_idi = (pre_correct / pre_total * 100) if pre_total > 0 else 0
            
            # Calculate Post-test IDI using only students in both files
            post_scores = merged_question[f'{points_col}_post']
            post_valid = post_scores.notnull()
            post_correct = (post_scores[post_valid] == 1).sum()  # Count students who scored 1 (correct)
            post_total = post_valid.sum()  # Count students with valid scores in both files
            post_idi = (post_correct / post_total * 100) if post_total > 0 else 0
            
            # Store IDI data
            idi_data[question_text] = {
                'pre_idi': round(pre_idi, 2),
                'post_idi': round(post_idi, 2),
                'pre_correct': int(pre_correct),
                'pre_total': int(pre_total),
                'post_correct': int(post_correct),
                'post_total': int(post_total),
                'improvement': round(post_idi - pre_idi, 2)
            }
        
        # Determine color scheme based on IDI patterns
        def get_idi_status(pre_idi, post_idi):
            if post_idi > 70:
                return 'good'  # Green: >70% Good (Well understood)
            elif post_idi >= 50:
                return 'moderate'  # Yellow: 50-70% Moderate
            else:
                return 'needs_attention'  # Red: <50% Poor understanding (Needs attention)
        
        # Add status to each question
        for question, data in idi_data.items():
            data['status'] = get_idi_status(data['pre_idi'], data['post_idi'])
        
        # Prepare data for chart
        questions = list(idi_data.keys())
        pre_idi_values = [idi_data[q]['pre_idi'] for q in questions]
        post_idi_values = [idi_data[q]['post_idi'] for q in questions]
        statuses = [idi_data[q]['status'] for q in questions]
        
        # Color scheme based on status
        color_scheme = {
            'effective': {'pre': 'rgba(255, 99, 132, 0.7)', 'post': 'rgba(54, 162, 235, 0.7)'},
            'needs_work': {'pre': 'rgba(255, 159, 64, 0.7)', 'post': 'rgba(255, 205, 86, 0.7)'},
            'too_easy': {'pre': 'rgba(75, 192, 192, 0.7)', 'post': 'rgba(153, 102, 255, 0.7)'},
            'confusing': {'pre': 'rgba(255, 99, 132, 0.7)', 'post': 'rgba(255, 99, 132, 0.7)'},
            'neutral': {'pre': 'rgba(201, 203, 207, 0.7)', 'post': 'rgba(201, 203, 207, 0.7)'}
        }
        
        # Prepare context data
        context = {
            'schedule': schedule,
            'training': training,
            'idi_data': idi_data,
            'questions': questions,
            'pre_idi_values': pre_idi_values,
            'post_idi_values': post_idi_values,
            'statuses': statuses,
            'color_scheme': color_scheme,
            'idi_data_json': json.dumps(idi_data),
            'show_idi_chart': True,
            'excel_info': {
                'pre_original_name': pre_upload.original_name,
                'post_original_name': post_upload.original_name,
                'uploaded_at': pre_upload.uploaded_at,
            },
        }
        
        return render(request, 'dashboard/assessment/idi_analysis.html', context)
        
    except Exception as e:
        import traceback
        print(f"Error in IDI analysis: {str(e)}")
        print(traceback.format_exc())
        return render(request, 'dashboard/assessment/analysis_error.html', {
            'error_message': f'Error calculating IDI: {str(e)}'
        })



