from django import forms
from django.core.exceptions import ValidationError
from .models import Measurement, Message, Patient, FoodTip


class MeasurementForm(forms.ModelForm):
	patient = forms.ModelChoiceField(queryset=Patient.objects.all(), required=False, label='Patient')

	class Meta:
		model = Measurement
		fields = ['patient', 'measurement_type', 'value', 'unit', 'systolic', 'diastolic', 'notes', 'measured_at']
		labels = {
			'measurement_type': 'Type de mesure',
			'value': 'Valeur',
			'unit': 'Unité',
			'systolic': 'Pression systélique',
			'diastolic': 'Pression diastélique',
			'notes': 'Remarques',
			'measured_at': 'Date de la mesure',
		}
		widgets = {
			'measured_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
		}

	def clean(self):
		cleaned_data = super().clean()
		measurement_type = cleaned_data.get('measurement_type')
		value = cleaned_data.get('value')
		systolic = cleaned_data.get('systolic')
		diastolic = cleaned_data.get('diastolic')

		if measurement_type == 'bp':
			if not (systolic or diastolic):
				raise ValidationError('Veuillez entrer les valeurs de tension artérielle')
		else:
			if not value:
				raise ValidationError('Veuillez entrer la valeur de la mesure')

		return cleaned_data


class MessageForm(forms.ModelForm):
	class Meta:
		model = Message
		fields = ['recipient', 'subject', 'body']
		labels = {
			'recipient': 'Destinataire',
			'subject': 'Sujet',
			'body': 'Message',
		}


class ReplyForm(forms.ModelForm):
	class Meta:
		model = Message
		fields = ['body']
		labels = {'body': 'Réponse'}
		widgets = {'body': forms.Textarea(attrs={'rows': 3})}


class FoodTipForm(forms.ModelForm):
	class Meta:
		model = FoodTip
		fields = ['title', 'content', 'category', 'difficulty', 'image', 'image_file', 'published']
		labels = {
			'title': 'Titre',
			'content': 'Contenu',
			'category': 'Catégorie',
			'difficulty': 'Niveau de difficulté',
			'image': "Lien de l'image (optionnel)",
			'image_file': 'Télécharger une image (optionnel)',
			'published': 'Publier immédiatement',
		}
		widgets = {
			'content': forms.Textarea(attrs={'rows': 5}),
			'category': forms.Select(attrs={'class': 'form-select'}),
			'difficulty': forms.Select(attrs={'class': 'form-select'}),
		}

from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class PatientRegistrationForm(UserCreationForm):
	medical_id = forms.CharField(max_length=64, required=False, label='Numéro de dossier médical')
	first_name = forms.CharField(max_length=150, required=True, label='Prénom')
	last_name = forms.CharField(max_length=150, required=True, label='Nom')
	email = forms.EmailField(required=True, label='Email')

	class Meta:
		model = User
		fields = ('username', 'first_name', 'last_name', 'email')
		labels = {
			'username': 'Nom d\'utilisateur',
			'password1': 'Mot de passe',
			'password2': 'Confirmation du mot de passe',
		}

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.fields['username'].help_text = 'Requis. 150 caractères maximum. Lettres, chiffres et caractères @ . + - _ uniquement.'
		self.fields['password1'].help_text = 'Un mot de passe fort contenant des lettres, des chiffres et des caractères spéciaux.'
		self.fields['password2'].help_text = 'Entrez le même mot de passe pour confirmation.'


class DoctorRegistrationForm(UserCreationForm):
	specialization = forms.CharField(max_length=128, required=False, label='Spécialisation')
	license_number = forms.CharField(max_length=128, required=False, label='Numéro de licence')
	phone = forms.CharField(max_length=20, required=False, label='Téléphone')
	workplace = forms.CharField(max_length=200, required=False, label='Lieu de travail')
	first_name = forms.CharField(max_length=150, required=True, label='Prénom')
	last_name = forms.CharField(max_length=150, required=True, label='Nom')
	email = forms.EmailField(required=True, label='Email')

	class Meta:
		model = User
		fields = ('username', 'first_name', 'last_name', 'email')
		labels = {
			'username': 'Nom d\'utilisateur',
			'password1': 'Mot de passe',
			'password2': 'Confirmation du mot de passe',
		}

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.fields['username'].help_text = 'Requis. 150 caractères maximum. Lettres, chiffres et caractères @ . + - _ uniquement.'
		self.fields['password1'].help_text = 'Un mot de passe fort contenant des lettres, des chiffres et des caractères spéciaux.'
		self.fields['password2'].help_text = 'Entrez le même mot de passe pour confirmation.'

