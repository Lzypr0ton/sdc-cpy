import os
from flask import Blueprint, render_template, request

records_bp = Blueprint(
    'student_records',
    __name__,
    template_folder=os.path.join(os.path.dirname(__file__), 'templates')
)

students = []

@records_bp.route('/', methods=['GET', 'POST'])
def student_records_page():
    if request.method == 'POST':
        name = request.form.get('name')
        roll_no = request.form.get('roll_no')
        student_class = request.form.get('student_class')
        attendance = request.form.get('attendance')
        if name and roll_no and student_class and attendance:
            students.append({
                "name": name,
                "roll_no": roll_no,
                "class": student_class,
                "attendance": attendance
            })
    return render_template('student_records.html', students=students)
