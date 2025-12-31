"""
Simple smoke test script for the Django project.
Creates test users, links them as patient/doctor, creates a measurement and a message.
Run with the project's virtualenv active:

& 'c:\\Users\\micro\\projet\\myenv\\Scripts\\Activate.ps1'; python c:\\Users\\micro\\projet\\my_project\\scripts\\smoke_test.py

This script is idempotent for repeated runs (it uses get_or_create).
"""
import os
import django
import sys
from datetime import timedelta
from django.utils import timezone

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'my_project.settings')

# Ensure project directory is on sys.path so the settings module can be imported
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

django.setup()

from django.contrib.auth import get_user_model
from your_app.models import Patient, Doctor, Measurement, Conversation, Message

User = get_user_model()

print('Starting smoke test')

# Create users
admin_user, _ = User.objects.get_or_create(username='admin_test', defaults={'email':'admin@example.com', 'is_staff':True, 'is_superuser':True})
patient_user, _ = User.objects.get_or_create(username='patient_test', defaults={'email':'patient@example.com'})
doctor_user, _ = User.objects.get_or_create(username='doctor_test', defaults={'email':'doctor@example.com'})

# Ensure profiles roles (if Profile exists)
try:
    if hasattr(patient_user, 'profile'):
        patient_user.profile.role = 'patient'
        patient_user.profile.save()
    if hasattr(doctor_user, 'profile'):
        doctor_user.profile.role = 'doctor'
        doctor_user.profile.save()
    if hasattr(admin_user, 'profile'):
        admin_user.profile.role = 'admin'
        admin_user.profile.save()
except Exception as e:
    print('Profile adjustment skipped:', e)

# Create Doctor and Patient records
doctor_obj, _ = Doctor.objects.get_or_create(user=doctor_user)
patient_obj, _ = Patient.objects.get_or_create(user=patient_user)

# Link patient <-> doctor
patient_obj.assigned_doctors.add(doctor_obj)

# Add a measurement (use timezone-aware now)
m, created = Measurement.objects.get_or_create(
    patient=patient_obj,
    measurement_type='glucose_fasting',
    measured_at=timezone.now(),
    defaults={'value': 6.5, 'unit':'mmol/L', 'recorded_by': patient_user}
)

# Create conversation and message
conv, _ = Conversation.objects.get_or_create(subject='Test conversation')
conv.participants.add(patient_user, doctor_user)
msg, _ = Message.objects.get_or_create(conversation=conv, sender=patient_user, recipient=doctor_user, subject='Hello', body='This is a test message')

print('Done:')
print(' Users:', User.objects.filter(username__in=['admin_test','patient_test','doctor_test']).count())
print(' Patient has doctors:', patient_obj.assigned_doctors.count())
print(' Measurement exists:', Measurement.objects.filter(patient=patient_obj).count())
print(' Conversation messages:', conv.messages.count())
print('Smoke test finished')
