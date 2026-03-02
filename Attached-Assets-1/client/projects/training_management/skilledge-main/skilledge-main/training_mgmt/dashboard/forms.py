from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from .models import MORUpload

class ExcelUploadForm(forms.Form):
    file = forms.FileField(label='Select an Excel file (.xlsx)', allow_empty_file=False)

class MORUploadForm(forms.ModelForm):
    mor_file = forms.FileField(
        label='MOR Excel File',
        help_text='Upload the monthly MOR Excel file',
        widget=forms.FileInput(attrs={'accept': '.xlsx,.xls'})
    )
    
    class Meta:
        model = MORUpload
        fields = ['month', 'mor_file']
        widgets = {
            'month': forms.DateInput(attrs={'type': 'month'})
        }
    
    def clean_mor_file(self):
        file = self.cleaned_data.get('mor_file')
        if file:
            if not file.name.endswith(('.xlsx', '.xls')):
                raise forms.ValidationError('Only Excel files are allowed.')
        return file

class CustomAuthenticationForm(AuthenticationForm):
    """Custom authentication form with user type selection"""
    
    USER_TYPE_CHOICES = [
        ('admin', 'Admin (Full Access)'),
        ('alpha', 'User Alpha (Upload/Download Access)'),
        ('beta', 'User Beta (View Only Access)'),
    ]
    
    user_type = forms.ChoiceField(
        choices=USER_TYPE_CHOICES,
        label='Select User Type',
        widget=forms.Select(attrs={
            'class': 'form-control',
            'style': 'padding: 0.7rem; margin-bottom: 1rem; border: 1px solid #cfd8dc; border-radius: 5px; font-size: 1rem;'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize the username and password fields
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'style': 'padding: 0.7rem; margin-bottom: 1rem; border: 1px solid #cfd8dc; border-radius: 5px; font-size: 1rem;',
            'placeholder': 'Enter username'
        })
        self.fields['password'].widget.attrs.update({
            'class': 'form-control',
            'style': 'padding: 0.7rem; margin-bottom: 1rem; border: 1px solid #cfd8dc; border-radius: 5px; font-size: 1rem;',
            'placeholder': 'Enter password'
        })
        self.fields['user_type'].widget.attrs.update({
            'class': 'form-control',
            'style': 'padding: 0.7rem; margin-bottom: 1rem; border: 1px solid #cfd8dc; border-radius: 5px; font-size: 1rem;'
        })

class CustomUserCreationForm(UserCreationForm):
    """Custom user creation form with user type selection"""
    
    USER_TYPE_CHOICES = [
        ('alpha', 'User Alpha (Upload/Download Access)'),
        ('beta', 'User Beta (View Only Access)'),
    ]
    
    user_type = forms.ChoiceField(
        choices=USER_TYPE_CHOICES,
        label='Select User Type',
        widget=forms.Select(attrs={
            'class': 'form-control',
            'style': 'padding: 0.7rem; margin-bottom: 1rem; border: 1px solid #cfd8dc; border-radius: 5px; font-size: 1rem;'
        })
    )
    
    class Meta:
        model = User
        fields = ('username', 'password1', 'password2', 'user_type')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize field styling
        for field_name in ['username', 'password1', 'password2']:
            self.fields[field_name].widget.attrs.update({
                'class': 'form-control',
                'style': 'padding: 0.7rem; margin-bottom: 1rem; border: 1px solid #cfd8dc; border-radius: 5px; font-size: 1rem;'
            }) 