from flask import Blueprint, render_template, redirect, url_for, flash, current_app, send_from_directory
from flask_login import login_required, current_user
import os
from werkzeug.utils import secure_filename
from app.forms import MRIUploadForm
from app.models import MedicalRecord, Message, Notification
from app.utils.decorators import patient_required
from app.utils.predict import predict_image
from app import db
from datetime import datetime
from app.models import User

patient_bp = Blueprint('patient', __name__, url_prefix='/patient')

CLASSES = ['Normal', 'Mild Dementia', 'Moderate Dementia', 'Very Mild Dementia']
UPLOAD_FOLDER = os.path.join('static', 'uploads')

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg'}

@patient_bp.route('/dashboard', methods=['GET', 'POST'])
@login_required
@patient_required
def dashboard():
    form = MRIUploadForm()
    medical_history = MedicalRecord.query.filter_by(
        patient_id=current_user.id
    ).order_by(MedicalRecord.created_at.desc()).all()

    last_result = MedicalRecord.query.filter_by(
        patient_id=current_user.id, status="validated"
    ).order_by(MedicalRecord.created_at.desc()).first()
    
    if form.validate_on_submit():
        if not current_user.doctor_id:
            flash("Aucun médecin n'est assigné à votre compte", "danger")
            return redirect(url_for('patient.dashboard'))

        file = form.mri_image.data
        if not file or file.filename == '':
            flash("Veuillez sélectionner une image IRM", "danger")
            return redirect(url_for('patient.dashboard'))
            
        if not allowed_file(file.filename):
            flash("Format d'image non supporté. Utilisez JPG, JPEG ou PNG", "danger")
            return redirect(url_for('patient.dashboard'))

        try:
            upload_dir = os.path.join(current_app.static_folder, 'uploads')
            os.makedirs(upload_dir, exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{current_user.id}_{timestamp}_{secure_filename(file.filename)}"
            filepath = os.path.join(upload_dir, filename)
            file.save(filepath)

            score, class_index = predict_image(filepath)
            result = CLASSES[class_index]

            record = MedicalRecord(
                patient_id=current_user.id,
                doctor_id=current_user.doctor_id,
                age=form.age.data,
                gender=form.gender.data,
                diabetes=form.diabetes.data,
                hypertension=form.hypertension.data,
                stroke=form.stroke.data,
                family_history=form.family_history.data,
                medication=form.current_medication.data,
                memory_loss=form.memory_loss.data,
                disorientation=form.disorientation.data,
                planning_difficulty=form.planning_difficulty.data,
                mood_change=form.mood_change.data,
                ai_score=float(score),
                ai_analysis=result,
                mri_image_path=f'uploads/{filename}',
                status='pending'
            )

            db.session.add(record)
            db.session.commit()

            flash("Votre analyse a été soumise avec succès à votre médecin!", "success")
            return redirect(url_for('patient.dashboard'))

        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Erreur lors de la soumission: {str(e)}", exc_info=True)
            flash(f"Erreur technique: {str(e)}", "danger")

    return render_template('patient/dashboard.html',
                         form=form,
                         medical_history=medical_history,
                         last_result=last_result)

@patient_bp.route('/rapport/<int:record_id>/download_pdf')
@login_required
@patient_required
def download_pdf(record_id):
    record = MedicalRecord.query.get_or_404(record_id)
    if record.patient_id != current_user.id:
        flash("Accès non autorisé à ce document.", "danger")
        return redirect(url_for('patient.dashboard'))

    if not record.pdf_report_path:
        flash("Aucun rapport PDF disponible pour cette analyse.", "warning")
        return redirect(url_for('patient.dashboard'))

    # Cas 1 : PDF dans static/uploads/docs
    if record.pdf_report_path.startswith('uploads/docs/'):
        uploads_folder = os.path.join(current_app.static_folder, 'uploads', 'docs')
    # Cas 2 : PDF dans static/uploads
    elif record.pdf_report_path.startswith('uploads/'):
        uploads_folder = os.path.join(current_app.static_folder, 'uploads')
    else:
        # Si jamais tu changes d’organisation un jour
        uploads_folder = os.path.dirname(os.path.join(current_app.static_folder, record.pdf_report_path))

    filename = os.path.basename(record.pdf_report_path)
    pdf_abspath = os.path.join(uploads_folder, filename)
    if not os.path.isfile(pdf_abspath):
        flash("Fichier PDF manquant sur le serveur.", "danger")
        return redirect(url_for('patient.dashboard'))

    return send_from_directory(uploads_folder, filename, as_attachment=True)


from flask import current_app, request, redirect, url_for, flash, render_template
from flask_login import login_required, current_user
import os
from werkzeug.utils import secure_filename
from app import db

@patient_bp.route('/profile', methods=['GET', 'POST'])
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
                return redirect(url_for('patient.profile'))  # ou doctor.profile selon le blueprint
    return render_template('patient/profile.html', user=user)


# routes/patient.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os

from app import db
from app.models import User, Message, Notification
from app.utils.decorators import patient_required

@patient_bp.route('/messages', methods=['GET', 'POST'])
@login_required
@patient_required
def messages():
    doctor = User.query.get(current_user.doctor_id)
    if not doctor:
        flash("Aucun médecin assigné pour la messagerie.", "danger")
        return redirect(url_for('patient.dashboard'))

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
                recipient_id=doctor.id,
                content=content,
                attachment_path=attachment_path
            )
            db.session.add(msg)
            db.session.commit()
            # Notification médecin
            notif = Notification(
                user_id=doctor.id,
                message=f"Nouveau message de votre patient: {current_user.first_name.upper()} {current_user.last_name.capitalize()}",
                is_read=False
            )
            db.session.add(notif)
            db.session.commit()
            flash("Message envoyé au médecin.", "success")
            return redirect(url_for('patient.messages'))
        else:
            flash("Le message est vide.", "warning")
    # Affichage conversation
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.recipient_id == doctor.id)) |
        ((Message.sender_id == doctor.id) & (Message.recipient_id == current_user.id))
    ).order_by(Message.timestamp).all()
    for msg in messages:
            if msg.recipient_id == current_user.id and not msg.is_read:
                  msg.is_read = True
                  db.session.commit()
    return render_template('patient/messages.html', messages=messages, doctor=doctor)
