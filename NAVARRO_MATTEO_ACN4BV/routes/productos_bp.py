import requests
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from sqlalchemy.exc import SQLAlchemyError
from models import db, Producto
from .auth_bp import login_requerido

productos_bp = Blueprint("productos", __name__)


def obtener_cotizacion_dolar():
    """Consulta una API pública externa con manejo de errores try-except."""
    try:
        respuesta = requests.get("https://dolarapi.com/v1/dolares/blue", timeout=5)
        respuesta.raise_for_status()
        datos = respuesta.json()
        return {
            "disponible": True,
            "compra": datos.get("compra"),
            "venta": datos.get("venta"),
        }
    except requests.RequestException as error:
        current_app.logger.warning(f"No se pudo consultar la API externa de cotización: {error}")
        return {
            "disponible": False,
            "compra": None,
            "venta": None,
        }


@productos_bp.route("/")
def inicio():
    return redirect(url_for("productos.listar"))


@productos_bp.route("/productos")
@login_requerido
def listar():
    categoria_filtro = request.args.get("categoria", "").strip()
    id_buscar = request.args.get("id_buscar", "").strip()

    try:
        consulta = Producto.query

        if categoria_filtro:
            consulta = consulta.filter(Producto.categoria.ilike(f"%{categoria_filtro}%"))

        if id_buscar:
            if id_buscar.isdigit():
                consulta = consulta.filter(Producto.id == int(id_buscar))
            else:
                flash("El ID a buscar debe ser un número entero positivo.", "warning")

        productos = consulta.order_by(Producto.id.asc()).all()
        valor_total_inventario = sum(p.valor_inventario for p in productos)
        cotizacion = obtener_cotizacion_dolar()

        return render_template(
            "productos/lista.html",
            productos=productos,
            valor_total_inventario=round(valor_total_inventario, 2),
            categoria_filtro=categoria_filtro,
            id_buscar=id_buscar,
            cotizacion=cotizacion,
        )
    except SQLAlchemyError as error:
        current_app.logger.error(f"Error al listar productos: {error}")
        flash("Ocurrió un error al consultar los productos en la base de datos.", "danger")
        return render_template(
            "productos/lista.html",
            productos=[],
            valor_total_inventario=0.0,
            categoria_filtro="",
            id_buscar="",
            cotizacion={"disponible": False, "compra": None, "venta": None},
        )


@productos_bp.route("/productos/nuevo", methods=["GET", "POST"])
@login_requerido
def nuevo():
    if request.method == "POST":
        id_raw = request.form.get("id", "").strip()
        nombre = request.form.get("nombre", "").strip()
        categoria = request.form.get("categoria", "").strip()
        precio_raw = request.form.get("precio", "").strip().replace(",", ".")
        stock_raw = request.form.get("stock", "").strip()

        if not id_raw.isdigit() or int(id_raw) <= 0:
            flash("El ID debe ser un número entero positivo.", "danger")
            return render_template("productos/nuevo.html")

        if not nombre or not categoria:
            flash("Completá el nombre y la categoría del producto.", "danger")
            return render_template("productos/nuevo.html")

        if not stock_raw.isdigit():
            flash("El stock debe ser un número entero positivo.", "danger")
            return render_template("productos/nuevo.html")

        try:
            id_prod = int(id_raw)
            precio_prod = float(precio_raw)
            stock_prod = int(stock_raw)

            if precio_prod <= 0:
                flash("El precio debe ser mayor a 0.", "danger")
                return render_template("productos/nuevo.html")

            if db.session.get(Producto, id_prod) is not None:
                flash(f"Ya existe un producto registrado con el ID {id_prod}.", "warning")
                return render_template("productos/nuevo.html")

            producto = Producto(
                id=id_prod,
                nombre=nombre,
                categoria=categoria,
                precio=precio_prod,
                stock=stock_prod,
            )
            db.session.add(producto)
            db.session.commit()
            flash(f"Producto '{nombre}' (ID {id_prod}) agregado con éxito.", "success")
            return redirect(url_for("productos.listar"))

        except ValueError:
            flash("Ingresá un precio numérico válido (ej. 85000.00).", "danger")
        except SQLAlchemyError as error:
            db.session.rollback()
            current_app.logger.error(f"Error al crear producto: {error}")
            flash("No se pudo guardar el producto en SQLite.", "danger")

    return render_template("productos/nuevo.html")


@productos_bp.route("/productos/<int:producto_id>")
@login_requerido
def detalle(producto_id):
    try:
        producto = db.session.get(Producto, producto_id)
        if producto is None:
            flash(f"No se encontró ningún producto con el ID {producto_id}.", "warning")
            return redirect(url_for("productos.listar"))
        return render_template("productos/detalle.html", producto=producto)
    except SQLAlchemyError as error:
        current_app.logger.error(f"Error al buscar producto {producto_id}: {error}")
        flash("Error al consultar el producto.", "danger")
        return redirect(url_for("productos.listar"))


