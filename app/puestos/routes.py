from datetime import date
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, abort,
)
from sqlalchemy.exc import SQLAlchemyError
from flask_login import login_required

from app.extensions import db
from app.models.puesto import Puesto
from app.models.contrato import Contrato

from app.puestos import puestos_bp


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _cargar_catalogos():
    return {
        "estados_puesto": [
            (1, "Activo"),
            (0, "Inactivo"),
        ]
    }


def _validar_puesto(form, puesto_id=None):
    errores = {}
    datos = {}

    nombre = (form.get("nombre_puesto") or "").strip()
    if not nombre:
        errores["nombre_puesto"] = "El nombre del puesto es obligatorio."
    elif len(nombre) > 35:
        errores["nombre_puesto"] = "El nombre no puede superar los 35 caracteres."
    else:
        datos["nombre_puesto"] = nombre

    descripcion = (form.get("descripcion_puesto") or "").strip()
    if len(descripcion) > 50:
        errores["descripcion_puesto"] = "La descripción no puede superar los 50 caracteres."
    datos["descripcion_puesto"] = descripcion or None

    estado = form.get("estado_puesto", type=int)
    datos["estado_puesto"] = estado if estado in (0, 1) else 1

    return errores, datos


# ---------------------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------------------
@puestos_bp.route("/", methods=["GET"])
# @login_required
def index():
    q = (request.args.get("q") or "").strip()
    estado = request.args.get("estado", type=int)

    query = Puesto.query

    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Puesto.nombre_puesto.ilike(like),
                Puesto.descripcion_puesto.ilike(like),
            )
        )
    if estado in (0, 1):
        query = query.filter(Puesto.estado_puesto == estado)

    puestos = query.order_by(Puesto.nombre_puesto).all()
    catalogos = _cargar_catalogos()

    return render_template(
        "puestos/index.html",
        puestos=puestos,
        q=q,
        estado=estado,
        estados_puesto=catalogos["estados_puesto"],
    )


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------
@puestos_bp.route("/create", methods=["GET", "POST"])
# @login_required
def create():
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_puesto(request.form)

        if not errores:
            try:
                puesto = Puesto(
                    nombre_puesto=datos["nombre_puesto"],
                    descripcion_puesto=datos["descripcion_puesto"],
                    estado_puesto=datos["estado_puesto"],
                    fecha_creacion_puesto=date.today(),
                )
                db.session.add(puesto)
                db.session.commit()

                flash("Puesto registrado correctamente.", "success")
                return redirect(url_for("puestos.show", puesto_id=puesto.puesto_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al guardar el puesto: {e}", "danger")
                errores["_general"] = "No se pudo guardar el puesto."

    catalogos = _cargar_catalogos()
    return render_template(
        "puestos/create.html",
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# EDIT
# ---------------------------------------------------------------------------
@puestos_bp.route("/<int:puesto_id>/edit", methods=["GET", "POST"])
# @login_required
def edit(puesto_id):
    puesto = db.session.get(Puesto, puesto_id) or abort(404)
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_puesto(request.form, puesto_id=puesto_id)

        if not errores:
            try:
                puesto.nombre_puesto = datos["nombre_puesto"]
                puesto.descripcion_puesto = datos["descripcion_puesto"]
                puesto.estado_puesto = datos["estado_puesto"]

                db.session.commit()
                flash("Puesto actualizado correctamente.", "success")
                return redirect(url_for("puestos.show", puesto_id=puesto.puesto_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al actualizar: {e}", "danger")
                errores["_general"] = "No se pudo actualizar el puesto."

    catalogos = _cargar_catalogos()
    return render_template(
        "puestos/edit.html",
        puesto=puesto,
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# SHOW
# ---------------------------------------------------------------------------
@puestos_bp.route("/<int:puesto_id>", methods=["GET"])
# @login_required
def show(puesto_id):
    puesto = db.session.get(Puesto, puesto_id) or abort(404)
    catalogos = _cargar_catalogos()

    # Traemos los contratos históricos asociados a este puesto
    contratos_asociados = Contrato.query.filter_by(puesto_id=puesto_id).all()

    return render_template(
        "puestos/show.html",
        puesto=puesto,
        contratos=contratos_asociados,
        **catalogos
    )


# ---------------------------------------------------------------------------
# TOGGLE ESTADO (Desactivar / Activar)
# ---------------------------------------------------------------------------
@puestos_bp.route("/<int:puesto_id>/toggle-estado", methods=["POST"])
# @login_required
def toggle_estado(puesto_id):
    puesto = db.session.get(Puesto, puesto_id) or abort(404)
    
    try:
        if puesto.estado_puesto == 1:
            puesto.estado_puesto = 0
            flash(f"El puesto '{puesto.nombre_puesto}' ha sido desactivado.", "warning")
        else:
            puesto.estado_puesto = 1
            flash(f"El puesto '{puesto.nombre_puesto}' ha sido reactivado.", "success")
            
        db.session.commit()
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"Error al cambiar el estado: {e}", "danger")
        
    return redirect(url_for("puestos.index"))