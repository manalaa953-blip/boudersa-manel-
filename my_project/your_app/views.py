from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Avg, Count
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
from datetime import datetime, timedelta
import json

from functools import wraps

from .models import (
    Profile,
    Patient,
    Doctor,
    Measurement,
    FoodTip,
    Message,
    Conversation,
)
from .forms import (
    MeasurementForm,
    MessageForm,
    PatientRegistrationForm,
    DoctorRegistrationForm,
    ReplyForm,
)

User = get_user_model()


@login_required
def dashboard(request):
    user = request.user
    context = {'user': user}
    
    # Vérifier l'existence du profile et en créer un si absent
    if not hasattr(user, 'profile'):
        # Si l'utilisateur est superuser sans profile, créer un profile de rôle admin
        if user.is_superuser:
            Profile.objects.get_or_create(user=user, defaults={'role': 'admin'})
        else:
            return redirect('login')
    
    role = user.profile.role
    
    # S'assurer que le superuser a le rôle admin
    if user.is_superuser and user.profile.role != 'admin':
        user.profile.role = 'admin'
        user.profile.save()
    
    # Statistiques communes
    today = timezone.now().date()
    past_7_days = timezone.now() - timedelta(days=7)
    
    # Statistiques générales (pour tous)
    context.update({
        'total_patients': Patient.objects.count(),
        'total_doctors': Doctor.objects.count(),
        'total_measurements': Measurement.objects.count(),
        'today_measurements': Measurement.objects.filter(measured_at__date=today).count(),
    })
    
    # Calculs des moyennes
    all_measurements = Measurement.objects.filter(measured_at__gte=past_7_days)
    context['avg_glucose'] = all_measurements.aggregate(Avg('value'))['value__avg'] or 0
    
    # Conseils partagés
    try:
        context['tips'] = FoodTip.objects.filter(published=True).order_by('-created_at')[:6]
        context['recent_tips'] = context['tips'][:3]
    except Exception:
        context['tips'] = []
        context['recent_tips'] = []
    
    # Médecins
    try:
        context['doctors'] = Doctor.objects.select_related('user').all()[:5]
    except Exception:
        context['doctors'] = []

    if role == 'patient':
        try:
            patient = user.patient_profile
            patient_measurements = patient.measurements.all().order_by('-measured_at')
            
            context.update({
                'patient': patient,
                'recent_measurements': patient_measurements[:5],
                'measurements': patient_measurements,
                'unread_messages': user.received_messages.filter(read=False).count() if hasattr(user, 'received_messages') else 0,
                'total_personal_measurements': patient_measurements.count(),
                
                # Statistiques du patient
                'last_glucose': patient_measurements.first().value if patient_measurements.exists() else None,
                'avg_personal_glucose': patient_measurements.aggregate(Avg('value'))['value__avg'] or 0,
                'glucose_readings_7days': patient_measurements.filter(
                    measured_at__gte=past_7_days
                ).values('measured_at__date').count(),
            })
            
            # Données du graphique du patient
            measurements_7days = patient_measurements.filter(measured_at__gte=past_7_days).order_by('measured_at')
            context['chart_data'] = {
                'dates': [m.measured_at.strftime('%d/%m') for m in measurements_7days],
                'values': [float(m.value) for m in measurements_7days],
            }
            # JSON-serialized for templates (Chart.js expects valid JSON)
            try:
                context['chart_data_json'] = json.dumps(context['chart_data'], ensure_ascii=False)
            except Exception:
                context['chart_data_json'] = 'null'
            
        except Patient.DoesNotExist:
            patient = None
            context['recent_measurements'] = []
            context['chart_data'] = None
            
    elif role == 'doctor':
        try:
            doctor = user.doctor_profile
            doctor_patients = doctor.patients.all()
            
            # Mesures des patients du médecin
            doctor_measurements = Measurement.objects.filter(patient__in=doctor_patients)
            
            context.update({
                'doctor': doctor,
                'total_patients': doctor_patients.count(),
                'unread_messages': user.received_messages.filter(read=False).count() if hasattr(user, 'received_messages') else 0,
                'recent_patients': doctor_patients[:5],
                'recent_measurements': doctor_measurements.order_by('-measured_at')[:10],
                
                # Statistiques du médecin
                'patient_measurements_count': doctor_measurements.count(),
                'today_recorded': doctor_measurements.filter(measured_at__date=today).count(),
                'avg_patient_glucose': doctor_measurements.aggregate(Avg('value'))['value__avg'] or 0,
            })
            
            # Statistiques des conseils en attente
            pending_tips = FoodTip.objects.filter(published=False)
            context['pending_tips'] = pending_tips.count()
            
        except Doctor.DoesNotExist:
            doctor = None
            
    elif role == 'admin':
        # Statistiques globales pour l'administrateur
        recent_measurements = Measurement.objects.order_by('-measured_at')
        
        context.update({
            'total_patients': Patient.objects.count(),
            'total_doctors': Doctor.objects.count(),
            'total_measurements': Measurement.objects.count(),
            'today_measurements': Measurement.objects.filter(measured_at__date=today).count(),
            'recent_registrations': User.objects.order_by('-date_joined')[:5],
            'recent_patients': Patient.objects.select_related('user').order_by('-created_at')[:5],
            'recent_measurements': recent_measurements[:10],
            
            # Statistiques avancées
            'new_patients_7days': Patient.objects.filter(created_at__gte=past_7_days).count(),
            'avg_glucose_overall': recent_measurements.aggregate(Avg('value'))['value__avg'] or 0,
            'measurement_rate': f"{(Measurement.objects.filter(measured_at__gte=past_7_days).count() / max(1, Patient.objects.count())):.1f}",
            'pending_tips': FoodTip.objects.filter(published=False).count(),
            'published_tips': FoodTip.objects.filter(published=True).count(),
        })
        
        # Données d'activité des médecins
        doctor_activity_qs = Doctor.objects.annotate(patient_count=Count('patients')).values(
            'user__username', 'patient_count'
        )
        # Prepare lists for charts
        doctor_labels = [d['user__username'] for d in doctor_activity_qs]
        doctor_values = [d['patient_count'] for d in doctor_activity_qs]
        context['doctor_activity'] = list(doctor_activity_qs)
        context['doctor_activity_labels'] = doctor_labels
        context['doctor_activity_values'] = doctor_values
        # JSON for templates
        try:
            context['doctor_activity_labels_json'] = json.dumps(doctor_labels, ensure_ascii=False)
            context['doctor_activity_values_json'] = json.dumps(doctor_values)
        except Exception:
            context['doctor_activity_labels_json'] = '[]'
            context['doctor_activity_values_json'] = '[]'

        # Admin measurements over the past 7 days for the admin chart
        last_7_days = [ (today - timedelta(days=i)) for i in range(6, -1, -1) ]
        admin_labels = [d.strftime('%d/%m') for d in last_7_days]
        admin_values = [ Measurement.objects.filter(measured_at__date=d).count() for d in last_7_days ]
        context['admin_measurement_labels'] = admin_labels
        context['admin_measurement_values'] = admin_values
        try:
            context['admin_measurement_labels_json'] = json.dumps(admin_labels, ensure_ascii=False)
            context['admin_measurement_values_json'] = json.dumps(admin_values)
        except Exception:
            context['admin_measurement_labels_json'] = '[]'
            context['admin_measurement_values_json'] = '[]'
        
    return render(request, 'dashboard.html', context)


