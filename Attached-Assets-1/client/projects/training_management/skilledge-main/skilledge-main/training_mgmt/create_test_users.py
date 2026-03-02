#!/usr/bin/env python
"""
Simple script to create test users in the database
Run this with: python manage.py shell < create_test_users.py
Or on Windows: python manage.py shell
Then copy-paste the code
"""

from django.contrib.auth.models import User, Group

def create_users():
    print("=" * 60)
    print("Creating Test Users for Training Management System")
    print("=" * 60)
    
    # Create groups
    alpha_group, created = Group.objects.get_or_create(name='User Alpha')
    beta_group, created = Group.objects.get_or_create(name='User Beta')
    
    print("\n✓ Groups created/verified")
    
    # Test User 1: Admin
    admin_user, created = User.objects.get_or_create(
        username='admin',
        defaults={
            'email': 'admin@trainingmgmt.local',
            'is_staff': True,
            'is_superuser': True,
        }
    )
    admin_user.set_password('admin123')
    admin_user.save()
    print(f"✓ Admin user: admin / admin123")
    
    # Test User 2: Alpha (Upload/Download Access)
    alpha_user, created = User.objects.get_or_create(
        username='Alpha@1',
        defaults={
            'email': 'alpha@trainingmgmt.local',
            'first_name': 'User',
            'last_name': 'Alpha',
            'is_staff': True,
        }
    )
    alpha_user.set_password('Alpha@123')
    alpha_user.save()
    alpha_user.groups.clear()
    alpha_user.groups.add(alpha_group)
    print(f"✓ Alpha user: Alpha@1 / Alpha@123 (Upload/Download Access)")
    
    # Test User 3: Beta (View Only)
    beta_user, created = User.objects.get_or_create(
        username='Beta@1',
        defaults={
            'email': 'beta@trainingmgmt.local',
            'first_name': 'User',
            'last_name': 'Beta',
            'is_staff': False,
        }
    )
    beta_user.set_password('Beta@123')
    beta_user.save()
    beta_user.groups.clear()
    beta_user.groups.add(beta_group)
    print(f"✓ Beta user: Beta@1 / Beta@123 (View Only Access)")
    
    # Test User 4: Regular User
    regular_user, created = User.objects.get_or_create(
        username='testuser',
        defaults={
            'email': 'testuser@trainingmgmt.local',
            'first_name': 'Test',
            'last_name': 'User',
            'is_staff': False,
        }
    )
    regular_user.set_password('testuser123')
    regular_user.save()
    regular_user.groups.clear()
    regular_user.groups.add(beta_group)
    print(f"✓ Test user: testuser / testuser123 (View Only Access)")
    
    print("\n" + "=" * 60)
    print("All test users created successfully!")
    print("=" * 60)
    print("\nYou can now login with any of these credentials:")
    print("  Admin:  admin / admin123")
    print("  Alpha:  Alpha@1 / Alpha@123")
    print("  Beta:   Beta@1 / Beta@123")
    print("  Test:   testuser / testuser123")
    print("\n" + "=" * 60)

if __name__ == '__main__':
    create_users()
