from io import BytesIO
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

def generate_patient_report(patient, measurements):
    """Génère un rapport PDF pour un patient."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    
    elements = []
    styles = getSampleStyleSheet()
    
    # Titre
    title = Paragraph(f"Rapport Médical pour {patient.user.get_full_name()}", styles['h1'])
    elements.append(title)
    elements.append(Spacer(1, 0.25*inch))
    
    # Informations du patient
    patient_info = [
        ["ID Médical:", patient.medical_id],
        ["Email:", patient.user.email],
    ]
    info_table = Table(patient_info, colWidths=[1.5*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 0.25*inch))
    
    # Tableau des mesures
    data = [["Date", "Type", "Valeur", "Notes"]]
    for m in measurements:
        data.append([
            m.measured_at.strftime('%Y-%m-%d %H:%M'),
            m.get_measurement_type_display(),
            f"{m.value}" if m.value else f"S:{m.systolic}/D:{m.diastolic}",
            m.notes or ""
        ])
        
    measurement_table = Table(data, colWidths=[1.5*inch, 1.5*inch, 1*inch, 2*inch])
    measurement_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), colors.beige),
        ('GRID', (0,0), (-1,-1), 1, colors.black)
    ]))
    elements.append(measurement_table)
    
    doc.build(elements)
    
    buffer.seek(0)
    return HttpResponse(buffer, content_type='application/pdf')
