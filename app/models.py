from flask import url_for
from app import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import login_manager
from datetime import datetime



class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(10), nullable=False)  # ADMIN, DOCTOR, PATIENT
    first_name = db.Column(db.String(64))
    last_name = db.Column(db.String(64))
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    specialty = db.Column(db.String(64))  # only for doctors
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'))  # only for patients
    pdf_path = db.Column(db.String(255), nullable=True)
    photo_path = db.Column(db.String(200), nullable=True)


    # Relations
    assigned_patients = db.relationship('User', 
                                      backref=db.backref('assigned_doctor', remote_side=[id]), 
                                      lazy='dynamic')
    
    # Ajout de la relation avec MedicalRecord (pour les patients)
    patient_records = db.relationship('MedicalRecord', 
                                    foreign_keys='MedicalRecord.patient_id',
                                    backref='patient_user',
                                    lazy='dynamic')
    
    # Ajout de la relation avec MedicalRecord (pour les médecins)
    doctor_records = db.relationship('MedicalRecord',
                                   foreign_keys='MedicalRecord.doctor_id',
                                   backref='doctor_user',
                                   lazy='dynamic')
    
    assigned_patients = db.relationship('User',
    backref=db.backref('assigned_doctor', remote_side=[id]),
    lazy='dynamic',
    cascade="all, delete-orphan"
)
    doctor_records = db.relationship(
    'MedicalRecord',
    foreign_keys='MedicalRecord.doctor_id',
    backref='doctor_user',
    lazy='dynamic',
    cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __repr__(self):
        return f'<User {self.email}>'
   


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class MedicalRecord(db.Model):
    __tablename__ = 'medical_records'

    id = db.Column(db.Integer, primary_key=True)

    # Liens utilisateur
    patient_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'))

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')  # pending/validated/rejected

    doctor_validation_date = db.Column(db.DateTime)  # Ajoutez ce champ
    is_doctor_validated = db.Column(db.Boolean, default=False)  # Ajoutez ce champ

    # Champs IA
    mri_image_path = db.Column(db.String(200))
    ai_score = db.Column(db.Float)
    ai_analysis = db.Column(db.String(100))
    is_urgent = db.Column(db.Boolean, default=False)

    # Infos du formulaire QCM (patient)
    age = db.Column(db.String(20))
    gender = db.Column(db.String(10))
    diabetes = db.Column(db.Boolean)
    hypertension = db.Column(db.Boolean)
    stroke = db.Column(db.Boolean)
    family_history = db.Column(db.Boolean)
    medication = db.Column(db.String(255))
    memory_loss = db.Column(db.String(20))
    disorientation = db.Column(db.String(20))
    planning_difficulty = db.Column(db.String(20))
    mood_change = db.Column(db.String(20))

    # Validation médicale (médecin)
    diagnosis = db.Column(db.String(100))         # ✔️ IA confirmée / ❌ infirmée / ⚠️ incertain
    stage = db.Column(db.String(50))              # Précoce / Modéré / Sévère
    doctor_notes = db.Column(db.Text)
    recommendations = db.Column(db.Text)
    status = db.Column(db.String(32), default='pending') 

    # Rapport PDF
    pdf_report_path = db.Column(db.String(200))

    # Fichier joint manuel (PDF/Word)
    additional_file_path = db.Column(db.String(200))

    def __repr__(self):
        return f"<MedicalRecord #{self.id} - Patient {self.patient_id}>"
    
    
class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('notifications', lazy='dynamic'))

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    attachment_path = db.Column(db.String(255))
    is_read = db.Column(db.Boolean, default=False)

    sender = db.relationship('User', foreign_keys=[sender_id], backref='messages_sent')
    recipient = db.relationship('User', foreign_keys=[recipient_id], backref='messages_received')