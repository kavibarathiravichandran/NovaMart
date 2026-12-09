from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Order


class RegisterForm(UserCreationForm):
    """User registration form capturing email and full name."""

    first_name = forms.CharField(max_length=80, required=True, label='First name')
    last_name = forms.CharField(max_length=80, required=True, label='Last name')
    email = forms.EmailField(required=True, label='Email address')

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-input')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class StyledAuthenticationForm(AuthenticationForm):
    """Login form with consistent CSS classes."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-input')


class CheckoutForm(forms.ModelForm):
    """Shipping and payment details collected during order placement."""

    class Meta:
        model = Order
        fields = (
            'full_name',
            'email',
            'phone',
            'address',
            'city',
            'postal_code',
            'country',
            'payment_method',
        )
        widgets = {
            'payment_method': forms.RadioSelect(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != 'payment_method':
                field.widget.attrs.setdefault('class', 'form-input')
