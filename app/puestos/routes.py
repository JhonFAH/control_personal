
# Importamos las herramientas necesarias de Flask.
from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash
)
from flask_login import login_required

# Importamos datetime para registrar automáticamente la fecha de creación.
from datetime import datetime

# Importamos el objeto db para trabajar con la base de datos.
from app.extensions import db

# Importamos el modelo Puesto.
from app.models.puesto import Puesto

# Importamos el Blueprint del módulo.
from app.puestos import puestos_bp


# ============================================================
# LISTAR PUESTOS
# ============================================================

@puestos_bp.route("/")
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def index():

    # Consultamos todos los puestos, ordenados por su identificador.
    puestos = Puesto.query.order_by(
        Puesto.puesto_id.desc()
    ).all()

    # Enviamos los puestos a la plantilla index.html.
    return render_template(
        "puestos/index.html",
        puestos=puestos
    )


# ============================================================
# REGISTRAR PUESTO
# ============================================================

@puestos_bp.route("/create", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def create():

    # Comprobamos si se recibió el formulario.
    if request.method == "POST":

        # Obtenemos los datos enviados por el formulario.
        nombre_puesto = request.form.get(
            "nombre_puesto", ""
        ).strip()

        descripcion_puesto = request.form.get(
            "descripcion_puesto", ""
        ).strip()

        # Diccionario para almacenar errores de validación.
        errores = {}

        # Validamos que el nombre no esté vacío.
        if not nombre_puesto:
            errores["nombre_puesto"] = "El nombre del puesto es obligatorio."

        # Validamos la longitud del nombre.
        elif len(nombre_puesto) > 35:
            errores["nombre_puesto"] = "El nombre no puede superar los 35 caracteres."

        # Validamos la longitud de la descripción.
        if len(descripcion_puesto) > 50:
            errores["descripcion_puesto"] = "La descripción no puede superar los 50 caracteres."

        # Comprobamos si ya existe un puesto con el mismo nombre.
        if nombre_puesto:

            puesto_existente = Puesto.query.filter(
                db.func.lower(Puesto.nombre_puesto) == nombre_puesto.lower()
            ).first()

            if puesto_existente:
                errores["nombre_puesto"] = "Ya existe un puesto con ese nombre."

        # Si existen errores, mostramos nuevamente el formulario.
        if errores:

            return render_template(
                "puestos/create.html",
                errores=errores
            )

        # Creamos el nuevo objeto Puesto.
        nuevo_puesto = Puesto(
            nombre_puesto=nombre_puesto,
            descripcion_puesto=descripcion_puesto or None,
            estado_puesto=1,
            fecha_creacion_puesto=datetime.now().date()
        )

        try:

            # Guardamos el nuevo puesto en la base de datos.
            db.session.add(nuevo_puesto)
            db.session.commit()

            flash("El puesto se registró correctamente.", "success")

            return redirect(url_for("puestos.index"))

        except Exception:

            # Cancelamos los cambios si ocurre algún error.
            db.session.rollback()

            flash("Ocurrió un error al registrar el puesto.", "danger")

    # Si es GET, mostramos el formulario vacío.
    return render_template(
        "puestos/create.html",
        errores={}
    )


# ============================================================
# VER DETALLES DE UN PUESTO
# ============================================================

@puestos_bp.route("/<int:puesto_id>")
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def show(puesto_id):

    # Buscamos el puesto por su identificador.
    # Si no existe, Flask devuelve un error 404.
    puesto = db.get_or_404(Puesto, puesto_id)

    # Enviamos el puesto a la plantilla show.html.
    return render_template(
        "puestos/show.html",
        puesto=puesto
    )


# ============================================================
# EDITAR PUESTO
# ============================================================

@puestos_bp.route("/<int:puesto_id>/edit", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def edit(puesto_id):

    # Buscamos el puesto que queremos modificar.
    puesto = db.get_or_404(Puesto, puesto_id)

    # No permitimos editar puestos que ya están inactivos.
    if puesto.estado_puesto == 0:

        flash("No se puede editar un puesto inactivo.", "warning")

        return redirect(url_for("puestos.index"))

    # Comprobamos si se recibió el formulario.
    if request.method == "POST":

        # Obtenemos los nuevos datos.
        nombre_puesto = request.form.get(
            "nombre_puesto", ""
        ).strip()

        descripcion_puesto = request.form.get(
            "descripcion_puesto", ""
        ).strip()

        # Diccionario de errores.
        errores = {}

        # Validamos el nombre.
        if not nombre_puesto:
            errores["nombre_puesto"] = "El nombre del puesto es obligatorio."

        elif len(nombre_puesto) > 35:
            errores["nombre_puesto"] = "El nombre no puede superar los 35 caracteres."

        # Validamos la descripción.
        if len(descripcion_puesto) > 50:
            errores["descripcion_puesto"] = "La descripción no puede superar los 50 caracteres."

        # Comprobamos que no exista otro puesto con el mismo nombre.
        if nombre_puesto:

            puesto_existente = Puesto.query.filter(
                db.func.lower(Puesto.nombre_puesto) == nombre_puesto.lower(),
                Puesto.puesto_id != puesto_id
            ).first()

            if puesto_existente:
                errores["nombre_puesto"] = "Otro puesto ya utiliza ese nombre."

        # Si existen errores, mostramos nuevamente el formulario.
        if errores:

            return render_template(
                "puestos/edit.html",
                puesto=puesto,
                errores=errores
            )

        try:

            # Actualizamos los datos del puesto.
            puesto.nombre_puesto = nombre_puesto

            puesto.descripcion_puesto = (
                descripcion_puesto or None
            )

            # Guardamos los cambios.
            db.session.commit()

            flash("El puesto se actualizó correctamente.", "success")

            return redirect(
                url_for("puestos.index")
            )

        except Exception:

            # Deshacemos los cambios si ocurre un error.
            db.session.rollback()

            flash("Ocurrió un error al actualizar el puesto.", "danger")

    # Si es GET, mostramos el formulario con los datos actuales.
    return render_template(
        "puestos/edit.html",
        puesto=puesto,
        errores={}
    )


# ============================================================
# DESACTIVAR PUESTO (BAJA LÓGICA)
# ============================================================

@puestos_bp.route("/<int:puesto_id>/desactivar", methods=["POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def desactivar(puesto_id):

    # Buscamos el puesto.
    puesto = db.get_or_404(Puesto, puesto_id)

    # Comprobamos si ya está inactivo.
    if puesto.estado_puesto == 0:

        flash("El puesto ya se encuentra inactivo.", "warning")

        return redirect(url_for("puestos.index"))

    try:

        # Cambiamos el estado a 0 (inactivo).
        puesto.estado_puesto = 0

        # Guardamos el cambio.
        db.session.commit()

        flash("El puesto se desactivó correctamente.", "success")

    except Exception:

        # Cancelamos los cambios si ocurre un error.
        db.session.rollback()

        flash("Ocurrió un error al desactivar el puesto.", "danger")

    return redirect(url_for("puestos.index"))