@login_required
def measurement_create(request):
    if request.method == 'POST':
        form = MeasurementForm(request.POST)
        if form.is_valid():
            m = form.save(commit=False)
            role = getattr(request.user, 'profile', None) and request.user.profile.role or None
            if role == 'patient':
                try:
                    m.patient = request.user.patient_profile
                except Exception:
                    messages.error(request, "Impossible de trouver votre profil patient")
                    return redirect('dashboard')
            elif role == 'doctor':
                sel_patient = form.cleaned_data.get('patient')
                # doctors can only record for their assigned patients
                try:
                    doctor = request.user.doctor_profile
                    if sel_patient not in doctor.patients.all():
                        messages.error(request, "Enregistrement de mesure non autorisé pour ce patient")
                        return redirect('dashboard')
                    m.patient = sel_patient
                except Exception:
                    messages.error(request, 'Erreur : profil du médecin introuvable')
                    return redirect('dashboard')
            else:
                # admin or other roles: allow choosing patient
                if form.cleaned_data.get('patient'):
                    m.patient = form.cleaned_data.get('patient')
            m.recorded_by = request.user
            m.save()
            messages.success(request, "Mesure enregistrée")
            return redirect('dashboard')
    else:
        form = MeasurementForm()
        role = getattr(request.user, 'profile', None) and request.user.profile.role or None
        if role == 'doctor':
            try:
                doctor = request.user.doctor_profile
                form.fields['patient'].queryset = doctor.patients.all()
            except Exception:
                pass
    return render(request, 'measurements/create.html', {'form': form})


