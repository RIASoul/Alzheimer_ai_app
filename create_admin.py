from app import create_app, db
from app.models import User
from werkzeug.security import generate_password_hash

app = create_app()
with app.app_context():
    admin_email = "admin@hospital.com"
    existing = User.query.filter_by(email=admin_email).first()

    if existing:
        print("🟡 Un utilisateur existe déjà avec cet email.")
    else:
        admin = User(
            email=admin_email,
            first_name="Admin",
            last_name="Principal",
            role="ADMIN"
        )
        admin.password_hash = generate_password_hash("admin123")
        db.session.add(admin)
        db.session.commit()
        print("✅ Compte admin créé avec succès.")
