from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField
from wtforms.validators import DataRequired, Email, Length
from wtforms import RadioField, BooleanField, StringField, SubmitField
from wtforms.validators import DataRequired
from flask_wtf.file import FileField, FileAllowed


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Mot de passe', validators=[DataRequired()])
    submit = SubmitField('Se connecter')

class CreateDoctorForm(FlaskForm):
    first_name = StringField('Prénom', validators=[DataRequired()])
    last_name = StringField('Nom', validators=[DataRequired()])
    email = StringField('Email professionnel', validators=[DataRequired(), Email()])
    specialty = SelectField('Spécialité', choices=[('Neurologue', 'Neurologue'), ('Radiologue', 'Radiologue')])
    submit = SubmitField('Créer médecin')

class CreatePatientForm(FlaskForm):
    first_name = StringField('Prénom', validators=[DataRequired()])
    last_name = StringField('Nom', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    doctor_id = SelectField('Médecin assigné', coerce=int)
    submit = SubmitField('Créer patient')





class MRIUploadForm(FlaskForm):
    mri_image = FileField('IRM cérébrale (JPG/PNG)', validators=[
        FileAllowed(['jpg', 'jpeg', 'png'], 'Format accepté : jpg, png')
    ])

    # Bloc 1 — Infos personnelles (l'âge et le genre sont critiques)
    age = RadioField('Âge', choices=[
        ('<60', '< 60 ans'),
        ('60-75', '60-75 ans'),
        ('>75', '> 75 ans')
    ], validators=[DataRequired()])

    gender = RadioField('Genre', choices=[
        ('Homme', 'Homme'),
        ('Femme', 'Femme'),
        ('Autre', 'Autre')
    ], validators=[DataRequired()])

    # Bloc 2 — Antécédents médicaux
    diabetes = BooleanField('Diabète')
    hypertension = BooleanField('Hypertension')
    stroke = BooleanField('AVC / Traumatisme crânien')
    family_history = BooleanField("Antécédents familiaux d'Alzheimer")
    current_medication = StringField('Médicaments actuels (optionnel)')

    # Bloc 3 — Symptômes (QCM radio)
    memory_loss = RadioField('Perte de mémoire récente', choices=[
        ('Jamais', 'Jamais'), ('Parfois', 'Parfois'), ('Souvent', 'Souvent')
    ], validators=[DataRequired()])

    disorientation = RadioField('Désorientation temporelle/spatiale', choices=[
        ('Jamais', 'Jamais'), ('Parfois', 'Parfois'), ('Souvent', 'Souvent')
    ], validators=[DataRequired()])

    planning_difficulty = RadioField('Difficultés à planifier/résoudre', choices=[
        ('Jamais', 'Jamais'), ('Parfois', 'Parfois'), ('Souvent', 'Souvent')
    ], validators=[DataRequired()])

    mood_change = RadioField('Changements d’humeur', choices=[
        ('Jamais', 'Jamais'), ('Parfois', 'Parfois'), ('Souvent', 'Souvent')
    ], validators=[DataRequired()])

    submit = SubmitField('Soumettre pour analyse')


from flask_wtf import FlaskForm
from wtforms import RadioField, SelectField, TextAreaField, BooleanField, SubmitField
from flask_wtf.file import FileField, FileAllowed
from wtforms.validators import DataRequired

class MedicalValidationForm(FlaskForm):
    validation = RadioField('Validation du diagnostic IA', choices=[
        ('confirmed', '✅ Je confirme'),
        ('refused', '❌ Je réfute'),
        ('uncertain', '🟡 Résultats incertains')
    ], validators=[DataRequired()])

    stage = SelectField('Stade Alzheimer', choices=[
        ('Normal', 'Normal'),
        ('Mild', 'Léger'),
        ('Moderate', 'Modéré'),
        ('Severe', 'Sévère')
    ], validators=[DataRequired()])

    doctor_notes = TextAreaField('Commentaires du médecin')
    
    recommendations = BooleanField('Bilan neuropsychologique recommandé')
    reevaluation = BooleanField('Réévaluation dans 6 mois')
    treatment = BooleanField('Traitement médicamenteux')

    # ✅ Nouveau champ : rapport complémentaire Word/PDF
    report_pdf = FileField('Uploader un rapport PDF ou Word (optionnel)', validators=[
        FileAllowed(['pdf', 'doc', 'docx'], 'Seuls les fichiers PDF ou Word sont autorisés')
    ])

    submit = SubmitField('Valider et générer le rapport')

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length

class ForgotPasswordForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Envoyer')

class ResetPasswordForm(FlaskForm):
    password = PasswordField('Nouveau mot de passe', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Confirmer le mot de passe', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Réinitialiser')