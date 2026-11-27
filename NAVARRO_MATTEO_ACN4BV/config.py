import os
from dotenv import load_dotenv

# Carga variables desde .env si existe (útil en desarrollo local)
load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "clave-por-defecto-cambiar-en-produccion")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///sport_it.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Configuración para Google OAuth (Authlib)
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")

    # Configuración para consumo de API externa / Mercado Pago
    MP_ACCESS_TOKEN = os.getenv("MP_ACCESS_TOKEN", "")
    MP_PRODUCCION = os.getenv("MP_PRODUCCION", "False").lower() == "true"
    BASE_URL = os.getenv("BASE_URL", "")