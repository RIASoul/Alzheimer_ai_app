from flask_mail import Message
from app import mail
import os
from flask import current_app

def send_analysis_email(patient, record):
    msg = Message(
        subject="🧠 Résultat de votre analyse IRM - Portail Médical",
        recipients=[patient.email]
    )
    msg.body = f"""
Bonjour {patient.get_full_name()},

Votre analyse IRM du {record.created_at.strftime('%d/%m/%Y')} a été traitée par votre médecin référent.

Résumé de l'analyse :
- Score IA : {record.ai_score:.2f}
- Résultat IA : {record.ai_analysis}
- Diagnostic médical : {record.diagnosis}
- Stade Alzheimer : {record.stage}
- Commentaires du médecin : {record.doctor_notes if record.doctor_notes else 'Non renseigné'}

Votre rapport PDF est aussi disponible en pièce jointe.

N'hésitez pas à consulter votre espace patient pour plus de détails.

Bien cordialement,
L’équipe médicale
"""
    # --------- Ajout du PDF en pièce jointe ---------
    if record.pdf_report_path:
        # Chemin absolu vers le PDF généré
        pdf_abs_path = os.path.join(current_app.static_folder, record.pdf_report_path)
        if os.path.exists(pdf_abs_path):
            with open(pdf_abs_path, 'rb') as pdf_file:
                msg.attach(
                    filename=os.path.basename(pdf_abs_path),
                    content_type="application/pdf",
                    data=pdf_file.read()
                )

    mail.send(msg)
