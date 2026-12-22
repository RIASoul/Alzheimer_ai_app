from weasyprint import HTML
from jinja2 import Template
from datetime import datetime
import os

def generate_medical_pdf(record, patient, doctor):
    html_template = """..."""  # ⚠️ utilise le même code HTML que dans l'exemple PDF ci-dessus

    # Préparation du contenu
    content = Template(html_template).render(
        id=record.id,
        created_at=record.created_at,
        patient_name=patient.get_full_name(),
        age=record.age,
        gender=record.gender,
        doctor_name=doctor.get_full_name(),
        specialty=doctor.specialty,
        ai_score=record.ai_score,
        ai_analysis=record.ai_analysis,
        symptoms=record.symptoms,
        family_history=record.family_history,
        notes=record.notes,
        diagnosis=record.diagnosis,
        stage=record.stage,
        doctor_notes=record.doctor_notes,
        recommendations=record.recommendations
    )

    # Chemin de sauvegarde
    filename = f"rapport_patient_{patient.id}_record_{record.id}.pdf"
    output_path = os.path.join("app", "static", "reports", filename)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # Génération PDF
    HTML(string=content).write_pdf(output_path)
    return f"static/reports/{filename}"
