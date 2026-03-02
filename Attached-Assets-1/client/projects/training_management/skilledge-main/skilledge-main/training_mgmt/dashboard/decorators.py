from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from functools import wraps
from .auth_views import get_user_role, can_upload_download, can_edit_delete, can_view_only

def role_required(allowed_roles):
    """
    Decorator to check if user has required role(s)
    Usage: @role_required(['admin', 'alpha'])
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('dashboard:login')
            
            user_role = get_user_role(request.user)
            
            if user_role in allowed_roles:
                return view_func(request, *args, **kwargs)
            else:
                messages.error(request, f'You do not have permission to access this page. Required roles: {", ".join(allowed_roles)}')
                return redirect('dashboard:dashboard-home')
        
        return _wrapped_view
    return decorator

def upload_download_required(view_func):
    """
    Decorator to check if user can upload/download documents
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('dashboard:login')
        
        if can_upload_download(request.user):
            return view_func(request, *args, **kwargs)
        else:
            messages.error(request, 'You do not have permission to upload or download documents.')
            return redirect('dashboard:dashboard-home')
    
    return _wrapped_view

def edit_delete_required(view_func):
    """
    Decorator to check if user can edit/delete content
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('dashboard:login')
        
        if can_edit_delete(request.user):
            return view_func(request, *args, **kwargs)
        else:
            messages.error(request, 'You do not have permission to edit or delete content.')
            return redirect('dashboard:dashboard-home')
    
    return _wrapped_view

def view_only_required(view_func):
    """
    Decorator to check if user has view-only access
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('dashboard:login')
        
        if can_view_only(request.user):
            return view_func(request, *args, **kwargs)
        else:
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('dashboard:dashboard-home')
    
    return _wrapped_view

def admin_required(view_func):
    """
    Decorator to check if user is admin (superuser or staff)
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('dashboard:login')
        
        if request.user.is_superuser or request.user.is_staff:
            return view_func(request, *args, **kwargs)
        else:
            messages.error(request, 'You do not have admin privileges.')
            return redirect('dashboard:dashboard-home')
    
    return _wrapped_view

def alpha_required(view_func):
    """
    Decorator to check if user is User Alpha
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('dashboard:login')
        
        if request.user.groups.filter(name='User Alpha').exists() or request.user.is_staff:
            return view_func(request, *args, **kwargs)
        else:
            messages.error(request, 'You do not have User Alpha privileges.')
            return redirect('dashboard:dashboard-home')
    
    return _wrapped_view

def beta_required(view_func):
    """
    Decorator to check if user is User Beta
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('dashboard:login')
        
        if request.user.groups.filter(name='User Beta').exists():
            return view_func(request, *args, **kwargs)
        else:
            messages.error(request, 'You do not have User Beta privileges.')
            return redirect('dashboard:dashboard-home')
    
    return _wrapped_view 