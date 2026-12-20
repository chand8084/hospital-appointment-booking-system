from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone
import re

from .models import Availability, Doctor


class PhoneField(forms.CharField):
    def __init__(self, **kwargs):
        super().__init__(max_length=30, widget=forms.TextInput(attrs={
            'type': 'tel', 'autocomplete': 'tel', 'data-phone': 'true'
        }), **kwargs)

    def clean(self, value):
        value = super().clean(value)
        if not re.fullmatch(r'\+?[0-9 ()-]+', value):
            raise forms.ValidationError('Enter a phone number using digits and an optional leading +.')
        digits = re.sub(r'[^0-9]', '', value)
        if not 7 <= len(digits) <= 15:
            raise forms.ValidationError('Enter a phone number with 7 to 15 digits.')
        return ('+' if value.startswith('+') else '') + digits


class PatientRegistrationForm(UserCreationForm):
    email = forms.EmailField()
    phone = PhoneField()
    age = forms.IntegerField(min_value=0, max_value=120)
    gender = forms.ChoiceField(choices=[('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')])
    address = forms.CharField(widget=forms.Textarea)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'password1', 'password2')


class DoctorRegistrationForm(UserCreationForm):
    name = forms.CharField(max_length=100)
    email = forms.EmailField()
    phone = PhoneField()
    specialization = forms.CharField(max_length=100)
    qualification = forms.CharField(max_length=100)
    experience = forms.IntegerField(min_value=0)
    description = forms.CharField(widget=forms.Textarea, required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email']
        if Doctor.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('A doctor with this email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            Doctor.objects.create(user=user, **{
                field: self.cleaned_data[field]
                for field in ('name', 'email', 'phone', 'specialization',
                              'qualification', 'experience', 'description')
            })
        return user


class AvailabilityForm(forms.ModelForm):
    class Meta:
        model = Availability
        fields = ('date', 'start_time', 'end_time', 'is_available')
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
        }

    def clean(self):
        cleaned = super().clean()
        date = cleaned.get('date')
        start = cleaned.get('start_time')
        end = cleaned.get('end_time')
        if date and date < timezone.localdate():
            self.add_error('date', 'Choose today or a future date.')
        if start and end and start >= end:
            self.add_error('end_time', 'End time must be after start time.')
        if (date and start and end and start < end and cleaned.get('is_available')
                and self.instance.doctor_id):
            overlapping = Availability.objects.filter(
                doctor_id=self.instance.doctor_id, date=date, is_available=True,
                start_time__lt=end, end_time__gt=start
            ).exclude(pk=self.instance.pk)
            if overlapping.exists():
                self.add_error('start_time', 'This period overlaps another available period.')
        return cleaned


class BookingForm(forms.Form):
    appointment_date = forms.DateField()
    appointment_time = forms.TimeField()
    reason = forms.CharField(widget=forms.Textarea)

    def clean(self):
        cleaned = super().clean()
        date = cleaned.get('appointment_date')
        time = cleaned.get('appointment_time')
        now = timezone.localtime()
        if date and time and (date, time) <= (now.date(), now.time()):
            raise forms.ValidationError('Choose a future appointment time.')
        return cleaned
