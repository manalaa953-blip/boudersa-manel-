from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


# User profile to hold role and basic contact info
class Profile(models.Model):
	ROLE_CHOICES = (
		("patient", "Patient"),
		("doctor", "Doctor"),
		("admin", "Admin"),
	)
	user = models.OneToOneField(User, on_delete=models.CASCADE)
	role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="patient")
	phone = models.CharField(max_length=20, blank=True)
	birth_date = models.DateField(null=True, blank=True)
	address = models.TextField(blank=True)

	def __str__(self):
		return f"{self.user.username} ({self.get_role_display()})"


# Signals: create Profile automatically when a User is created
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
	if created:
		Profile.objects.create(user=instance)
	else:
		instance.profile.save()


class Doctor(models.Model):
	user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="doctor_profile")
	specialization = models.CharField(max_length=128, blank=True, verbose_name="Spécialisation")
	license_number = models.CharField(max_length=128, blank=True, verbose_name="Numéro de licence")
	phone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
	workplace = models.CharField(max_length=200, blank=True, verbose_name="Lieu de travail")

	class Meta:
		verbose_name = "Médecin"
		verbose_name_plural = "Médecins"

	def __str__(self):
		name = self.user.get_full_name() or self.user.username
		return f"Dr. {name}"


class Patient(models.Model):
	user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="patient_profile")
	medical_id = models.CharField(max_length=64, blank=True)
	assigned_doctors = models.ManyToManyField(Doctor, blank=True, related_name="patients")
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return self.user.get_full_name() or self.user.username


class Measurement(models.Model):
	TYPE_CHOICES = (
		("glucose_fasting", "Glucose (fasting)"),
		("glucose_postprandial", "Glucose (postprandial)"),
		("a1c", "HbA1c"),
		("weight", "Weight"),
		("bp", "Blood Pressure"),
		("other", "Other"),
	)
	patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name="measurements")
	recorded_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
	measurement_type = models.CharField(max_length=32, choices=TYPE_CHOICES)
	value = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
	unit = models.CharField(max_length=20, blank=True)
	systolic = models.PositiveIntegerField(null=True, blank=True)
	diastolic = models.PositiveIntegerField(null=True, blank=True)
	notes = models.TextField(blank=True)
	measured_at = models.DateTimeField(default=timezone.now)

	class Meta:
		ordering = ["-measured_at"]
		verbose_name = "Mesure médicale"
		verbose_name_plural = "Mesures médicales"

	def __str__(self):
		if self.measurement_type == "bp":
			return f"{self.patient} Tension {self.systolic}/{self.diastolic} le {self.measured_at:%Y-%m-%d %H:%M}"
		return f"{self.patient} {self.get_measurement_type_display()} {self.value or ''}{self.unit or ''} le {self.measured_at:%Y-%m-%d %H:%M}"


class FoodTip(models.Model):
	CATEGORY_CHOICES = (
		("general", "نصائح عامة"),
		("diabetes", "السكري"),
		("heart", "القلب"),
		("weight", "الوزن"),
		("nutrition", "التغذية"),
		("exercise", "الرياضة"),
	)
	DIFFICULTY_CHOICES = (
		("easy", "سهل"),
		("medium", "متوسط"),
		("hard", "صعب"),
	)
	
	title = models.CharField(max_length=200, verbose_name="العنوان")
	content = models.TextField(verbose_name="المحتوى")
	category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="general", verbose_name="الفئة")
	difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default="easy", verbose_name="مستوى الصعوبة")
	author = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="المؤلف")
	image = models.URLField(null=True, blank=True, verbose_name="رابط الصورة")
	image_file = models.FileField(upload_to='foodtips/', null=True, blank=True, verbose_name="الصورة")
	created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")
	updated_at = models.DateTimeField(auto_now=True, verbose_name="تاريخ التحديث")
	published = models.BooleanField(default=True, verbose_name="منشور")
	likes = models.PositiveIntegerField(default=0, verbose_name="الإعجابات")
	views = models.PositiveIntegerField(default=0, verbose_name="المشاهدات")

	class Meta:
		verbose_name = "نصيحة غذائية"
		verbose_name_plural = "نصائح غذائية"
		ordering = ["-created_at"]

	def __str__(self):
		return self.title


class Conversation(models.Model):
	subject = models.CharField(max_length=200, blank=True)
	participants = models.ManyToManyField(User, related_name='conversations')
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return self.subject or f"Conversation {self.pk}"


class Message(models.Model):
	conversation = models.ForeignKey(Conversation, null=True, blank=True, on_delete=models.CASCADE, related_name='messages')
	sender = models.ForeignKey(User, related_name="sent_messages", on_delete=models.CASCADE)
	recipient = models.ForeignKey(User, related_name="received_messages", on_delete=models.CASCADE)
	subject = models.CharField(max_length=200, blank=True)
	body = models.TextField()
	sent_at = models.DateTimeField(auto_now_add=True)
	read = models.BooleanField(default=False)

	class Meta:
		ordering = ["-sent_at"]

	def __str__(self):
		return f"Msg from {self.sender} to {self.recipient} at {self.sent_at}"
