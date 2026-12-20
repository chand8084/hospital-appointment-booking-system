import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction

logger = logging.getLogger(__name__)


def queue_email(subject, body, recipient):
    if not recipient:
        return

    def deliver():
        try:
            send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient])
        except Exception:
            logger.exception('Could not deliver appointment system email.')

    transaction.on_commit(deliver)


def send_welcome_email(user, role):
    queue_email(
        'Welcome to Hospital Appointment Booking',
        f'Hello {user.username},\n\n'
        f'Your {role} account has been registered successfully. '
        'You can now log in to the hospital appointment system.\n\n'
        'Thank you for joining us.',
        user.email,
    )


def send_booking_emails(appointment):
    date = appointment.appointment_date.strftime('%d %B %Y')
    time = appointment.appointment_time.strftime('%H:%M')
    queue_email(
        'Appointment request received',
        f'Hello {appointment.patient.user.username},\n\n'
        f'Your appointment request with {appointment.doctor.name} for {date} at {time} '
        'has been registered. Its status is Pending until the doctor reviews it.',
        appointment.patient.user.email,
    )
    queue_email(
        'New appointment request',
        f'Hello {appointment.doctor.name},\n\n'
        f'A new appointment request from {appointment.patient.user.username} '
        f'has been registered for {date} at {time}. Please review it in your dashboard.',
        appointment.doctor.email,
    )
