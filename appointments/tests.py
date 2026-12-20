from django.test import TestCase, override_settings
from django.core import mail
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from .models import Doctor, Patient, Availability, Appointment
from .forms import AvailabilityForm, BookingForm, PhoneField


@override_settings(MAILERS={'default': {'BACKEND': 'django.core.mail.backends.locmem.EmailBackend'}})
class AppointmentFlowTests(TestCase):
    def setUp(self):
        self.patient_user = User.objects.create_user(
            username='patient', email='patient@example.com', password='test-password'
        )
        self.patient = Patient.objects.create(
            user=self.patient_user, phone='123', age=30, gender='Other', address='Test address'
        )
        self.doctor_user = User.objects.create_user(username='doctor', password='test-password')
        self.doctor = Doctor.objects.create(
            user=self.doctor_user, name='Test Doctor', email='doctor@example.com',
            phone='456', specialization='General', qualification='MD', experience=5
        )
        self.date = timezone.localdate() + timedelta(days=2)
        Availability.objects.create(
            doctor=self.doctor, date=self.date, start_time='09:00', end_time='12:00'
        )

    def test_booking_and_approval(self):
        self.client.force_login(self.patient_user)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse('book_appointment', args=[self.doctor.pk]), {
                'appointment_date': self.date.isoformat(), 'appointment_time': '10:00', 'reason': 'Checkup'
            })
        self.assertRedirects(response, reverse('my_appointments'))
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[0].to, [self.patient_user.email])
        self.assertEqual(mail.outbox[-1].to, [self.doctor.email])
        appointment = Appointment.objects.get()
        self.assertEqual(appointment.status, 'Pending')
        self.client.force_login(self.doctor_user)
        response = self.client.get(reverse('approve_appointment', args=[appointment.pk]))
        self.assertRedirects(response, reverse('doctor_dashboard'))
        appointment.refresh_from_db()
        self.assertEqual(appointment.status, 'Approved')

    def test_duplicate_booking_is_rejected(self):
        Appointment.objects.create(patient=self.patient, doctor=self.doctor,
                                   appointment_date=self.date, appointment_time='10:00', reason='Checkup')
        self.client.force_login(self.patient_user)
        response = self.client.post(reverse('book_appointment', args=[self.doctor.pk]), {
            'appointment_date': self.date.isoformat(), 'appointment_time': '10:00', 'reason': 'Checkup'
        })
        self.assertContains(response, 'This time slot is already booked.')
        self.assertEqual(Appointment.objects.count(), 1)

    def test_invalid_availability_range(self):
        form = AvailabilityForm(data={'date': self.date.isoformat(), 'start_time': '12:00',
                                      'end_time': '09:00', 'is_available': 'on'})
        self.assertFalse(form.is_valid())
        self.assertIn('end_time', form.errors)

    def test_past_booking_is_rejected(self):
        form = BookingForm(data={'appointment_date': '2000-01-01',
                                 'appointment_time': '10:00', 'reason': 'Checkup'})
        self.assertFalse(form.is_valid())

    def test_doctor_login_redirect(self):
        response = self.client.post(reverse('login'), {'username': 'doctor', 'password': 'test-password'})
        self.assertRedirects(response, reverse('doctor_dashboard'))

    def test_doctor_registration(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse('doctor_register'), {
                'username': 'newdoctor', 'email': 'newdoctor@example.com',
                'password1': 'ExamplePass123!', 'password2': 'ExamplePass123!',
                'name': 'New Doctor', 'phone': '1234567890', 'specialization': 'General',
                'qualification': 'MD', 'experience': 4, 'description': ''
            })
        self.assertRedirects(response, reverse('doctor_login'))
        self.assertTrue(Doctor.objects.filter(user__username='newdoctor').exists())
        self.assertEqual(mail.outbox[0].to, ['newdoctor@example.com'])

    def test_patient_welcome_email(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse('register'), {
                'username': 'newpatient', 'email': 'newpatient@example.com',
                'password1': 'ExamplePass123!', 'password2': 'ExamplePass123!',
                'phone': '1234567890', 'age': 30, 'gender': 'Other', 'address': 'Test address'
            })
        self.assertRedirects(response, reverse('login'))
        self.assertEqual(mail.outbox[0].to, ['newpatient@example.com'])

    def test_registration_and_login_pages(self):
        for name in ('register', 'doctor_register', 'login', 'doctor_login', 'home'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_phone_normalization(self):
        field = PhoneField()
        self.assertEqual(field.clean('+91 98765 43210'), '+919876543210')
        for value in ('abc1234567', '123', '1234567890123456'):
            with self.assertRaises(ValidationError):
                field.clean(value)

    def test_availability_overlap_and_adjacent_periods(self):
        self.client.force_login(self.doctor_user)
        url = reverse('doctor_availability')
        response = self.client.post(url, {
            'date': self.date.isoformat(), 'start_time': '11:00',
            'end_time': '13:00', 'is_available': 'on'
        })
        self.assertContains(response, 'This period overlaps another available period.')
        response = self.client.post(url, {
            'date': self.date.isoformat(), 'start_time': '12:00',
            'end_time': '13:00', 'is_available': 'on'
        })
        self.assertRedirects(response, url)

    def test_patient_cannot_book_two_doctors_at_same_time(self):
        other = Doctor.objects.create(name='Other', email='other@example.com', phone='1234567',
                                      specialization='General', qualification='MD', experience=1)
        Availability.objects.create(doctor=other, date=self.date, start_time='09:00', end_time='12:00')
        Appointment.objects.create(patient=self.patient, doctor=self.doctor, appointment_date=self.date,
                                   appointment_time='10:00', reason='Checkup', status='Approved')
        self.client.force_login(self.patient_user)
        response = self.client.post(reverse('book_appointment', args=[other.pk]), {
            'appointment_date': self.date.isoformat(), 'appointment_time': '10:00', 'reason': 'Checkup'
        })
        self.assertContains(response, 'You already have an appointment at this time.')
        self.assertEqual(Appointment.objects.count(), 1)
