from django.shortcuts import render, redirect,get_object_or_404
from django.contrib.auth import authenticate
from django.contrib.auth import login, logout
from django.contrib import messages
from django.db import transaction
from .notifications import send_welcome_email, send_booking_emails
from .forms import PatientRegistrationForm, DoctorRegistrationForm, AvailabilityForm, BookingForm
from .models import Doctor
from .models import Patient
from .models import Appointment
from .models import Availability

def home_view(request):
    return render(request,'appointments/home.html')


def register_doctor(request):
    form = DoctorRegistrationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = form.save()
            send_welcome_email(user, 'doctor')
        messages.success(request, 'Doctor registration successful.')
        return redirect('doctor_login')
    return render(request, 'appointments/doctor_register.html', {'form': form})

def register_user(request):
    form = PatientRegistrationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = form.save()
            Patient.objects.create(user=user, **{
                field: form.cleaned_data[field]
                for field in ('phone', 'age', 'gender', 'address')
            })
            send_welcome_email(user, 'patient')
        messages.success(request, 'Registration successful.')
        return redirect('login')
    return render(request, 'appointments/register.html', {'form': form})


def login_user(request):
    if request.method=='POST':
        username=request.POST.get('username')
        password=request.POST.get('password')

        user=authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request,user)
            return redirect('doctor_dashboard' if hasattr(user, 'doctor') else 'dashboard')
        else:
            messages.error(
                request,
                'invalid username or passwords.'
            )

    return render(
        request,'appointments/login.html'
    )


def logout_user(request):
    logout(request)
    return redirect('home')

def dashboard(request):
    if not request.user.is_authenticated:
        return redirect('login')

    patient = get_object_or_404(
        Patient,
        user=request.user
    )

    appointments = Appointment.objects.filter(
        patient=patient
    ).order_by(
        'appointment_date',
        'appointment_time'
    )

    upcoming_appointments = appointments.filter(
        status__in=['Pending', 'Approved']
    )

    approved_appointments = appointments.filter(
        status='Approved'
    ).count()

    pending_appointments = appointments.filter(
        status='Pending'
    ).count()

    completed_appointments = appointments.filter(
        status='Completed'
    ).count()

    return render(
        request,
        'appointments/dashboard.html',
        {
            'patient': patient,
            'appointments': appointments,
            'upcoming_appointments': upcoming_appointments,
            'approved_appointments': approved_appointments,
            'pending_appointments': pending_appointments,
            'completed_appointments': completed_appointments
        }
    )

def doctors(request):
    # display all doctors
    doctor_list=Doctor.objects.all()
    return render(request,'appointments/doctors.html',{'doctors':doctor_list})


def doctor_detail(request,doctor_id):
    # get doc
    doctor=get_object_or_404(Doctor,id=doctor_id)
    return render(request,'appointments/doctor_details.html',{'doctor':doctor})

def book_appointment(request,doctor_id):
    # user is logged in
    if not request.user.is_authenticated:
        return redirect('login')

    doctor=get_object_or_404(Doctor,id=doctor_id)
    patient=get_object_or_404(Patient,user=request.user)

    availabilities = Availability.objects.filter(
        doctor=doctor,
        is_available=True
    ).order_by('date','start_time')

    if request.method=='POST':
        form = BookingForm(request.POST)
        if not form.is_valid():
            return render(request, 'appointments/book_appointment.html', {
                'doctor': doctor, 'availabilities': availabilities, 'form': form
            })
        appointment_date = form.cleaned_data['appointment_date']
        appointment_time = form.cleaned_data['appointment_time']
        reason = form.cleaned_data['reason']

        available = Availability.objects.filter(
            doctor=doctor,
            date=appointment_date,
            start_time__lte=appointment_time,
            end_time__gt=appointment_time,
            is_available=True
        ).exists()

        if not available:
            form.add_error(None, 'Doctor is not available at this date and time.')
            return render(request, 'appointments/book_appointment.html', {
                'doctor': doctor, 'availabilities': availabilities, 'form': form
            })

        existing_appointment=Appointment.objects.filter(
            doctor=doctor,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            status__in=['Pending','Approved']
        ).exists()

        if existing_appointment:
            form.add_error(None, 'This time slot is already booked.')
            return render(request, 'appointments/book_appointment.html', {
                'doctor': doctor, 'availabilities': availabilities, 'form': form
            })

        if Appointment.objects.filter(
            patient=patient, appointment_date=appointment_date,
            appointment_time=appointment_time, status__in=['Pending', 'Approved']
        ).exists():
            form.add_error('appointment_time', 'You already have an appointment at this time.')
            return render(request, 'appointments/book_appointment.html', {
                'doctor': doctor, 'availabilities': availabilities, 'form': form
            })

        appointment = Appointment.objects.create(
            patient=patient,
            doctor=doctor,
            appointment_time=appointment_time,
            appointment_date=appointment_date,
            reason=reason,
            status='Pending'
        )
        send_booking_emails(appointment)
        messages.success(
            request,
            'Appointment booked successfully.'
        )

        return redirect('my_appointments')
    return render(request,'appointments/book_appointment.html',
                  {'doctor':doctor,'availabilities': availabilities, 'form': BookingForm()})