@productos_bp.route("/productos/<int:producto_id>/stock", methods=["POST"])
@login_requerido
def actualizar_stock(producto_id):
    nuevo_stock_raw = request.form.get("stock", "").strip()

    if not nuevo_stock_raw.isdigit():
        flash("El nuevo stock debe ser un número entero positivo.", "danger")
        return redirect(url_for("productos.detalle", producto_id=producto_id))

    try:
        producto = db.session.get(Producto, producto_id)
        if producto is None:
            flash(f"No se encontró ningún producto con el ID {producto_id}.", "warning")
            return redirect(url_for("productos.listar"))

        producto.stock = int(nuevo_stock_raw)
        db.session.commit()
        flash(f"Stock de '{producto.nombre}' actualizado a {producto.stock} unidades.", "success")
    except SQLAlchemyError as error:
        db.session.rollback()
        current_app.logger.error(f"Error al actualizar stock del producto {producto_id}: {error}")
        flash("No se pudo actualizar el stock.", "danger")

    return redirect(url_for("productos.detalle", producto_id=producto_id))


@productos_bp.route("/productos/<int:producto_id>/editar", methods=["POST"])
@login_requerido
def editar(producto_id):
    nombre = request.form.get("nombre", "").strip()
    categoria = request.form.get("categoria", "").strip()
    precio_raw = request.form.get("precio", "").strip().replace(",", ".")
    stock_raw = request.form.get("stock", "").strip()

    if not nombre or not categoria:
        flash("El nombre y la categoría no pueden quedar vacíos.", "danger")
        return redirect(url_for("productos.detalle", producto_id=producto_id))

    if not stock_raw.isdigit():
        flash("El stock debe ser un número entero positivo.", "danger")
        return redirect(url_for("productos.detalle", producto_id=producto_id))

    try:
        precio_prod = float(precio_raw)
        stock_prod = int(stock_raw)

        if precio_prod <= 0:
            flash("El precio debe ser mayor a 0.", "danger")
            return redirect(url_for("productos.detalle", producto_id=producto_id))

        producto = db.session.get(Producto, producto_id)
        if producto is None:
            flash(f"No se encontró ningún producto con el ID {producto_id}.", "warning")
            return redirect(url_for("productos.listar"))

        producto.nombre = nombre
        producto.categoria = categoria
        producto.precio = precio_prod
        producto.stock = stock_prod
        db.session.commit()

        flash(f"Producto '{producto.nombre}' actualizado correctamente.", "success")
    except ValueError:
        flash("Ingresá un precio numérico válido (ej. 85000.00).", "danger")
    except SQLAlchemyError as error:
        db.session.rollback()
        current_app.logger.error(f"Error al editar producto {producto_id}: {error}")
        flash("No se pudieron guardar los cambios en la base de datos.", "danger")

    return redirect(url_for("productos.detalle", producto_id=producto_id))


@productos_bp.route("/productos/<int:producto_id>/eliminar", methods=["POST"])
@login_requerido
def eliminar(producto_id):
    try:
        producto = db.session.get(Producto, producto_id)
        if producto is None:
            flash(f"No se encontró ningún producto con el ID {producto_id}.", "warning")
            return redirect(url_for("productos.listar"))

        nombre = producto.nombre
        db.session.delete(producto)
        db.session.commit()
        flash(f"Producto '{nombre}' (ID {producto_id}) eliminado correctamente.", "success")
    except SQLAlchemyError as error:
        db.session.rollback()
        current_app.logger.error(f"Error al eliminar producto {producto_id}: {error}")
        flash("No se pudo eliminar el producto.", "danger")

    return redirect(url_for("productos.listar"))


@productos_bp.route("/productos/<int:producto_id>/pagar-mp", methods=["POST"])
@login_requerido
def pagar_mercado_pago(producto_id):
    """Prepara una preferencia de pago con Mercado Pago usando token desde variables de entorno."""
    access_token = current_app.config.get("MP_ACCESS_TOKEN", "").strip()

    try:
        producto = db.session.get(Producto, producto_id)
        if producto is None:
            flash("Producto no encontrado.", "warning")
            return redirect(url_for("productos.listar"))

        if producto.stock <= 0:
            flash("No hay stock disponible para iniciar el pago.", "warning")
            return redirect(url_for("productos.detalle", producto_id=producto_id))

        if not access_token:
            flash("Configurá MP_ACCESS_TOKEN en tu .env o variables de Render para generar el link de Mercado Pago.", "warning")
            return redirect(url_for("productos.detalle", producto_id=producto_id))

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "items": [
                {
                    "title": producto.nombre,
                    "quantity": 1,
                    "unit_price": float(producto.precio),
                    "currency_id": "ARS",
                }
            ]
        }

        respuesta = requests.post(
            "https://api.mercadopago.com/checkout/preferences",
            json=payload,
            headers=headers,
            timeout=8,
        )
        respuesta.raise_for_status()
        preferencia = respuesta.json()
        checkout_url = preferencia.get("init_point") or preferencia.get("sandbox_init_point")

        if checkout_url:
            return redirect(checkout_url)

        flash("Mercado Pago respondió sin enlace de checkout.", "warning")
    except requests.RequestException as error:
        current_app.logger.error(f"Error al crear preferencia en Mercado Pago: {error}")
        flash("No se pudo conectar con Mercado Pago.", "danger")
    except SQLAlchemyError as error:
        current_app.logger.error(f"Error de base de datos en pago MP: {error}")
        flash("Error al consultar el producto para el pago.", "danger")

    return redirect(url_for("productos.detalle", producto_id=producto_id))