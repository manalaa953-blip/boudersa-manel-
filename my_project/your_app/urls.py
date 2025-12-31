from django.urls import path
from . import views

urlpatterns = [
	path('', views.dashboard, name='dashboard'),
	path('modern/', views.modern_dashboard, name='modern_dashboard'),
	path('api/measurements/add/', views.add_measurement_api, name='add_measurement'),
	path('measurements/add/', views.measurement_create, name='measurement_add'),
	path('patients/', views.patient_list, name='patient_list'),
	path('patients/create/', views.patient_create, name='patient_create'),
	path('patients/<int:pk>/', views.patient_detail, name='patient_detail'),
	path('patients/<int:pk>/edit/', views.patient_edit, name='patient_edit'),
	path('patients/<int:pk>/delete/', views.patient_delete, name='patient_delete'),
	path('register/', views.register_patient, name='register'),
	# doctors
	path('doctors/', views.doctor_list, name='doctor_list'),
	path('doctors/create/', views.doctor_create, name='doctor_create'),
	path('doctors/<int:pk>/', views.doctor_detail, name='doctor_detail'),
	# messaging - keep compatibility endpoints required by tests
	path('messages/', views.inbox, name='inbox'),
	path('messages/compose/', views.compose, name='compose'),
	path('messages/<int:pk>/', views.message_detail, name='message_detail'),
	path('conversations/', views.conversations, name='conversations'),
	# food tips (replacing messaging in the UI)
	path('foodtips/', views.foodtips_list, name='foodtips'),
	path('foodtips/create/', views.foodtip_create, name='foodtip_create'),
	path('foodtips/<int:pk>/edit/', views.foodtip_edit, name='tip_edit'),
	path('foodtips/<int:pk>/', views.foodtip_detail, name='tip_detail'),
	path('foodtips/pending/', views.foodtips_pending, name='foodtips_pending'),
	path('foodtips/<int:pk>/toggle/', views.foodtip_toggle_publish, name='foodtip_toggle'),
]
