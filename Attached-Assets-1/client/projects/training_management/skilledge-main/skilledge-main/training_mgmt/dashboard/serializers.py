from rest_framework import serializers
from .models import Schedule

class ScheduleTableSerializer(serializers.ModelSerializer):
    training_name = serializers.CharField(source='training.training_name', read_only=True)
    program_name = serializers.CharField(source='program.name', read_only=True)
    faculty_name = serializers.CharField(source='faculty.name', read_only=True)
    faculty_t_no = serializers.CharField(source='faculty.faculty_t_no', read_only=True)
    alt_faculty_name = serializers.CharField(source='alt_faculty.name', read_only=True)
    alt_faculty_t_no = serializers.CharField(source='alt_faculty.faculty_t_no', read_only=True)
    hall_name = serializers.CharField(source='hall.name', read_only=True)
    
    class Meta:
        model = Schedule
        fields = [
            'id', 'training_name', 'program_name', 'program_type', 'date', 
            'faculty_t_no', 'faculty_name', 'students', 'alt_faculty_name', 
            'alt_faculty_t_no', 'status', 'hall_name'
        ] 