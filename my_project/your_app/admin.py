from django.contrib import admin
from . import models


@admin.register(models.Profile)
class ProfileAdmin(admin.ModelAdmin):
	list_display = ("user", "role", "phone")
	search_fields = ("user__username", "user__first_name", "user__last_name", "phone")


@admin.register(models.Doctor)
class DoctorAdmin(admin.ModelAdmin):
	list_display = ("user", "specialization", "license_number")
	search_fields = ("user__username", "specialization")


@admin.register(models.Patient)
class PatientAdmin(admin.ModelAdmin):
	list_display = ("user", "medical_id", "created_at")
	search_fields = ("user__username", "medical_id", "user__first_name", "user__last_name")


@admin.register(models.Measurement)
class MeasurementAdmin(admin.ModelAdmin):
	list_display = ("patient", "measurement_type", "value", "systolic", "diastolic", "measured_at")
	list_filter = ("measurement_type",)
	search_fields = ("patient__user__username",)


@admin.register(models.FoodTip)
class FoodTipAdmin(admin.ModelAdmin):
	list_display = ("title", "author", "published", "created_at")
	search_fields = ("title", "content")


@admin.register(models.Message)
class MessageAdmin(admin.ModelAdmin):
	list_display = ("sender", "recipient", "sent_at", "read", 'conversation')
	search_fields = ("sender__username", "recipient__username", "subject")


@admin.register(models.Conversation)
class ConversationAdmin(admin.ModelAdmin):
	list_display = ('subject', 'created_at')
	filter_horizontal = ('participants',)
