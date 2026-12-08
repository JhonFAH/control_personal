from datetime import date, datetime
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, abort,
)
from sqlalchemy.exc import SQLAlchemyError
from flask_login import login_required

from app.extensions import db
from app.models.empleado_tarjeta import EmpleadoTarjeta
from app.models.empleado import Empleado
from app.models.tarjeta_control import TarjetaControl

from app.empleados_tarjetas import empleados_tarjetas_bp


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _cargar_catalogos():
    return {
        "empleados": Empleado.query.order_by(
            Empleado.apellido_pat, Empleado.apellido_mat, Empleado.nombre_emp
        ).all(),
        "tarjetas": TarjetaControl.query.filter_by(estado_tarjeta=1).order_by(TarjetaControl.uid_rfid).all(),
    }


def _parse_datetime(valor):
    """Parsea un string de HTML5 datetime-local (YYYY-MM-DDTHH:MM) a datetime de Python."""
    if not valor:
        return None
    try:
        return datetime.strptime(valor, "%Y-%m-%dT%H:%M")
    except ValueError:
        return None


def _validar_asignacion(form, asignacion_id=None):
    errores = {}
    datos = {}

    empleado_id = form.get("empleado_id", type=int)
    if not empleado_id:
        errores["empleado_id"] = "Debes seleccionar un empleado."
    else:
        datos["empleado_id"] = empleado_id

    tarjeta_id = form.get("tarjeta_control_id", type=int)
    if not tarjeta_id:
        errores["tarjeta_control_id"] = "Debes seleccionar una tarjeta."
    else:
        datos["tarjeta_control_id"] = tarjeta_id

    fecha_asignacion = _parse_datetime(form.get("fecha_asignacion_tarjeta"))
    if not fecha_asignacion:
        errores["fecha_asignacion_tarjeta"] = "La fecha de asignación es obligatoria."
    else:
        datos["fecha_asignacion_tarjeta"] = fecha_asignacion

    fecha_baja = _parse_datetime(form.get("fecha_baja_tarjeta"))
    if fecha_baja and fecha_asignacion and fecha_baja < fecha_asignacion:
        errores["fecha_baja_tarjeta"] = "La fecha de baja no puede ser anterior a la asignación."
    datos["fecha_baja_tarjeta"] = fecha_baja

    # REGLA DE NEGOCIO 1: Un empleado no puede tener dos tarjetas activas al mismo tiempo
    if datos.get("empleado_id") and fecha_asignacion:
        q = EmpleadoTarjeta.query.filter(
            EmpleadoTarjeta.empleado_id == datos["empleado_id"],
            EmpleadoTarjeta.fecha_asignacion_tarjeta <= (fecha_baja or datetime.max),
            db.or_(
                EmpleadoTarjeta.fecha_baja_tarjeta.is_(None),
                EmpleadoTarjeta.fecha_baja_tarjeta >= fecha_asignacion,
            ),
        )
        if asignacion_id:
            q = q.filter(EmpleadoTarjeta.empleado_tarjeta_id != asignacion_id)
        if q.first():
            errores["empleado_id"] = "El empleado ya tiene una tarjeta asignada que se solapa con estas fechas."

    # REGLA DE NEGOCIO 2: Una tarjeta no puede estar asignada a dos empleados al mismo tiempo
    if datos.get("tarjeta_control_id") and fecha_asignacion:
        q2 = EmpleadoTarjeta.query.filter(
            EmpleadoTarjeta.tarjeta_control_id == datos["tarjeta_control_id"],
            EmpleadoTarjeta.fecha_asignacion_tarjeta <= (fecha_baja or datetime.max),
            db.or_(
                EmpleadoTarjeta.fecha_baja_tarjeta.is_(None),
                EmpleadoTarjeta.fecha_baja_tarjeta >= fecha_asignacion,
            ),
        )
        if asignacion_id:
            q2 = q2.filter(EmpleadoTarjeta.empleado_tarjeta_id != asignacion_id)
        if q2.first():
            errores["tarjeta_control_id"] = "Esta tarjeta ya está asignada a otro empleado en ese rango de fechas."

    return errores, datos


