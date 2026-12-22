from io import BytesIO
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, send_file
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import time
from docx2pdf import convert

from app import db
from app.models import Message, User, Notification, MedicalRecord
from app.forms import MedicalValidationForm
from app.utils.email import send_analysis_email
from app.utils.document_utils import generate_patient_docx

doctor_bp = Blueprint('doctor', __name__, url_prefix='/doctor')

@doctor_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'DOCTOR':
        return redirect('/')

    patients = current_user.assigned_patients.all()
    pending_counts = {}
    pending_total = 0
    analyses_validees = 0

    for patient in patients:
        count_pending = MedicalRecord.query.filter_by(patient_id=patient.id, status='pending').count()
        count_validees = MedicalRecord.query.filter_by(patient_id=patient.id, status='validated').count()
        pending_counts[patient.id] = count_pending
        pending_total += count_pending
        analyses_validees += count_validees

    total_patients = len(patients)
    # Si tu n'as pas déjà importé le modèle Message, ajoute-le en haut :
    # from app.models import Message
    total_messages_unread = Message.query.filter_by(recipient_id=current_user.id, is_read=False).count()

    return render_template(
        'doctor/dashboard.html',
        patients=patients,
        pending_counts=pending_counts,
        pending_total=pending_total,
        analyses_validees=analyses_validees,
        total_patients=total_patients,
        total_messages_unread=total_messages_unread,
    )

@doctor_bp.route('/messages')
@login_required
def messages_overview():
    if current_user.role != 'DOCTOR':
        return redirect('/')
    patients = current_user.assigned_patients.all()
    return render_template('doctor/messages_overview.html', patients=patients)


@doctor_bp.route('/patient/<int:patient_id>')
@login_required
def patient_info(patient_id):
    if current_user.role != 'DOCTOR':
        return redirect('/')
    patient = User.query.get_or_404(patient_id)
    if patient.doctor_id != current_user.id:
        flash("Accès non autorisé", "danger")
        return redirect(url_for('doctor.dashboard'))
    records = MedicalRecord.query.filter_by(patient_id=patient.id).order_by(MedicalRecord.created_at.desc()).all()
    form = MedicalValidationForm()
    return render_template('doctor/patient_info.html', patient=patient, records=records, form=form)

@doctor_bp.route('/patient/<int:patient_id>/validate/<int:record_id>', methods=['GET', 'POST'])
@login_required
def validate_record(patient_id, record_id):
    record = MedicalRecord.query.get_or_404(record_id)
    if record.doctor_id != current_user.id:
        flash("Accès non autorisé", "danger")
        return redirect(url_for('doctor.dashboard'))
    form = MedicalValidationForm()

    # Récupère le patient lié à ce record
    patient = User.query.get(record.patient_id)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

    if form.validate_on_submit():
        decision = form.validation.data
        if decision == "confirmed":
            record.status = "validated"
            record.diagnosis = "IA confirmée"
        elif decision == "refused":
            record.status = "rejected"
            record.diagnosis = "IA non infirmée"
        elif decision == "uncertain":
            record.status = "uncertain"
            record.diagnosis = "Résultats incertains"
        else:
            record.status = "pending"
            record.diagnosis = ""

        record.is_doctor_validated = (record.status == "validated")
        record.doctor_validation_date = datetime.utcnow()
        record.stage = form.stage.data
        record.doctor_notes = form.doctor_notes.data
        record.recommendations = ", ".join([
            rec for rec, checked in {
                "Réévaluation 6 mois": form.reevaluation.data,
                "Bilan neuropsy": form.recommendations.data,
                "Traitement": form.treatment.data
            }.items() if checked
        ])

        folder = os.path.join(current_app.static_folder, 'uploads', 'docs')
        os.makedirs(folder, exist_ok=True)
        # Avant la génération, supprimer l'ancien PDF s'il existe
        # 1. Soit le médecin téléverse un rapport, soit on génère automatiquement
        if form.report_pdf.data:
            uploaded_file = form.report_pdf.data
            orig_name = os.path.splitext(secure_filename(uploaded_file.filename))[0]
            docx_name = f"{orig_name}_{timestamp}.docx"
            file_path = os.path.join(folder, docx_name)
            uploaded_file.save(file_path)
            record.additional_file_path = os.path.join('uploads', 'docs', docx_name)

            pdf_name = f"Dossier_{patient.last_name}_{record.id}_{timestamp}.pdf"
            pdf_path = os.path.join(folder, pdf_name)
            try:
                if os.path.isfile(pdf_path):
                    os.remove(pdf_path)
                convert(file_path, pdf_path)
                time.sleep(1)
                record.pdf_report_path = os.path.join('uploads', 'docs', pdf_name)
            except Exception as e:
                print(f"Erreur conversion Word->PDF : {e}")
                flash("Erreur lors de la conversion du document Word en PDF.", "danger")
        else:
            docx_name = f'Dossier_{patient.last_name}_{record.id}_{timestamp}.docx'
            docx_path = os.path.join(folder, docx_name)
            with open(docx_path, 'wb') as f:
                generate_patient_docx(patient, record, current_user, f)
            pdf_name = docx_name.replace('.docx', '.pdf')
            pdf_path = os.path.join(folder, pdf_name)
            try:
                if os.path.isfile(pdf_path):
                    os.remove(pdf_path)
                convert(docx_path, pdf_path)
                time.sleep(1)
                record.pdf_report_path = os.path.join('uploads', 'docs', pdf_name)
            except Exception as e:
                print(f"Erreur conversion Word->PDF : {e}")
                flash("Erreur lors de la conversion du dossier médical en PDF.", "danger")

        print("DEBUG | Status:", record.status)
        print("DEBUG | Chemin PDF:", record.pdf_report_path)
        db.session.commit()

        # 2. Notification enrichie pour tous les cas
        notif_msg = (
            f"<b>Analyse du {record.created_at.strftime('%d/%m/%Y')}</b><br>"
            f"<b>Statut :</b> "
            f"<span style='color: {'#28a745' if record.status == 'validated' else ('#e54965' if record.status == 'rejected' else ('#f4c543' if record.status == 'uncertain' else '#789'))};'>"
            f"{'Validée' if record.status == 'validated' else ('Refusée' if record.status == 'rejected' else ('Résultats incertains' if record.status == 'uncertain' else 'En attente'))}"
            f"</span><br>"
            f"<b>Stade Alzheimer (médecin) :</b> {record.stage if record.stage else '<i>Non renseigné</i>'}<br>"
            f"<b>Commentaires :</b> {record.doctor_notes if record.doctor_notes else '<i>Non renseigné</i>'}<br>"
            f"<b>Recommandations :</b> {record.recommendations if record.recommendations else '<i>Non renseigné</i>'}<br>"
        )

        if record.pdf_report_path:
            notif_msg += "<b>PDF :</b> <span style='color: #0069d9;'>Rapport disponible</span><br>"
        if record.additional_file_path:
            notif_msg += "<b>Document complémentaire :</b> Déposé par le médecin.<br>"

        notification = Notification(user_id=patient.id, message=notif_msg)
        db.session.add(notification)
        db.session.commit()
        send_analysis_email(patient, record)

        flash("Analyse validée et rapport mis à jour", "success")
        return redirect(url_for('doctor.dashboard'))

    return render_template('doctor/validate_record.html', form=form, record=record)

