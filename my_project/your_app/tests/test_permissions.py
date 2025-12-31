from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model

from your_app.models import Patient, Doctor, Measurement

User = get_user_model()


class PermissionTests(TestCase):
    def setUp(self):
        # create users
        self.patient_user = User.objects.create_user(username='p1', password='pass')
        self.patient_user2 = User.objects.create_user(username='p2', password='pass')
        self.doctor_user = User.objects.create_user(username='d1', password='pass')

        # set roles if profile exists
        try:
            self.patient_user.profile.role = 'patient'
            self.patient_user.profile.save()
            self.patient_user2.profile.role = 'patient'
            self.patient_user2.profile.save()
            self.doctor_user.profile.role = 'doctor'
            self.doctor_user.profile.save()
        except Exception:
            pass

        # create doctor/patient records
        self.doctor = Doctor.objects.create(user=self.doctor_user)
        self.patient = Patient.objects.create(user=self.patient_user)
        self.patient2 = Patient.objects.create(user=self.patient_user2)

        # assign patient1 to doctor
        self.patient.assigned_doctors.add(self.doctor)

        self.client = Client()

    def test_patient_cannot_view_other_patient(self):
        # login as patient1
        self.client.login(username='p1', password='pass')
        url = reverse('patient_detail', args=[self.patient2.pk])
        resp = self.client.get(url)
        # should redirect to dashboard (302) or render with error
        self.assertIn(resp.status_code, (302, 200))
        if resp.status_code == 200:
            # if rendered, ensure not the patient2 page by checking content
            self.assertNotContains(resp, self.patient2.user.username)

    def test_doctor_can_create_measurement_for_assigned_patient(self):
        self.client.login(username='d1', password='pass')
        url = reverse('measurement_add')
        data = {
            'measurement_type': 'glucose_fasting',
            'value': '5.6',
            'unit': 'mmol/L',
            'patient': str(self.patient.pk),
            'measured_at': timezone.now().isoformat(),
        }
        resp = self.client.post(url, data)
        # after post, should redirect (302) to dashboard
        self.assertIn(resp.status_code, (302, 200))
        # measurement should exist for patient
        self.assertTrue(Measurement.objects.filter(patient=self.patient, value='5.60').exists())

    def test_doctor_cannot_create_measurement_for_unassigned_patient(self):
        self.client.login(username='d1', password='pass')
        url = reverse('measurement_add')
        data = {
            'measurement_type': 'glucose_fasting',
            'value': '7.0',
            'unit': 'mmol/L',
            'patient': str(self.patient2.pk),
            'measured_at': timezone.now().isoformat(),
        }
        resp = self.client.post(url, data)
        # should redirect back or give error (not create measurement)
        self.assertIn(resp.status_code, (302, 200))
        self.assertFalse(Measurement.objects.filter(patient=self.patient2, value='7.00').exists())