def my_appointments(request):
    if not request.user.is_authenticated:
        return redirect('login')

    patient=get_object_or_404(
        Patient,
        user=request.user
    )

    appointments=Appointment.objects.filter(
        patient=patient
    ).order_by('-appointment_date')
    return render(request,'appointments/my_appointment.html',{'appointments':appointments})

def profile(request):
    if not request.user.is_authenticated:
        return redirect('login')

    patient=get_object_or_404(
        Patient,
        user=request.user
    )
    return render(
        request,
        'appointments/profile.html',{'patient':patient}
    )

def doctor_login(request):
    if request.method=='POST':
        username=request.POST.get('username')
        password=request.POST.get('password')
        user=authenticate(
            request,
            username=username,
            password=password
        )
        if user is not None:
            if hasattr(user,'doctor'):
                login(request,user)
                return redirect('doctor_dashboard')
            else:
                messages.error(
                    request,
                    'This account is not registered as a doctor.'
                )
        else:
            messages.error(
                    request,
                    'Invalid username or password,'
            )
    return render(request,'appointments/doctor_login.html')


def doctor_dashboard(request):
    if not request.user.is_authenticated:
        return redirect('doctor_login')

    doctor = get_object_or_404(
        Doctor,
        user=request.user
    )

    appointments = Appointment.objects.filter(
        doctor=doctor
    ).order_by(
        'appointment_date',
        'appointment_time'
    )

    return render(
        request,
        'appointments/doctor_dashboard.html',
        {
            'doctor': doctor,
            'appointments': appointments
        }
    )

def approve_appointment(request,appointment_id):
    if not request.user.is_authenticated:
        return redirect('doctor_login')
    doctor=get_object_or_404(Doctor,user=request.user)

    appointment=get_object_or_404(
        Appointment,
        id=appointment_id,
        doctor=doctor
    )

    appointment.status='Approved'
    appointment.save()

    messages.success(request,'Appointment approved successfully.')
    return redirect('doctor_dashboard')

def reject_appointment(request,appointment_id):
    if not request.user.is_authenticated:
        return redirect('doctor_login')
    doctor=get_object_or_404(Doctor,user=request.user)
    appointment=get_object_or_404(
        Appointment,
        id=appointment_id,
        doctor=doctor
    )

    appointment.status='Rejected'
    appointment.save()

    messages.success(request,'Appointment rejected.')
    return redirect('doctor_dashboard')

def complete_appointment(request, appointment_id):
    if not request.user.is_authenticated:
        return redirect('doctor_login')
    doctor = get_object_or_404(
        Doctor,
        user=request.user
    )
    appointment = get_object_or_404(
        Appointment,
        id=appointment_id,
        doctor=doctor
    )
    appointment.status = 'Completed'
    appointment.save()
    messages.success(
        request,
        'Appointment marked as completed.'
    )
    return redirect('doctor_dashboard')

def doctor_availability(request):
    if not request.user.is_authenticated:
        return redirect('doctor_login')

    doctor = get_object_or_404(
        Doctor,
        user=request.user
    )

    form = AvailabilityForm(request.POST if request.method == 'POST' else None,
                            instance=Availability(doctor=doctor),
                            initial={'is_available': True})
    if request.method == 'POST' and form.is_valid():
        availability = form.save(commit=False)
        availability.doctor = doctor
        availability.save()
        messages.success(request, 'Availability added successfully.')
        return redirect('doctor_availability')

    availabilities = Availability.objects.filter(
        doctor=doctor
    ).order_by(
        'date',
        'start_time'
    )

    return render(
        request,
        'appointments/doctor_availability.html',
        {
            'doctor': doctor,
            'availabilities': availabilities,
            'form': form
        }
    )


def edit_availability(request, availability_id):
    if not request.user.is_authenticated:
        return redirect('doctor_login')

    doctor = get_object_or_404(
        Doctor,
        user=request.user
    )

    availability = get_object_or_404(
        Availability,
        id=availability_id,
        doctor=doctor
    )

    form = AvailabilityForm(request.POST if request.method == 'POST' else None,
                            instance=availability)
    if request.method == 'POST' and form.is_valid():
        form.save()

        messages.success(
            request,
            'Availability updated successfully.'
        )

        return redirect('doctor_availability')

    return render(
        request,
        'appointments/edit_availability.html',
        {
            'availability': availability,
            'form': form
        }
    )


def delete_availability(request, availability_id):
    if not request.user.is_authenticated:
        return redirect('doctor_login')

    doctor = get_object_or_404(
        Doctor,
        user=request.user
    )

    availability = get_object_or_404(
        Availability,
        id=availability_id,
        doctor=doctor
    )

    availability.delete()

    messages.success(
        request,
        'Availability deleted successfully.'
    )

    return redirect('doctor_availability')
