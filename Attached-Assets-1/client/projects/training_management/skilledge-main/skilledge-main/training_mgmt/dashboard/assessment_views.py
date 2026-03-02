from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Avg, Count, Sum
from .models import Training, Program, Schedule
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from .serializers import ScheduleTableSerializer
from .assessment_models import FeedbackExcelUpload
import pandas as pd
import json
import re
from .auth_views import get_user_role

@login_required
def feedback_form(request):
    """View for handling training feedback forms - now shows schedule table"""
    print('User:', request.user, 'Role:', get_user_role(request.user))
    context = {
        'title': 'Feedback Form',
        'trainings': Training.objects.all().order_by('-created_at'),
        'is_beta': get_user_role(request.user) == 'beta',
    }
    return render(request, 'dashboard/assessment/feedback_form.html', context)

def extract_english(col):
    match = re.search(r'\(([^)]+)\)', col)
    return match.group(1).strip() if match else col

@login_required
def pre_assessment(request):
    """View for handling pre-training assessments"""
    print('User:', request.user, 'Role:', get_user_role(request.user))
    context = {
        'title': 'Pre Assessment',
        'upcoming_trainings': Training.objects.filter(start_date__isnull=False).order_by('start_date'),
        'preassessment_data': [],
        'is_beta': get_user_role(request.user) == 'beta',
    }
    # For each upcoming training, try to get the latest FeedbackExcelUpload
    for training in context['upcoming_trainings']:
        excel_upload = FeedbackExcelUpload.objects.filter(training=training).order_by('-uploaded_at').first()
        if excel_upload and excel_upload.file:
            try:
                df = pd.read_excel(excel_upload.file.path)
                english_columns = excel_upload.extracted_english_columns if excel_upload.extracted_english_columns else [extract_english(col) for col in df.columns]
                context['preassessment_data'].append({
                    'training': training,
                    'excel_upload': excel_upload,
                    'english_columns': english_columns,
                    'original_columns': list(df.columns),
                    'data': json.loads(
                        df.applymap(lambda x: x.item() if hasattr(x, "item") else x).to_json(orient='records')
                    ),
                })
            except Exception as e:
                context['preassessment_data'].append({
                    'training': training,
                    'excel_upload': excel_upload,
                    'error': str(e)
                })
    return render(request, 'dashboard/assessment/pre_assessment.html', context)

@login_required
def post_assessment(request):
    """View for handling post-training assessments"""
    print('User:', request.user, 'Role:', get_user_role(request.user))
    context = {
        'title': 'Post Assessment',
        'completed_trainings': Training.objects.filter(end_date__isnull=False).order_by('-end_date'),
        'postassessment_data': [],
        'is_beta': get_user_role(request.user) == 'beta',
    }
    # For each completed training, try to get the latest FeedbackExcelUpload
    for training in context['completed_trainings']:
        excel_upload = FeedbackExcelUpload.objects.filter(training=training).order_by('-uploaded_at').first()
        if excel_upload and excel_upload.file:
            try:
                df = pd.read_excel(excel_upload.file.path)
                english_columns = excel_upload.extracted_english_columns if excel_upload.extracted_english_columns else [extract_english(col) for col in df.columns]
                context['postassessment_data'].append({
                    'training': training,
                    'excel_upload': excel_upload,
                    'english_columns': english_columns,
                    'original_columns': list(df.columns),
                    'data': json.loads(
                        df.applymap(lambda x: x.item() if hasattr(x, "item") else x).to_json(orient='records')
                    ),
                })
            except Exception as e:
                context['postassessment_data'].append({
                    'training': training,
                    'excel_upload': excel_upload,
                    'error': str(e)
                })
    return render(request, 'dashboard/assessment/post_assessment.html', context)

@login_required
def manager_checklist(request):
    """View for handling manager's behavior assessment checklist"""
    print('User:', request.user, 'Role:', get_user_role(request.user))
    context = {
        'title': 'Manager Checklist',
        'trainings': Training.objects.filter(end_date__isnull=False).order_by('-end_date')
    }
    return render(request, 'dashboard/assessment/manager_checklist.html', context)

@login_required
def roi_dashboard(request):
    """View for ROI dashboard showing data from all assessment types"""
    # Get data for ROI calculations - using end_date as proxy for completed
    training_data = Training.objects.filter(end_date__isnull=False)
    
    # Calculate basic statistics
    print('User:', request.user, 'Role:', get_user_role(request.user))
    context = {
        'title': 'ROI Dashboard',
        'total_trainings': training_data.count(),
        'total_programs': Program.objects.count(),
        'recent_trainings': training_data.order_by('-end_date')[:10]
    }
    return render(request, 'dashboard/assessment/roi_dashboard.html', context)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def schedule_table_api(request):
    """API endpoint for paginated schedule table data"""
    paginator = PageNumberPagination()
    paginator.page_size = 15
    
    # Get all Schedule records
    queryset = Schedule.objects.all().order_by('-date')
    
    # Date filter
    date = request.GET.get('date')
    if date:
        queryset = queryset.filter(date=date)
    
    # Apply pagination
    result_page = paginator.paginate_queryset(queryset, request)
    
    # Serialize the data
    serializer = ScheduleTableSerializer(result_page, many=True)
    
    return paginator.get_paginated_response(serializer.data) 