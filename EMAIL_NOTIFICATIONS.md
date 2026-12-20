# Email notifications

By default, Django prints messages to the server terminal. No email is delivered externally.

Registration sends a welcome message to the patient or doctor. A new appointment request sends a confirmation to the patient and a notification to the doctor. Messages are sent after the database transaction commits. Booking messages omit the medical reason.

The default sender is `astrahac0@gmail.com`. When `HOSPITAL_EMAIL_PASSWORD` is present in the server environment, Django selects Gmail SMTP automatically. Without it, messages remain in the terminal.

The following environment variables can override the defaults.

- `HOSPITAL_EMAIL_BACKEND` — `django.core.mail.backends.smtp.EmailBackend`
- `HOSPITAL_EMAIL_HOST` — your provider's SMTP host
- `HOSPITAL_EMAIL_PORT` — your provider's port, default 587
- `HOSPITAL_EMAIL_USERNAME` and `HOSPITAL_EMAIL_PASSWORD` — provider credentials
- `HOSPITAL_EMAIL_TLS` — `true` for a provider using TLS on the configured port
- `HOSPITAL_FROM_EMAIL` — a sender address accepted by your provider

Keep credentials outside the repository. Restart the server after changing environment variables.
