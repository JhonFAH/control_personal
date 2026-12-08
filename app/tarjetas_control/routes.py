from datetime import datetime, date
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, abort,
)
from flask_login import login_required

from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models.tarjeta_control import TarjetaControl

from app.tarjetas_control import tarjetas_control_bp


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _cargar_catalogos():
    return {
        "estados_tarjeta": [
            (1, "Activo"),
            (0, "Inactivo"),
        ]
    }


def _validar_tarjeta(form, tarjeta_id=None):
    errores = {}
    datos = {}

    # UID RFID
    uid = (form.get("uid_rfid") or "").strip()
    if not uid:
        errores["uid_rfid"] = "El código UID RFID es obligatorio."
    elif len(uid) > 50:
        errores["uid_rfid"] = "El UID no puede tener más de 50 caracteres."
    else:
        # Validar que el UID no esté duplicado en otra tarjeta
        q = TarjetaControl.query.filter_by(uid_rfid=uid)
        if tarjeta_id:
            q = q.filter(TarjetaControl.tarjeta_control_id != tarjeta_id)
        
        if q.first():
            errores["uid_rfid"] = "Ya existe una tarjeta registrada con este UID RFID."
        else:
            datos["uid_rfid"] = uid

    # Estado
    estado = form.get("estado_tarjeta", type=int)
    datos["estado_tarjeta"] = estado if estado in (0, 1) else 1

    return errores, datos


# ---------------------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------------------
@tarjetas_control_bp.route("/", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def index():
    q = (request.args.get("q") or "").strip()
    estado = request.args.get("estado", type=int)

    query = TarjetaControl.query

    if q:
        like = f"%{q}%"
        query = query.filter(TarjetaControl.uid_rfid.ilike(like))
    
    if estado in (0, 1):
        query = query.filter(TarjetaControl.estado_tarjeta == estado)

    tarjetas = query.order_by(TarjetaControl.fecha_registro_tarjeta.desc()).all()
    catalogos = _cargar_catalogos()

    return render_template(
        "tarjetas_control/index.html",
        tarjetas=tarjetas,
        q=q,
        estado=estado,
        estados_tarjeta=catalogos["estados_tarjeta"],
    )


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------
@tarjetas_control_bp.route("/create", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def create():
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_tarjeta(request.form)

        if not errores:
            try:
                tarjeta = TarjetaControl(
                    uid_rfid=datos["uid_rfid"],
                    estado_tarjeta=datos["estado_tarjeta"],
                    fecha_registro_tarjeta=datetime.now() # Usamos datetime.now() para hora local
                )
                db.session.add(tarjeta)
                db.session.commit()

                flash("Tarjeta de control registrada correctamente.", "success")
                return redirect(url_for("tarjetas_control.show", tarjeta_id=tarjeta.tarjeta_control_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al registrar la tarjeta: {e}", "danger")
                errores["_general"] = "No se pudo registrar la tarjeta."

    catalogos = _cargar_catalogos()
    return render_template(
        "tarjetas_control/create.html",
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# EDIT
# ---------------------------------------------------------------------------
@tarjetas_control_bp.route("/<int:tarjeta_id>/edit", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def edit(tarjeta_id):
    tarjeta = db.session.get(TarjetaControl, tarjeta_id) or abort(404)
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_tarjeta(request.form, tarjeta_id=tarjeta_id)

        if not errores:
            try:
                tarjeta.uid_rfid = datos["uid_rfid"]
                tarjeta.estado_tarjeta = datos["estado_tarjeta"]

                db.session.commit()
                flash("Tarjeta actualizada correctamente.", "success")
                return redirect(url_for("tarjetas_control.show", tarjeta_id=tarjeta.tarjeta_control_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al actualizar: {e}", "danger")
                errores["_general"] = "No se pudo actualizar la tarjeta."

    catalogos = _cargar_catalogos()
    return render_template(
        "tarjetas_control/edit.html",
        tarjeta=tarjeta,
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# SHOW
# ---------------------------------------------------------------------------
@tarjetas_control_bp.route("/<int:tarjeta_id>", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def show(tarjeta_id):
    tarjeta = db.session.get(TarjetaControl, tarjeta_id) or abort(404)
    catalogos = _cargar_catalogos()

    return render_template(
        "tarjetas_control/show.html",
        tarjeta=tarjeta,
        **catalogos
    )


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
@tarjetas_control_bp.route("/<int:tarjeta_id>/delete", methods=["POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def delete(tarjeta_id):
    tarjeta = db.session.get(TarjetaControl, tarjeta_id) or abort(404)
    try:
        # NOTA: Si la tarjeta ya tiene asistencias o está asignada a un empleado,
        # la base de datos podría bloquear el borrado por integridad referencial.
        db.session.delete(tarjeta)
        db.session.commit()
        flash("Tarjeta eliminada.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash("No se puede eliminar la tarjeta porque tiene asistencias o empleados asignados.", "danger")
    return redirect(url_for("tarjetas_control.index"))