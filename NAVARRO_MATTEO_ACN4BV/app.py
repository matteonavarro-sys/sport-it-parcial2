import os
from flask import Flask, render_template
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.middleware.proxy_fix import ProxyFix
from config import Config
from models import db, Producto, Usuario

PRODUCTOS_INICIALES = [
    {
        "id": 101,
        "nombre": "Zapatillas Running Ultra",
        "categoria": "Calzado",
        "precio": 85000.0,
        "stock": 15,
    },
    {
        "id": 102,
        "nombre": "Camiseta Térmica Fit",
        "categoria": "Indumentaria",
        "precio": 22000.5,
        "stock": 30,
    },
    {
        "id": 103,
        "nombre": "Pelota de Fútbol Profesional",
        "categoria": "Accesorios",
        "precio": 45000.0,
        "stock": 10,
    },
]


def cargar_datos_iniciales():
    """Inserta los productos iniciales y un usuario local de prueba si aún no existen."""
    try:
        for item in PRODUCTOS_INICIALES:
            existe = Producto.query.get(item["id"])
            if existe is None:
                db.session.add(Producto(**item))

        email_demo = "admin@sportit.local"
        if Usuario.query.filter_by(email=email_demo).first() is None:
            usuario_demo = Usuario(
                nombre="Administrador Sport-IT",
                email=email_demo,
                auth_provider="local",
            )
            usuario_demo.set_password("SportIT2026")
            db.session.add(usuario_demo)

        db.session.commit()
    except SQLAlchemyError as error:
        db.session.rollback()
        print(f"[Error SQLAlchemy al cargar datos iniciales]: {error}")


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Necesario detrás del proxy HTTPS de Render para URLs externas y OAuth
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

    db.init_app(app)

    from routes.auth_bp import auth_bp, init_oauth
    from routes.productos_bp import productos_bp

    init_oauth(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(productos_bp)

    with app.app_context():
        try:
            db.create_all()
            cargar_datos_iniciales()
        except SQLAlchemyError as error:
            print(f"[Error SQLAlchemy al iniciar la base de datos]: {error}")

    @app.errorhandler(404)
    def error_404(error):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def error_500(error):
        return render_template("500.html"), 500

    return app


app = create_app()

if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    app.run(debug=debug)