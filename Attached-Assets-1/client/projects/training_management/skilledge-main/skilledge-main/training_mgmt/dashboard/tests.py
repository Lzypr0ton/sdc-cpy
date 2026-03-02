from django.test import TestCase, Client
from dashboard.models import Schedule, Faculty, Hall, Program, Training
from allpairspy import AllPairs
from django.contrib.auth.models import User

# Create your tests here.

class PairwiseFilterCombinationsTest(TestCase):
    def setUp(self):
        # Minimal, known dataset
        hall1 = Hall.objects.create(name='Sankalpa', capacity=35)
        hall2 = Hall.objects.create(name='Saksham', capacity=60)
        faculty1 = Faculty.objects.create(name='John Doe', gender_key='Male', faculty_dept='HR', faculty_t_no='T001')
        faculty2 = Faculty.objects.create(name='Jane Smith', gender_key='Female', faculty_dept='Finance', faculty_t_no='T002')
        program1 = Program.objects.create(name='World Class Quality', program_type='Non Calendar Program')
        program2 = Program.objects.create(name='Advance Vehicle Features', program_type='Calendar Program')
        training1 = Training.objects.create(training_name='Quality Basics', program=program1)
        training2 = Training.objects.create(training_name='Vehicle Features', program=program2)
        Schedule.objects.create(
            program=program1, training=training1, faculty=faculty1, hall=hall1,
            date='2025-06-11', status='Completed'
        )
        Schedule.objects.create(
            program=program2, training=training2, faculty=faculty2, hall=hall2,
            date='2025-06-12', status='Planned'
        )
        User.objects.create_user(username='testuser', password='testpass')
        self.client = Client()
        self.client.login(username='testuser', password='testpass')

    def test_pairwise_filter_combinations(self):
        filter_options = [
            ['', 'Male', 'Female'],
            ['', 'John Doe', 'Jane Smith'],
            ['', 'HR', 'Finance'],
            ['', 'Calendar Program', 'Non Calendar Program'],
            ['', '2025-06-11', '2025-06-12'],
            ['', 'Sankalpa', 'Saksham'],
            ['', 'Completed', 'Planned'],
        ]
        keys = ['gender', 'faculty', 'department', 'program_type', 'date', 'hall', 'status']
        tested = 0
        for combo in AllPairs(filter_options):
            params = {k: v for k, v in zip(keys, combo) if v}
            response = self.client.get('/api/schedules/', params)
            self.assertEqual(response.status_code, 200, f"Failed for params: {params}")
            tested += 1
        print(f"Tested {tested} pairwise filter combinations.")
