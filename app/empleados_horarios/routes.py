from datetime import date
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, abort,
)

from flask_login import login_required

from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models.empleado_horario import EmpleadoHorario
from app.models.empleado import Empleado
from app.models.horario_trabajo import HorarioTrabajo

from app.empleados_horarios import empleados_horarios_bp


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _cargar_catalogos():
    return {
        "empleados": Empleado.query.order_by(
            Empleado.apellido_pat, Empleado.apellido_mat, Empleado.nombre_emp
        ).all(),
        "horarios": HorarioTrabajo.query.filter_by(estado_ht=1).order_by(HorarioTrabajo.turno_ht).all(),
        "estados": [
            (1, "Activo"),
            (0, "Inactivo"),
        ]
    }


def _parse_date(valor):
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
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

    horario_trabajo_id = form.get("horario_trabajo_id", type=int)
    if not horario_trabajo_id:
        errores["horario_trabajo_id"] = "Debes seleccionar un horario."
    else:
        datos["horario_trabajo_id"] = horario_trabajo_id

    fecha_inicio = _parse_date(form.get("fecha_inicio"))
    if not fecha_inicio:
        errores["fecha_inicio"] = "La fecha de inicio es obligatoria."
    else:
        datos["fecha_inicio"] = fecha_inicio

    fecha_fin = _parse_date(form.get("fecha_fin"))
    if fecha_fin and fecha_inicio and fecha_fin < fecha_inicio:
        errores["fecha_fin"] = "La fecha fin no puede ser anterior a la fecha inicio."
    datos["fecha_fin"] = fecha_fin

    datos["fecha_asignacion_horario"] = _parse_date(form.get("fecha_asignacion_horario")) or date.today()

    estado = form.get("estado", type=int)
    datos["estado"] = estado if estado in (0, 1) else 1

    # REGLA DE NEGOCIO: Evitar solapamiento de horarios activos
    if datos.get("empleado_id") and fecha_inicio and datos["estado"] == 1:
        q = EmpleadoHorario.query.filter(
            EmpleadoHorario.empleado_id == datos["empleado_id"],
            EmpleadoHorario.estado == 1,
            EmpleadoHorario.fecha_inicio <= (fecha_fin or date.max),
            db.or_(
                EmpleadoHorario.fecha_fin.is_(None),
                EmpleadoHorario.fecha_fin >= fecha_inicio,
            ),
        )
        if asignacion_id:
            q = q.filter(EmpleadoHorario.empleado_horario_id != asignacion_id)
        if q.first():
            errores["empleado_id"] = "El empleado ya tiene un horario activo que se solapa con estas fechas."

    return errores, datos


# ---------------------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------------------
@empleados_horarios_bp.route("/", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def index():
    q = (request.args.get("q") or "").strip()
    estado = request.args.get("estado", type=int)

    query = EmpleadoHorario.query.join(Empleado).join(HorarioTrabajo)

    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Empleado.nombre_emp.ilike(like),
                Empleado.apellido_pat.ilike(like),
                Empleado.apellido_mat.ilike(like),
                Empleado.cod_emp.ilike(like),
            )
        )
    if estado in (0, 1):
        query = query.filter(EmpleadoHorario.estado == estado)

    asignaciones = query.order_by(EmpleadoHorario.fecha_inicio.desc()).all()
    catalogos = _cargar_catalogos()

    return render_template(
        "empleados_horarios/index.html",
        asignaciones=asignaciones,
        q=q,
        estado=estado,
        estados=catalogos["estados"],
    )


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------
@empleados_horarios_bp.route("/create", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def create():
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_asignacion(request.form)

        if not errores:
            try:
                asignacion = EmpleadoHorario(
                    empleado_id=datos["empleado_id"],
                    horario_trabajo_id=datos["horario_trabajo_id"],
                    fecha_asignacion_horario=datos["fecha_asignacion_horario"],
                    estado=datos["estado"],
                    fecha_inicio=datos["fecha_inicio"],
                    fecha_fin=datos["fecha_fin"],
                )
                db.session.add(asignacion)
                db.session.commit()

                flash("Horario asignado al empleado correctamente.", "success")
                return redirect(url_for("empleados_horarios.show", asignacion_id=asignacion.empleado_horario_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al asignar el horario: {e}", "danger")
                errores["_general"] = "No se pudo registrar la asignación."

    catalogos = _cargar_catalogos()
    return render_template(
        "empleados_horarios/create.html",
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# EDIT
# ---------------------------------------------------------------------------
@empleados_horarios_bp.route("/<int:asignacion_id>/edit", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def edit(asignacion_id):
    asignacion = db.session.get(EmpleadoHorario, asignacion_id) or abort(404)
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_asignacion(request.form, asignacion_id=asignacion_id)

        if not errores:
            try:
                asignacion.empleado_id = datos["empleado_id"]
                asignacion.horario_trabajo_id = datos["horario_trabajo_id"]
                asignacion.fecha_asignacion_horario = datos["fecha_asignacion_horario"]
                asignacion.estado = datos["estado"]
                asignacion.fecha_inicio = datos["fecha_inicio"]
                asignacion.fecha_fin = datos["fecha_fin"]

                db.session.commit()
                flash("Asignación de horario actualizada correctamente.", "success")
                return redirect(url_for("empleados_horarios.show", asignacion_id=asignacion.empleado_horario_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al actualizar: {e}", "danger")
                errores["_general"] = "No se pudo actualizar la asignación."

    catalogos = _cargar_catalogos()
    return render_template(
        "empleados_horarios/edit.html",
        asignacion=asignacion,
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# SHOW
# ---------------------------------------------------------------------------
@empleados_horarios_bp.route("/<int:asignacion_id>", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def show(asignacion_id):
    asignacion = db.session.get(EmpleadoHorario, asignacion_id) or abort(404)
    catalogos = _cargar_catalogos()

    return render_template(
        "empleados_horarios/show.html",
        asignacion=asignacion,
        **catalogos
    )


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
@empleados_horarios_bp.route("/<int:asignacion_id>/delete", methods=["POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def delete(asignacion_id):
    asignacion = db.session.get(EmpleadoHorario, asignacion_id) or abort(404)
    try:
        db.session.delete(asignacion)
        db.session.commit()
        flash("Asignación eliminada.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"No se pudo eliminar: {e}", "danger")
    return redirect(url_for("empleados_horarios.index"))