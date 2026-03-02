import os
from flask import Blueprint, render_template, request

performance_bp = Blueprint(
    'employee_performance',
    __name__,
    template_folder=os.path.join(os.path.dirname(__file__), 'templates')
)

employees = []

@performance_bp.route('/', methods=['GET', 'POST'])
def performance_page():
    if request.method == 'POST':
        name = request.form.get('name')
        rating = request.form.get('rating')
        comments = request.form.get('comments')
        if name and rating:
            employees.append({"name": name, "rating": rating, "comments": comments})
    return render_template('employee_performance.html', employees=employees)