def doctor_or_admin_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        role = getattr(request.user, 'profile', None) and request.user.profile.role or None
        if role not in ('doctor', 'admin'):
            messages.error(request, 'Accès refusé à cette page')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped


@login_required
@doctor_or_admin_required
def patient_list(request):
    patients = Patient.objects.select_related('user').all()
    return render(request, 'patients/list.html', {'patients': patients})


def register_patient(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                user.profile.role = 'patient'
                user.profile.save()
                Patient.objects.create(user=user)
                messages.success(request, 'Compte créé avec succès. Vous pouvez maintenant vous connecter.')
                return redirect('login')
            except Exception as e:
                messages.error(request, f'Erreur lors de la création du compte: {str(e)}')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})


@login_required
@doctor_or_admin_required
def patient_create(request):
    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.profile.role = 'patient'
            user.profile.save()
            Patient.objects.create(user=user, medical_id=form.cleaned_data.get('medical_id', ''))
            messages.success(request, 'Patient créé avec succès')
            return redirect('patient_list')
    else:
        form = PatientRegistrationForm()
    return render(request, 'patients/create.html', {'form': form})


@login_required
@doctor_or_admin_required
def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    # If the requester is a patient, allow only access to their own record
    role = getattr(request.user, 'profile', None) and request.user.profile.role or None
    if role == 'patient' and patient.user != request.user:
        messages.error(request, "Accès refusé pour consulter les données d'un autre patient")
        return redirect('dashboard')
    measurements = patient.measurements.all().order_by('measured_at')

    glucose_labels = []
    glucose_values = []
    glucose_types = []

    bp_labels = []
    systolic_values = []
    diastolic_values = []

    for m in measurements:
        label = m.measured_at.strftime('%Y-%m-%d %H:%M')
        if m.measurement_type in ('glucose_fasting', 'glucose_postprandial') and m.value is not None:
            glucose_labels.append(label)
            glucose_values.append(float(m.value))
            glucose_types.append(m.measurement_type)
        if m.measurement_type == 'bp' and (m.systolic or m.diastolic):
            bp_labels.append(label)
            systolic_values.append(m.systolic or 0)
            diastolic_values.append(m.diastolic or 0)

    context = {
        'patient': patient,
        'measurements': measurements,
        'glucose_labels': glucose_labels,
        'glucose_values': glucose_values,
        'glucose_types': glucose_types,
        'bp_labels': bp_labels,
        'systolic_values': systolic_values,
        'diastolic_values': diastolic_values,
    }
    return render(request, 'patients/detail.html', context)