@doctor_bp.route('/patient/<int:patient_id>/download_report/<int:record_id>')
@login_required
def download_patient_report(patient_id, record_id):
    if current_user.role != 'DOCTOR':
        return redirect('/')
    patient = User.query.get_or_404(patient_id)
    if patient.doctor_id != current_user.id:
        flash("Accès non autorisé", "danger")
        return redirect(url_for('doctor.dashboard'))
    record = MedicalRecord.query.get_or_404(record_id)
    doctor = current_user
    output = BytesIO()
    generate_patient_docx(patient, record, doctor, output)
    output.seek(0)
    filename = f"Dossier_{patient.last_name}_{patient.first_name}_{record.created_at.strftime('%Y%m%d')}.docx"
    return send_file(
        output, as_attachment=True, download_name=filename,
        mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    )


from flask import current_app, request, redirect, url_for, flash, render_template
from flask_login import login_required, current_user
import os
from werkzeug.utils import secure_filename
from app import db

@doctor_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = current_user
    if request.method == 'POST':
        if 'photo' in request.files:
            photo = request.files['photo']
            if photo and photo.filename != '':
                filename = secure_filename(photo.filename)
                folder = os.path.join(current_app.static_folder, 'uploads', 'profile_photos')
                os.makedirs(folder, exist_ok=True)
                # Chemin personnalisé (nom unique par user)
                file_path = os.path.join(folder, f"{user.id}_{filename}")
                photo.save(file_path)
                # Chemin relatif à static/
                user.photo_path = f"uploads/profile_photos/{user.id}_{filename}"
                db.session.commit()
                flash("Photo de profil mise à jour.", "success")
                return redirect(url_for('doctor.profile'))  # ou doctor.profile selon le blueprint
    return render_template('doctor/profile.html', user=user)


# routes/doctor.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os

from app import db
from app.models import User, Message, Notification


@doctor_bp.route('/messages/<int:patient_id>', methods=['GET', 'POST'])
@login_required
def messages(patient_id):
    if current_user.role != 'DOCTOR':
        return redirect('/')
    patient = User.query.get_or_404(patient_id)
    # Sécurité : vérifier si ce patient appartient à ce médecin
    if patient.doctor_id != current_user.id:
        flash("Accès non autorisé", "danger")
        return redirect(url_for('doctor.dashboard'))

    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        attachment = request.files.get('attachment')
        attachment_path = None
        if attachment and attachment.filename != '':
            filename = secure_filename(attachment.filename)
            path = os.path.join(current_app.static_folder, 'uploads', 'messages')
            os.makedirs(path, exist_ok=True)
            attachment.save(os.path.join(path, filename))
            attachment_path = f"uploads/messages/{filename}"
        if content or attachment_path:
            msg = Message(
                sender_id=current_user.id,
                recipient_id=patient.id,
                content=content,
                attachment_path=attachment_path
            )
            db.session.add(msg)
            db.session.commit()
            # Notification patient
            notif = Notification(
                user_id=patient.id,
                message="Nouveau message de votre médecin.",
                is_read=False
            )
            db.session.add(notif)
            db.session.commit()
            flash("Message envoyé au patient.", "success")
            return redirect(url_for('doctor.messages', patient_id=patient.id))
        else:
            flash("Le message est vide.", "warning")
    # Affiche la conversation
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.recipient_id == patient.id)) |
        ((Message.sender_id == patient.id) & (Message.recipient_id == current_user.id))
    ).order_by(Message.timestamp).all()
    for msg in messages:
          if msg.recipient_id == current_user.id and not msg.is_read:
                 msg.is_read = True
                 db.session.commit()
    return render_template('doctor/messages.html', messages=messages, patient=patient)
