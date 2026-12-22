from app import create_app, db
app = create_app()

with app.app_context():
    from app.models import User, MedicalRecord, Notification
    print("Tables:", db.engine.table_names() if hasattr(db.engine, 'table_names') else db.inspect(db.engine).get_table_names())

    print("Users:", User.query.all())
    print("Medical Records:")
    for rec in MedicalRecord.query.all():
        print(rec.id, rec.patient_id, rec.doctor_id, rec.status)
    print("Notifications:")
    for notif in Notification.query.all():
        print(notif.id, notif.user_id, notif.message, notif.created_at)
