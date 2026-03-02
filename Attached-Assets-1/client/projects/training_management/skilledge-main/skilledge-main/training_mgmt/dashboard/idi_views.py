from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Schedule
from .assessment_models import FeedbackExcelUpload
import pandas as pd
import json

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

@login_required
def idi_analysis(request, schedule_id):
    """Calculate and display Item Difficulty Index (IDI) for pre and post assessments"""
    try:
        schedule = get_object_or_404(Schedule, id=schedule_id)
        training = schedule.training
        
        # Find the pre and post assessment Excel uploads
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
            
            # Calculate Pre-test IDI
            pre_scores = pre_df[points_col].dropna()
            pre_correct = (pre_scores == 1).sum()  # Count students who scored 1 (correct)
            pre_total = len(pre_scores)
            pre_idi = (pre_correct / pre_total * 100) if pre_total > 0 else 0
            
            # Calculate Post-test IDI
            post_scores = post_df[points_col].dropna()
            post_correct = (post_scores == 1).sum()  # Count students who scored 1 (correct)
            post_total = len(post_scores)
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
            if pre_idi < 50 and post_idi > 70:
                return 'effective'  # Green - Well taught
            elif pre_idi < 50 and post_idi < 50:
                return 'needs_work'  # Orange - Needs reinforcement
            elif pre_idi > 70 and post_idi > 70:
                return 'too_easy'  # Blue - Too basic
            elif pre_idi > 70 and post_idi < 60:
                return 'confusing'  # Red - Confusing training
            else:
                return 'neutral'  # Gray - Neutral
        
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