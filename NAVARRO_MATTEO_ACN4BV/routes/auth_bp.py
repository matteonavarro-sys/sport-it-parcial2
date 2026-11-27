from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from sqlalchemy.exc import SQLAlchemyError
from authlib.integrations.flask_client import OAuth
from models import db, Usuario

auth_bp = Blueprint("auth", __name__)
oauth = OAuth()


def init_oauth(app):
    """Inicializa el cliente de Google OAuth con Authlib si las credenciales están configuradas."""
    oauth.init_app(app)
    client_id = app.config.get("GOOGLE_CLIENT_ID")
    client_secret = app.config.get("GOOGLE_CLIENT_SECRET")

    if client_id and client_secret:
        oauth.register(
            name="google",
            client_id=client_id,
            client_secret=client_secret,
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            client_kwargs={"scope": "openid email profile"},
        )


def login_requerido(vista):
    """Decorador para exigir sesión iniciada en rutas protegidas de Sport-IT."""
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Tenés que iniciar sesión para acceder a esta sección.", "warning")
            return redirect(url_for("auth.login"))
        return vista(*args, **kwargs)
    return envoltura


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "usuario_id" in session:
        return redirect(url_for("productos.listar"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Completá tu correo y contraseña.", "danger")
            return render_template("auth/login.html")

        try:
            usuario = Usuario.query.filter_by(email=email).first()
            if usuario and usuario.check_password(password):
                session["usuario_id"] = usuario.id
                session["usuario_nombre"] = usuario.nombre
                session["usuario_email"] = usuario.email
                flash(f"¡Bienvenido, {usuario.nombre}!", "success")
                return redirect(url_for("productos.listar"))

            flash("Correo o contraseña incorrectos.", "danger")
        except SQLAlchemyError as error:
            current_app.logger.error(f"Error en login clásico: {error}")
            flash("Ocurrió un error al consultar los usuarios.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/registro", methods=["POST"])
def registro():
    nombre = request.form.get("nombre", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not nombre or not email or len(password) < 6:
        flash("Completá nombre, correo válido y contraseña de al menos 6 caracteres.", "warning")
        return redirect(url_for("auth.login"))

    try:
        if Usuario.query.filter_by(email=email).first():
            flash("Ese correo ya está registrado.", "warning")
            return redirect(url_for("auth.login"))

        nuevo_usuario = Usuario(nombre=nombre, email=email, auth_provider="local")
        nuevo_usuario.set_password(password)
        db.session.add(nuevo_usuario)
        db.session.commit()

        session["usuario_id"] = nuevo_usuario.id
        session["usuario_nombre"] = nuevo_usuario.nombre
        session["usuario_email"] = nuevo_usuario.email
        flash("Cuenta creada e iniciaste sesión correctamente.", "success")
        return redirect(url_for("productos.listar"))
    except SQLAlchemyError as error:
        db.session.rollback()
        current_app.logger.error(f"Error al registrar usuario: {error}")
        flash("No se pudo crear el usuario por un error de base de datos.", "danger")
        return redirect(url_for("auth.login"))


@auth_bp.route("/login/google")
def login_google():
    google = oauth.create_client("google")
    if google is None:
        flash("Google OAuth aún no está configurado en las variables de entorno.", "warning")
        return redirect(url_for("auth.login"))

    try:
        redirect_uri = url_for("auth.callback_google", _external=True)
        return google.authorize_redirect(redirect_uri)
    except Exception as error:
        current_app.logger.error(f"Error al iniciar Google OAuth: {error}")
        flash("No se pudo conectar con Google en este momento.", "danger")
        return redirect(url_for("auth.login"))


@auth_bp.route("/auth/google/callback")
def callback_google():
    google = oauth.create_client("google")
    if google is None:
        flash("Google OAuth no está disponible.", "warning")
        return redirect(url_for("auth.login"))

    try:
        token = google.authorize_access_token()
        userinfo = token.get("userinfo") or google.userinfo()
        email = (userinfo.get("email") or "").strip().lower()
        nombre = (userinfo.get("name") or email.split("@")[0]).strip()

        if not email:
            flash("Google no devolvió un correo válido.", "danger")
            return redirect(url_for("auth.login"))

        usuario = Usuario.query.filter_by(email=email).first()
        if usuario is None:
            usuario = Usuario(nombre=nombre, email=email, auth_provider="google")
            db.session.add(usuario)
            db.session.commit()

        session["usuario_id"] = usuario.id
        session["usuario_nombre"] = usuario.nombre
        session["usuario_email"] = usuario.email
        flash(f"Sesión iniciada con Google como {usuario.nombre}.", "success")
        return redirect(url_for("productos.listar"))
    except Exception as error:
        db.session.rollback()
        current_app.logger.error(f"Error en callback de Google OAuth: {error}")
        flash("Falló la autenticación con Google.", "danger")
        return redirect(url_for("auth.login"))


@auth_bp.route("/logout")
@login_requerido
def logout():
    session.clear()
    flash("Cerraste sesión correctamente.", "info")
    return redirect(url_for("auth.login"))