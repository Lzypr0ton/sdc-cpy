from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.shortcuts import get_object_or_404
from dashboard.models import Training, Employee, TrainingAttendance
import pandas as pd
from datetime import datetime

@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(login_required, name='dispatch')
def upload_and_save_attendance(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid method'}, status=405)
    try:
        training_id = request.POST.get('training_id')
        date_str = request.POST.get('date')
        file = request.FILES.get('file')
        if not training_id or not date_str or not file:
            return JsonResponse({'success': False, 'error': 'Missing training_id, date, or file'})
        try:
            training = Training.objects.get(id=training_id)
        except Training.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Training not found'})
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except Exception:
            return JsonResponse({'success': False, 'error': 'Invalid date format. Use YYYY-MM-DD.'})
        if not file.name.endswith(('.xlsx', '.xls')):
            return JsonResponse({'success': False, 'error': 'Invalid file format. Please upload an Excel file.'})
        df = pd.read_excel(file)
        df.columns = df.columns.str.strip()
        count = 0
        for _, row in df.iterrows():
            p_no = row.get('P No.', '') or row.get('P No', '') or row.get('PNo', '')
            if p_no and not pd.isna(p_no):
                p_no = str(int(float(p_no)))
            else:
                continue
            employee = Employee.objects.filter(pers_no=p_no).first()
            if not employee:
                continue
            # Create or update attendance record
            obj, created = TrainingAttendance.objects.update_or_create(
                training=training, employee=employee, date=date,
                defaults={'attended': True}
            )
            count += 1
        return JsonResponse({'success': True, 'records_saved': count})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}) 