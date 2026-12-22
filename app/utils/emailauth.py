from flask_mail import Message
from app import mail

def send_password_changed_email(user, new_password):
    msg = Message(
        subject="Votre mot de passe a été modifié - Portail Médical",
        recipients=[user.email]
    )
    msg.html = f"""
    <div style="font-family:Arial,sans-serif;max-width:540px;margin:0 auto;padding:20px;background:#f7fafc;border-radius:18px;">
        <h2 style="color:#ef4444;">Modification de mot de passe</h2>
        <p>
            Bonjour <b>{user.first_name}</b>,<br><br>
            Votre mot de passe a bien été modifié sur le <b>Portail Médical</b>.<br>
            <b>Nouveau mot de passe&nbsp;:</b>
            <span style="color:#0ea779;font-weight:bold;">{new_password}</span>
        </p>
        <div style="margin:18px 0 10px 0; padding:13px; background:#e0f7fa; border-radius:12px; color:#2563eb; font-size:1.08em;">
            <b>Pour des raisons de sécurité, pensez à le conserver précieusement et à ne pas le communiquer.</b>
        </div>
        <p style="color:#64748b; margin-top:23px;">
            Si vous n'êtes pas à l’origine de cette modification, contactez immédiatement le support.<br>
            <i style="font-size:0.98em; color:#aab6c8;">(Ceci est un mail automatique, merci de ne pas y répondre.)</i>
        </p>
        <div style="margin-top:36px; text-align:center; font-size:0.92em; color:#a0aec0;">
            <img src="https://cdn-icons-png.flaticon.com/512/3068/3068339.png" style="width:54px; margin-bottom:7px;"><br>
            &copy; 2025 Portail Médical
        </div>
    </div>
    """
    mail.send(msg)
