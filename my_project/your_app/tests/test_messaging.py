from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from your_app.models import Conversation, Message, Patient, Doctor

User = get_user_model()


class MessagingTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.patient_user = User.objects.create_user(username='mp', password='pass')
        self.doctor_user = User.objects.create_user(username='md', password='pass')
        try:
            self.patient_user.profile.role = 'patient'
            self.patient_user.profile.save()
            self.doctor_user.profile.role = 'doctor'
            self.doctor_user.profile.save()
        except Exception:
            pass
        self.doctor = Doctor.objects.create(user=self.doctor_user)
        self.patient = Patient.objects.create(user=self.patient_user)
        self.patient.assigned_doctors.add(self.doctor)

    def test_compose_creates_conversation_and_message(self):
        self.client.login(username='mp', password='pass')
        url = reverse('compose')
        data = {'recipient': str(self.doctor_user.pk), 'subject': 'Hello', 'body': 'Test body'}
        resp = self.client.post(url, data)
        self.assertIn(resp.status_code, (302, 200))
        conv = Conversation.objects.filter(participants=self.patient_user).filter(participants=self.doctor_user).first()
        self.assertIsNotNone(conv)
        self.assertTrue(conv.messages.exists())

    def test_reply_in_thread(self):
        # create initial conversation/message
        conv = Conversation.objects.create(subject='Thread')
        conv.participants.add(self.patient_user, self.doctor_user)
        msg = Message.objects.create(conversation=conv, sender=self.patient_user, recipient=self.doctor_user, subject='Hi', body='First')

        # doctor replies
        self.client.login(username='md', password='pass')
        url = reverse('message_detail', args=[msg.pk])
        resp = self.client.post(url, {'body': 'Reply body'})
        self.assertIn(resp.status_code, (302, 200))
        self.assertTrue(conv.messages.count() >= 2)

    def test_conversations_list(self):
        conv = Conversation.objects.create(subject='ListConv')
        conv.participants.add(self.patient_user, self.doctor_user)
        Message.objects.create(conversation=conv, sender=self.patient_user, recipient=self.doctor_user, subject='Hi', body='B')
        self.client.login(username='mp', password='pass')
        url = reverse('conversations')
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'ListConv')
