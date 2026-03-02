from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import Group
from .forms import CustomAuthenticationForm, CustomUserCreationForm
from django.contrib.auth.forms import UserCreationForm

def custom_login(request):
    """Custom login view with user type selection"""
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user_type = form.cleaned_data.get('user_type')
            
            # Authenticate user
            user = authenticate(username=username, password=password)
            
            if user is not None:
                # Check if user type matches the selected type
                if user_type == 'admin':
                    # Admin should be superuser or staff
                    if user.is_superuser or user.is_staff:
                        login(request, user)
                        return redirect('dashboard:dashboard-home')
                    else:
                        messages.error(request, 'This account does not have admin privileges.')
                        return render(request, 'registration/login.html', {'form': form})
                
                elif user_type == 'alpha':
                    # User Alpha should be in User Alpha group or be staff
                    if user.groups.filter(name='User Alpha').exists() or user.is_staff:
                        login(request, user)
                        return redirect('dashboard:dashboard-home')
                    else:
                        messages.error(request, 'This account does not have User Alpha privileges.')
                        return render(request, 'registration/login.html', {'form': form})
                
                elif user_type == 'beta':
                    # User Beta should be in User Beta group
                    if user.groups.filter(name='User Beta').exists():
                        login(request, user)
                        return redirect('dashboard:dashboard-home')
                    else:
                        messages.error(request, 'This account does not have User Beta privileges.')
                        return render(request, 'registration/login.html', {'form': form})
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = CustomAuthenticationForm()
    
    return render(request, 'registration/login.html', {'form': form})

def custom_register(request):
    """Custom registration view with user type selection"""
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user_type = form.cleaned_data.get('user_type')
            
            # Set user permissions based on type
            if user_type == 'alpha':
                user.is_staff = True  # Give staff access for document operations
                user.save()
                alpha_group, created = Group.objects.get_or_create(name='User Alpha')
                user.groups.add(alpha_group)
                messages.success(request, 'User Alpha account created successfully!')
            elif user_type == 'beta':
                user.is_staff = False  # No staff access - view only
                user.save()
                beta_group, created = Group.objects.get_or_create(name='User Beta')
                user.groups.add(beta_group)
                messages.success(request, 'User Beta account created successfully!')
            
            return redirect('dashboard:login')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'registration/register.html', {'form': form})

def get_user_role(user):
    """Helper function to get user role"""
    if user.is_superuser:
        return 'admin'
    elif user.groups.filter(name='User Alpha').exists() or user.is_staff:
        return 'alpha'
    elif user.groups.filter(name='User Beta').exists():
        return 'beta'
    else:
        return 'unknown'

def can_upload_download(user):
    """Check if user can upload/download documents"""
    return user.is_superuser or user.is_staff or user.groups.filter(name='User Alpha').exists()

def can_edit_delete(user):
    """Check if user can edit/delete content"""
    return user.is_superuser or user.is_staff

def can_view_only(user):
    """Check if user has view-only access"""
    return user.groups.filter(name='User Beta').exists() 

