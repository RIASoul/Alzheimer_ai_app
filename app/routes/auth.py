from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_user, logout_user, current_user
from app.forms import LoginForm
from app.models import User
from app import db
from app.utils.emailauth import send_password_changed_email

auth_bp = Blueprint('auth', __name__)

# -------------------- PAGE DE LOGIN --------------------
@auth_bp.route('/', methods=['GET', 'POST'])
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(f"{current_user.role.lower()}.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for(f"{user.role.lower()}.dashboard"))
        flash('Email ou mot de passe incorrect', 'danger')
    return render_template('login.html', form=form)

@auth_bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

# ---------------- MOT DE PASSE OUBLIE -------------------
@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email.lower()).first()
        if not user:
            flash("Si cet email existe, un formulaire de réinitialisation va apparaître.", "info")
            return render_template('auth/forgot_password.html')
        # Affiche le formulaire pour entrer le nouveau mot de passe
        return render_template('auth/forgot_password.html', show_reset=True, user_email=user.email)
    return render_template('auth/forgot_password.html')

@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    email = request.form.get('email')
    new_password = request.form.get('new_password')
    confirm = request.form.get('confirm_password')
    user = User.query.filter_by(email=email.lower()).first()
    if not user:
        flash("Erreur : utilisateur introuvable.", "danger")
        return redirect(url_for('auth.forgot_password'))
    if new_password != confirm:
        flash("Les mots de passe ne correspondent pas.", "warning")
        return render_template('auth/forgot_password.html', show_reset=True, user_email=email)
    user.set_password(new_password)
    db.session.commit()
    send_password_changed_email(user, new_password)
    flash("Votre mot de passe a été changé. Vérifiez votre email.", "success")
    return redirect(url_for('auth.login'))
