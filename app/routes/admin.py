from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app.forms import CreateDoctorForm, CreatePatientForm
from app.models import User
from app import db
import secrets
from app.utils.emailuser import send_account_email


admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'ADMIN':
        return redirect(url_for('auth.login'))

    doctors = User.query.filter_by(role='DOCTOR').all()
    patients = User.query.filter_by(role='PATIENT').all()

    return render_template('admin/dashboard.html', doctors=doctors, patients=patients)


def generate_password():
    return 'Azerty' + secrets.token_hex(2)

@admin_bp.route('/create-doctor', methods=['GET', 'POST'])
@login_required
def create_doctor():
    if current_user.role != 'ADMIN':
        return redirect(url_for('auth.login'))

    form = CreateDoctorForm()
    if form.validate_on_submit():
        password = generate_password()
        doctor = User(
            role='DOCTOR',
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            email=form.email.data.lower(),
            specialty=form.specialty.data
        )
        doctor.set_password(password)
        db.session.add(doctor)
        db.session.commit()
        send_account_email(doctor, password)
        flash(f'Médecin créé avec mot de passe : {password} et Un e-mail de bienvenue, incluant son mot de passe, lui a été envoyé. !', 'success')
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/create_doctor.html', form=form)

@admin_bp.route('/create-patient', methods=['GET', 'POST'])
@login_required
def create_patient():
    if current_user.role != 'ADMIN':
        return redirect(url_for('auth.login'))

    form = CreatePatientForm()
    form.doctor_id.choices = [(doc.id, f"Dr. {doc.last_name} - {doc.specialty}")
                              for doc in User.query.filter_by(role='DOCTOR').all()]

    if form.validate_on_submit():
        password = generate_password()
        patient = User(
            role='PATIENT',
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            email=form.email.data.lower(),
            doctor_id=form.doctor_id.data
        )
        patient.set_password(password)
        db.session.add(patient)
        db.session.commit()
        send_account_email(patient, password)
        flash(f'Patient créé avec mot de passe : {password} et Un e-mail de bienvenue, incluant son mot de passe, lui a été envoyé!', 'success')
        return redirect(url_for('admin.dashboard'))

    return render_template('admin/create_patient.html', form=form)


@admin_bp.route('/users')
@login_required
def list_users():
    if current_user.role != 'ADMIN':
        return redirect(url_for('auth.login'))

    doctors = User.query.filter_by(role='DOCTOR').all()
    patients = User.query.filter_by(role='PATIENT').all()
    return render_template('admin/list_users.html', doctors=doctors, patients=patients)




from app.forms import CreateDoctorForm, CreatePatientForm

@admin_bp.route('/edit-user/<int:user_id>', methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    if current_user.role != 'ADMIN':
        return redirect(url_for('auth.login'))

    user = User.query.get_or_404(user_id)

    if user.role == 'DOCTOR':
        form = CreateDoctorForm(obj=user)
        if form.validate_on_submit():
            user.first_name = form.first_name.data
            user.last_name = form.last_name.data
            user.email = form.email.data.lower()
            user.specialty = form.specialty.data
            db.session.commit()
            flash("Médecin mis à jour avec succès", "success")
            return redirect(url_for('admin.dashboard'))
        return render_template('admin/edit_doctor.html', form=form, user=user)

    elif user.role == 'PATIENT':
        form = CreatePatientForm(obj=user)
        form.doctor_id.choices = [(doc.id, f"Dr. {doc.last_name} - {doc.specialty}")
                                  for doc in User.query.filter_by(role='DOCTOR').all()]
        if form.validate_on_submit():
            user.first_name = form.first_name.data
            user.last_name = form.last_name.data
            user.email = form.email.data.lower()
            user.doctor_id = form.doctor_id.data
            db.session.commit()
            flash("Patient mis à jour avec succès", "success")
            return redirect(url_for('admin.dashboard'))
        return render_template('admin/edit_patient.html', form=form, user=user)

    flash("Rôle non reconnu", "danger")
    return redirect(url_for('admin.dashboard'))




@admin_bp.route('/delete-user/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    if current_user.role != 'ADMIN':
        return redirect(url_for('auth.login'))

    user = User.query.get_or_404(user_id)

    try:
        # --- Si le user est un DOCTOR ---
        if user.role == 'DOCTOR':
            # Détacher tous les patients assignés à ce médecin
            patients = User.query.filter_by(doctor_id=user.id).all()
            for patient in patients:
                patient.doctor_id = None  # Les patients n'ont plus de médecin référent

            # Facultatif : Supprimer les dossiers médicaux dont il est référent
            from app.models import MedicalRecord, Notification, Message
            records = MedicalRecord.query.filter_by(doctor_id=user.id).all()
            for record in records:
                db.session.delete(record)
            # Supprimer toutes ses notifications
            notifications = Notification.query.filter_by(user_id=user.id).all()
            for notif in notifications:
                db.session.delete(notif)
            # Supprimer les messages envoyés/reçus (optionnel selon logique métier)
            Message.query.filter((Message.sender_id==user.id) | (Message.recipient_id==user.id)).delete(synchronize_session=False)

        # --- Si le user est un PATIENT ---
        elif user.role == 'PATIENT':
            from app.models import MedicalRecord, Notification, Message
            # Supprimer tous ses dossiers médicaux
            records = MedicalRecord.query.filter_by(patient_id=user.id).all()
            for record in records:
                db.session.delete(record)
            # Supprimer toutes ses notifications
            notifications = Notification.query.filter_by(user_id=user.id).all()
            for notif in notifications:
                db.session.delete(notif)
            # Supprimer les messages envoyés/reçus (optionnel)
            Message.query.filter((Message.sender_id==user.id) | (Message.recipient_id==user.id)).delete(synchronize_session=False)

        # Tu pourrais faire pareil pour d'autres rôles s’il y a.

        db.session.delete(user)
        db.session.commit()
        flash("Utilisateur supprimé avec succès", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Erreur lors de la suppression : {str(e)}", "danger")

    return redirect(url_for('admin.dashboard'))