@login_required
@doctor_or_admin_required
def patient_edit(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    # Patients cannot edit other patients; ensure only their own record if patient
    role = getattr(request.user, 'profile', None) and request.user.profile.role or None
    if role == 'patient' and patient.user != request.user:
        messages.error(request, "Accès refusé pour modifier les données d'un autre patient")
        return redirect('dashboard')
    UserForm = PatientRegistrationForm
    if request.method == 'POST':
        form = UserForm(request.POST, instance=patient.user)
        if form.is_valid():
            form.save()
            patient.medical_id = form.cleaned_data.get('medical_id', patient.medical_id)
            patient.save()
            messages.success(request, 'Données du patient mises à jour')
            return redirect('patient_detail', pk=patient.pk)
    else:
        initial = {'medical_id': patient.medical_id}
        form = UserForm(instance=patient.user, initial=initial)
    return render(request, 'patients/edit.html', {'form': form, 'patient': patient})


@login_required
@doctor_or_admin_required
def patient_delete(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    # Prevent patients from deleting other patient accounts
    role = getattr(request.user, 'profile', None) and request.user.profile.role or None
    if role == 'patient' and patient.user != request.user:
        messages.error(request, "Accès refusé pour supprimer ce patient")
        return redirect('dashboard')
    if request.method == 'POST':
        user = patient.user
        patient.delete()
        user.delete()
        messages.success(request, 'Patient supprimé')
        return redirect('patient_list')
    return render(request, 'patients/delete.html', {'patient': patient})


@login_required
@doctor_or_admin_required
def doctor_list(request):
    """عرض قائمة الأطباء - متاح لجميع المستخدمين المسجلين"""
    doctors = Doctor.objects.select_related('user').all()
    return render(request, 'doctors/list.html', {'doctors': doctors})


@login_required
@doctor_or_admin_required
def doctor_create(request):
    if request.method == 'POST':
        form = DoctorRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.profile.role = 'doctor'
            user.profile.save()
            Doctor.objects.create(
                user=user, 
                specialization=form.cleaned_data.get('specialization', ''), 
                license_number=form.cleaned_data.get('license_number', ''),
                phone=form.cleaned_data.get('phone', ''),
                workplace=form.cleaned_data.get('workplace', '')
            )
            messages.success(request, 'Médecin créé avec succès')
            return redirect('doctor_list')
    else:
        form = DoctorRegistrationForm()
    return render(request, 'doctors/create.html', {'form': form})


@login_required
@doctor_or_admin_required
def doctor_detail(request, pk):
    doctor = get_object_or_404(Doctor, pk=pk)
    return render(request, 'doctors/detail.html', {'doctor': doctor})


@login_required
def inbox(request):
    user = request.user
    # legacy messages view - redirect to food tips list
    from django.shortcuts import redirect
    return redirect('foodtips')


@login_required
def conversations(request):
    user = request.user
    conversations_qs = Conversation.objects.filter(participants=user).order_by('-created_at')
    return render(request, 'messages/conversations.html', {'conversations': conversations_qs})


@login_required
def message_detail(request, pk):
    msg = get_object_or_404(Message, pk=pk)
    conv = msg.conversation
    if conv:
        messages_qs = conv.messages.order_by('sent_at')
    else:
        messages_qs = Message.objects.filter(pk=msg.pk)

    if request.user == msg.recipient:
        msg.read = True
        msg.save()

    if request.method == 'POST':
        form = ReplyForm(request.POST)
        if form.is_valid():
            reply = form.save(commit=False)
            reply.sender = request.user
            reply.recipient = msg.sender if request.user == msg.recipient else msg.recipient
            reply.conversation = conv
            reply.subject = conv.subject if conv else reply.subject
            reply.save()
            return redirect('message_detail', pk=reply.pk)
    else:
        form = ReplyForm()

    return render(request, 'messages/detail.html', {'message': msg, 'thread': messages_qs, 'form': form})


@login_required
def compose(request):
    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.sender = request.user
            recipient = form.cleaned_data.get('recipient')
            subject = form.cleaned_data.get('subject')
            conv = None
            if not subject:
                convs = Conversation.objects.filter(participants=request.user).filter(participants=recipient)
                if convs.exists():
                    conv = convs.first()
            if subject and not conv:
                conv = Conversation.objects.create(subject=subject)
                conv.participants.add(request.user, recipient)
            msg.conversation = conv
            msg.recipient = recipient
            msg.save()
            try:
                send_mail(
                    f'Nouveau message: {msg.subject or "(sans sujet)"}',
                    msg.body,
                    settings.DEFAULT_FROM_EMAIL,
                    [recipient.email],
                    fail_silently=True,
                )
            except Exception:
                pass
            messages.success(request, 'Message envoyé')
            return redirect('inbox')
    else:
        form = MessageForm()
        role = getattr(request.user, 'profile', None) and request.user.profile.role or None
        if role == 'patient':
            try:
                patient = request.user.patient_profile
                form.fields['recipient'].queryset = User.objects.filter(doctor_profile__in=patient.assigned_doctors.all())
            except Exception:
                pass
        elif role == 'doctor':
            try:
                doctor = request.user.doctor_profile
                form.fields['recipient'].queryset = User.objects.filter(patient_profile__in=doctor.patients.all())
            except Exception:
                pass
    return render(request, 'messages/compose.html', {'form': form})


@login_required
def foodtips_list(request):
    tips = FoodTip.objects.filter(published=True).order_by('-created_at')
    
    # Filtrer par catégorie
    category = request.GET.get('category', '')
    if category:
        tips = tips.filter(category=category)
    
    # Rechercher par titre et contenu
    search = request.GET.get('search', '')
    if search:
        tips = tips.filter(Q(title__icontains=search) | Q(content__icontains=search))
    
    featured = tips[:3]
    pending_tips = []
    role = getattr(request.user, 'profile', None) and request.user.profile.role or None
    if role in ('doctor', 'admin'):
        pending_tips = FoodTip.objects.filter(published=False).order_by('-created_at')
    
    # Augmenter le compteur de vues
    for tip in tips:
        if tip.views == 0:
            tip.views += 1
            tip.save()
    
    context = {
        'tips': tips,
        'featured': featured,
        'pending_tips': pending_tips,
        'categories': FoodTip.CATEGORY_CHOICES,
        'current_category': category,
        'search_query': search,
    }
    return render(request, 'foodtips/list.html', context)


@login_required
def foodtip_detail(request, pk):
    tip = get_object_or_404(FoodTip, pk=pk)
    # Augmenter le compteur de vues
    tip.views += 1
    tip.save()
    # Obtenir les conseils similaires de la même catégorie
    related = FoodTip.objects.filter(category=tip.category, published=True).exclude(pk=pk)[:3]
    return render(request, 'foodtips/detail.html', {'tip': tip, 'related': related})


@login_required
def foodtip_create(request):
    from .forms import FoodTipForm
    if request.method == 'POST':
        form = FoodTipForm(request.POST, request.FILES)
        if form.is_valid():
            tip = form.save(commit=False)
            tip.author = request.user
            role = getattr(request.user, 'profile', None) and request.user.profile.role or None
            # Les patients: conseils non publiés en attente d'approbation
            if role == 'patient':
                tip.published = False
                messages.info(request, 'Le conseil a été proposé et attend maintenant l\'approbation des médecins')
            else:
                # Médecins et administrateurs: conseils publiés directement
                tip.published = True
                messages.success(request, 'Conseil nutritionnel ajouté avec succès')
            tip.save()
            # Envoyer un e-mail aux médecins et administrateurs lors de la proposition d'un patient
            if role == 'patient':
                recipients = list(User.objects.filter(profile__role__in=['doctor','admin']).values_list('email', flat=True))
                recipients = [e for e in recipients if e]
                if recipients:
                    try:
                        send_mail(
                            f'Nouveau conseil nutritionnel proposé: {tip.title}',
                            tip.content,
                            settings.DEFAULT_FROM_EMAIL,
                            recipients,
                            fail_silently=True,
                        )
                    except Exception:
                        pass
            return redirect('foodtips')
    else:
        form = FoodTipForm()
    return render(request, 'foodtips/create.html', {'form': form})


@login_required
@doctor_or_admin_required
def foodtips_pending(request):
    # list unpublished tips for approval
    pending = FoodTip.objects.filter(published=False).order_by('-created_at')
    return render(request, 'foodtips/pending.html', {'pending': pending})


@login_required
@doctor_or_admin_required
def foodtip_toggle_publish(request, pk):
    tip = get_object_or_404(FoodTip, pk=pk)
    tip.published = not tip.published
    tip.save()
    messages.success(request, 'État de publication mis à jour')
    return redirect('foodtips_pending')


@login_required
def foodtip_edit(request, pk):
    tip = get_object_or_404(FoodTip, pk=pk)
    role = getattr(request.user, 'profile', None) and request.user.profile.role or None
    # patients may edit their own unpublished tips; doctors/admins can edit any
    if role == 'patient' and tip.author != request.user:
        messages.error(request, "Accès refusé pour modifier ce conseil")
        return redirect('foodtips')
    from .forms import FoodTipForm
    if request.method == 'POST':
        form = FoodTipForm(request.POST, request.FILES, instance=tip)
        if form.is_valid():
            form.save()
            messages.success(request, 'Conseil mis à jour')
            return redirect('tip_detail', pk=tip.pk)
    else:
        form = FoodTipForm(instance=tip)
    return render(request, 'foodtips/edit.html', {'form': form, 'tip': tip})


def modern_dashboard(request):
    """L'interface moderne de l'application"""
    context = {}
    
    # Get published food tips
    context['tips'] = FoodTip.objects.filter(published=True).order_by('-created_at')[:6]
    
    # Get all doctors
    context['doctors'] = Doctor.objects.select_related('user').all()
    
    # Get available recipients for messages
    context['available_recipients'] = User.objects.exclude(id=request.user.id).order_by('first_name') if request.user.is_authenticated else []
    
    # If user is authenticated, add additional data
    if request.user.is_authenticated:
        role = getattr(request.user, 'profile', None) and request.user.profile.role or None
        
        if role == 'patient':
            try:
                patient = request.user.patient_profile
                measurements = Measurement.objects.filter(patient=patient).order_by('-created_at')
                context['measurements'] = measurements[:10]
                context['last_measurement'] = measurements.first()

                if measurements.exists():
                    import statistics
                    last_7_values = [m.value for m in measurements[:7]]
                    context['avg_glucose'] = round(statistics.mean(last_7_values), 1) if last_7_values else None
            except Exception:
                pass
        # Get user's messages
        try:
            context['messages_list'] = Message.objects.filter(recipient=request.user).order_by('-sent_at')[:10]
        except Exception:
            context['messages_list'] = []
    
    return render(request, 'dashboard_modern.html', context)


@login_required
def add_measurement_api(request):
    """Point de terminaison API pour ajouter une nouvelle mesure"""
    if request.method == 'POST':
        import json
        try:
            data = json.loads(request.body)
            role = getattr(request.user, 'profile', None) and request.user.profile.role or None
            
            if role == 'patient':
                patient = request.user.patient_profile
                measurement = Measurement.objects.create(
                    patient=patient,
                    measurement_type=data.get('measurement_type', 'other'),
                    value=float(data.get('glucose_value', 0)) if data.get('glucose_value') else None,
                    notes=f"{data.get('measurement_time', '')} - {data.get('notes', '')}"
                )
                return JsonResponse({'success': True, 'message': 'Mesure ajoutée avec succès'})
            else:
                return JsonResponse({'success': False, 'message': 'Accès refusé'}, status=403)
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=400)
    
    return JsonResponse({'success': False, 'message': 'Demande invalide'}, status=400)
