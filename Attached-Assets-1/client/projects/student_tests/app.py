import os
from flask import Blueprint, render_template, request

tests_bp = Blueprint(
    'student_tests',
    __name__,
    template_folder=os.path.join(os.path.dirname(__file__), 'templates')
)

tests = []

@tests_bp.route('/', methods=['GET', 'POST'])
def student_tests_page():
    if request.method == 'POST':
        name = request.form.get('name')
        subject = request.form.get('subject')
        marks = request.form.get('marks')
        if name and subject and marks:
            tests.append({
                "name": name,
                "subject": subject,
                "marks": marks
            })
    return render_template('student_tests.html', tests=tests)
