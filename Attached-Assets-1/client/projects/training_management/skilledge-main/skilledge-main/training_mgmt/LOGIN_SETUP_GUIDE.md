# Training Management System - Login Guide

## Quick Start

### Available Test Credentials:

| User Type | Username | Password | Access Level |
|-----------|----------|----------|--------------|
| Admin | `admin` | `admin123` | Full Access (All Modules) |
| User Alpha | `Alpha@1` | `Alpha@123` | Upload/Download Documents |
| User Beta | `Beta@1` | `Beta@123` | View Only |
| Test | `testuser` | `testuser123` | View Only |

## How to Setup Users

### Method 1: Using Django Shell (Recommended)

1. Open PowerShell and navigate to the Django project:
```powershell
cd "C:\Users\Laptop\Downloads\SDC Main\Attached-Assets-1\client\projects\training_management\skilledge-main\skilledge-main\training_mgmt"
```

2. Activate the virtual environment:
```powershell
.\venv\Scripts\Activate.ps1
```

3. Run the setup script:
```powershell
python manage.py shell < create_test_users.py
```

Or use shell and copy-paste:
```powershell
python manage.py shell
```

Then paste:
```python
from django.contrib.auth.models import User, Group

# Create groups
alpha_group, _ = Group.objects.get_or_create(name='User Alpha')
beta_group, _ = Group.objects.get_or_create(name='User Beta')

# Create Admin User
admin_user, _ = User.objects.get_or_create(username='admin')
admin_user.set_password('admin123')
admin_user.is_staff = True
admin_user.is_superuser = True
admin_user.save()
print("✓ Admin created: admin / admin123")

# Create Alpha User
alpha_user, _ = User.objects.get_or_create(username='Alpha@1')
alpha_user.set_password('Alpha@123')
alpha_user.is_staff = True
alpha_user.save()
alpha_user.groups.clear()
alpha_user.groups.add(alpha_group)
print("✓ Alpha created: Alpha@1 / Alpha@123")

# Create Beta User
beta_user, _ = User.objects.get_or_create(username='Beta@1')
beta_user.set_password('Beta@123')
beta_user.is_staff = False
beta_user.save()
beta_user.groups.clear()
beta_user.groups.add(beta_group)
print("✓ Beta created: Beta@1 / Beta@123")

# Create Test User
test_user, _ = User.objects.get_or_create(username='testuser')
test_user.set_password('testuser123')
test_user.is_staff = False
test_user.save()
test_user.groups.clear()
test_user.groups.add(beta_group)
print("✓ Test User created: testuser / testuser123")

exit()
```

### Method 2: Run Django Server and Register

1. Start the Django development server:
```powershell
cd "C:\Users\Laptop\Downloads\SDC Main\Attached-Assets-1\client\projects\training_management\skilledge-main\skilledge-main\training_mgmt"
.\venv\Scripts\Activate.ps1
python manage.py runserver 0.0.0.0:8000
```

2. Open your browser and go to:
   - **Login Page:** http://localhost:8000/accounts/login/
   - **Register New User:** http://localhost:8000/accounts/register/

3. Use the registration page to create new users with the desired roles

### Method 3: Using Django Admin

1. Create a superuser first:
```powershell
python manage.py createsuperuser
```

2. Start the server and go to:
   - http://localhost:8000/admin/
   
3. Add users manually through the admin interface

## Troubleshooting

### "Invalid credentials" error
- Make sure users are created in the database
- Check that the password is correct (case-sensitive)
- Verify user group assignments for Alpha and Beta users

### "Database locked" error
- Close any other Django instances running
- Delete `db.sqlite3` if corrupted and run migrations again:
```powershell
python manage.py migrate
```

### Reset Database (Caution: Deletes all data)
```powershell
rm db.sqlite3
python manage.py migrate
python manage.py createsuperuser
python create_test_users.py
```

## Login URLs

- **Login:** `/accounts/login/`
- **Register:** `/accounts/register/`
- **Django Admin:** `/admin/`
- **Dashboard Home:** `/` or `/dashboard/`

## Notes

- **Alpha@1** is recommended for development/testing with full upload/download capabilities
- **testuser** is a basic test account with view-only access
- Passwords are case-sensitive
- All accounts are stored in SQLite database (`db.sqlite3`)
