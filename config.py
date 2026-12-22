from datetime import timedelta
import os


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'votre-cle-secrete-tres-secure'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///alzheimer.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    # ------ Flask-Mail configuration ------
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USE_SSL = False
    MAIL_USERNAME = ''  
    MAIL_PASSWORD = ''  
    MAIL_DEFAULT_SENDER = 'portailmedicale@gmail.com'