# ---------------------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------------------
@empleados_tarjetas_bp.route("/", methods=["GET"])
@login_required
def index():
    q = (request.args.get("q") or "").strip()
    
    query = EmpleadoTarjeta.query.join(Empleado).join(TarjetaControl)

    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Empleado.nombre_emp.ilike(like),
                Empleado.apellido_pat.ilike(like),
                Empleado.apellido_mat.ilike(like),
                TarjetaControl.uid_rfid.ilike(like),
            )
        )

    asignaciones = query.order_by(EmpleadoTarjeta.fecha_asignacion_tarjeta.desc()).all()

    return render_template(
        "empleados_tarjetas/index.html",
        asignaciones=asignaciones,
        q=q,
        hoy=datetime.now()
    )


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------
@empleados_tarjetas_bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_asignacion(request.form)

        if not errores:
            try:
                asignacion = EmpleadoTarjeta(
                    empleado_id=datos["empleado_id"],
                    tarjeta_control_id=datos["tarjeta_control_id"],
                    fecha_asignacion_tarjeta=datos["fecha_asignacion_tarjeta"],
                    fecha_baja_tarjeta=datos["fecha_baja_tarjeta"],
                )
                db.session.add(asignacion)
                db.session.commit()

                flash("Tarjeta asignada al empleado correctamente.", "success")
                return redirect(url_for("empleados_tarjetas.show", asignacion_id=asignacion.empleado_tarjeta_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al asignar la tarjeta: {e}", "danger")
                errores["_general"] = "No se pudo registrar la asignación."

    catalogos = _cargar_catalogos()
    return render_template(
        "empleados_tarjetas/create.html",
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# EDIT
# ---------------------------------------------------------------------------
@empleados_tarjetas_bp.route("/<int:asignacion_id>/edit", methods=["GET", "POST"])
@login_required
def edit(asignacion_id):
    asignacion = db.session.get(EmpleadoTarjeta, asignacion_id) or abort(404)
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_asignacion(request.form, asignacion_id=asignacion_id)

        if not errores:
            try:
                asignacion.empleado_id = datos["empleado_id"]
                asignacion.tarjeta_control_id = datos["tarjeta_control_id"]
                asignacion.fecha_asignacion_tarjeta = datos["fecha_asignacion_tarjeta"]
                asignacion.fecha_baja_tarjeta = datos["fecha_baja_tarjeta"]

                db.session.commit()
                flash("Asignación actualizada correctamente.", "success")
                return redirect(url_for("empleados_tarjetas.show", asignacion_id=asignacion.empleado_tarjeta_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al actualizar: {e}", "danger")
                errores["_general"] = "No se pudo actualizar la asignación."

    catalogos = _cargar_catalogos()
    return render_template(
        "empleados_tarjetas/edit.html",
        asignacion=asignacion,
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# SHOW
# ---------------------------------------------------------------------------
@empleados_tarjetas_bp.route("/<int:asignacion_id>", methods=["GET"])
@login_required
def show(asignacion_id):
    asignacion = db.session.get(EmpleadoTarjeta, asignacion_id) or abort(404)
    catalogos = _cargar_catalogos()

    return render_template(
        "empleados_tarjetas/show.html",
        asignacion=asignacion,
        **catalogos
    )


# ---------------------------------------------------------------------------
# DAR DE BAJA (Desasignar tarjeta)
# ---------------------------------------------------------------------------
@empleados_tarjetas_bp.route("/<int:asignacion_id>/dar-baja", methods=["POST"])
@login_required
def dar_baja(asignacion_id):
    asignacion = db.session.get(EmpleadoTarjeta, asignacion_id) or abort(404)
    
    if asignacion.fecha_baja_tarjeta:
        flash("Esta tarjeta ya fue dada de baja anteriormente.", "warning")
        return redirect(url_for("empleados_tarjetas.show", asignacion_id=asignacion.empleado_tarjeta_id))

    try:
        asignacion.fecha_baja_tarjeta = datetime.now()
        db.session.commit()
        flash("Tarjeta dada de baja correctamente. Ya está disponible para otro empleado.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"Error al dar de baja la tarjeta: {e}", "danger")
        
    return redirect(url_for("empleados_tarjetas.show", asignacion_id=asignacion.empleado_tarjeta_id))


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
@empleados_tarjetas_bp.route("/<int:asignacion_id>/delete", methods=["POST"])
@login_required
def delete(asignacion_id):
    asignacion = db.session.get(EmpleadoTarjeta, asignacion_id) or abort(404)
    try:
        db.session.delete(asignacion)
        db.session.commit()
        flash("Asignación eliminada.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"No se pudo eliminar: {e}", "danger")
    return redirect(url_for("empleados_tarjetas.index"))