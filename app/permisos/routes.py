from datetime import date, datetime
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, abort,
)
from sqlalchemy.exc import SQLAlchemyError

from flask_login import login_required

from app.extensions import db
from app.models.permiso import Permiso
from app.models.empleado import Empleado

from app.permisos import permisos_bp


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _cargar_catalogos():
    return {
        "empleados": Empleado.query.order_by(
            Empleado.apellido_pat, Empleado.apellido_mat, Empleado.nombre_emp
        ).all(),
        "estados_permiso": [
            (1, "Pendiente"),
            (2, "Aprobado"),
            (3, "Rechazado"),
        ],
        "tipos_duracion": [
            (1, "Por Horas"),
            (2, "Día(s) Completo(s)"),
        ],
        "tipos_permiso": [
            "Médico", "Personal", "Estudio", "Fallecimiento Familiar", "Maternidad/Paternidad", "Otro"
        ]
    }


def _parse_date(valor):
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return None


def _parse_time(valor):
    if not valor:
        return None
    try:
        return datetime.strptime(valor, "%H:%M").time()
    except ValueError:
        try:
            return datetime.strptime(valor, "%H:%M:%S").time()
        except ValueError:
            return None


def _validar_permiso(form, permiso_id=None):
    errores = {}
    datos = {}

    empleado_id = form.get("empleado_id", type=int)
    if not empleado_id:
        errores["empleado_id"] = "Debes seleccionar un empleado."
    else:
        datos["empleado_id"] = empleado_id

    tipo = (form.get("tipo_permiso") or "").strip()
    if not tipo:
        errores["tipo_permiso"] = "El tipo de permiso es obligatorio."
    else:
        datos["tipo_permiso"] = tipo

    datos["motivo_permiso"] = (form.get("motivo_permiso") or "").strip() or None

    tipo_duracion = form.get("tipo_duracion", type=int)
    datos["tipo_duracion"] = tipo_duracion if tipo_duracion in (1, 2) else 1

    f_inicio = _parse_date(form.get("fecha_inicio_permiso"))
    f_fin = _parse_date(form.get("fecha_fin_permiso"))

    if not f_inicio:
        errores["fecha_inicio_permiso"] = "La fecha de inicio es obligatoria."
    if not f_fin:
        errores["fecha_fin_permiso"] = "La fecha de fin es obligatoria."
    if f_inicio and f_fin and f_fin < f_inicio:
        errores["fecha_fin_permiso"] = "La fecha de fin no puede ser anterior a la fecha de inicio."

    datos["fecha_inicio_permiso"] = f_inicio
    datos["fecha_fin_permiso"] = f_fin

    # Si es por horas, las horas son obligatorias
    h_inicio = _parse_time(form.get("hora_inicio_permiso"))
    h_fin = _parse_time(form.get("hora_fin_permiso"))

    if datos["tipo_duracion"] == 1:
        if not h_inicio or not h_fin:
            errores["hora_inicio_permiso"] = "Si el permiso es por horas, debe indicar la hora de inicio y fin."
        elif h_fin <= h_inicio:
            errores["hora_fin_permiso"] = "La hora de fin debe ser mayor a la hora de inicio."

    datos["hora_inicio_permiso"] = h_inicio
    datos["hora_fin_permiso"] = h_fin

    estado = form.get("estado_permiso", type=int)
    datos["estado_permiso"] = estado if estado in (1, 2, 3) else 1

    return errores, datos


# ---------------------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------------------
@permisos_bp.route("/", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def index():
    q = (request.args.get("q") or "").strip()
    estado = request.args.get("estado", type=int)

    query = Permiso.query.join(Empleado)

    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Empleado.nombre_emp.ilike(like),
                Empleado.apellido_pat.ilike(like),
                Empleado.apellido_mat.ilike(like),
            )
        )
    if estado in (1, 2, 3):
        query = query.filter(Permiso.estado_permiso == estado)

    permisos = query.order_by(Permiso.fecha_inicio_permiso.desc()).all()
    catalogos = _cargar_catalogos()

    return render_template(
        "permisos/index.html",
        permisos=permisos,
        q=q,
        estado=estado,
        estados_permiso=catalogos["estados_permiso"],
    )


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------
@permisos_bp.route("/create", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def create():
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_permiso(request.form)

        if not errores:
            try:
                permiso = Permiso(
                    empleado_id=datos["empleado_id"],
                    tipo_permiso=datos["tipo_permiso"],
                    motivo_permiso=datos["motivo_permiso"],
                    fecha_inicio_permiso=datos["fecha_inicio_permiso"],
                    fecha_fin_permiso=datos["fecha_fin_permiso"],
                    hora_inicio_permiso=datos["hora_inicio_permiso"],
                    hora_fin_permiso=datos["hora_fin_permiso"],
                    estado_permiso=datos["estado_permiso"],
                    tipo_duracion=datos["tipo_duracion"],
                    fecha_creacion_permiso=datetime.now()
                )
                db.session.add(permiso)
                db.session.commit()

                flash("Permiso registrado correctamente.", "success")
                return redirect(url_for("permisos.show", permiso_id=permiso.permiso_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al guardar el permiso: {e}", "danger")
                errores["_general"] = "No se pudo guardar el permiso."

    catalogos = _cargar_catalogos()
    return render_template(
        "permisos/create.html",
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# EDIT
# ---------------------------------------------------------------------------
@permisos_bp.route("/<int:permiso_id>/edit", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def edit(permiso_id):
    permiso = db.session.get(Permiso, permiso_id) or abort(404)
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_permiso(request.form, permiso_id=permiso_id)

        if not errores:
            try:
                permiso.empleado_id = datos["empleado_id"]
                permiso.tipo_permiso = datos["tipo_permiso"]
                permiso.motivo_permiso = datos["motivo_permiso"]
                permiso.fecha_inicio_permiso = datos["fecha_inicio_permiso"]
                permiso.fecha_fin_permiso = datos["fecha_fin_permiso"]
                permiso.hora_inicio_permiso = datos["hora_inicio_permiso"]
                permiso.hora_fin_permiso = datos["hora_fin_permiso"]
                permiso.estado_permiso = datos["estado_permiso"]
                permiso.tipo_duracion = datos["tipo_duracion"]

                db.session.commit()
                flash("Permiso actualizado correctamente.", "success")
                return redirect(url_for("permisos.show", permiso_id=permiso.permiso_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al actualizar: {e}", "danger")
                errores["_general"] = "No se pudo actualizar el permiso."

    catalogos = _cargar_catalogos()
    return render_template(
        "permisos/edit.html",
        permiso=permiso,
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# SHOW
# ---------------------------------------------------------------------------
@permisos_bp.route("/<int:permiso_id>", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def show(permiso_id):
    permiso = db.session.get(Permiso, permiso_id) or abort(404)
    catalogos = _cargar_catalogos()

    return render_template(
        "permisos/show.html",
        permiso=permiso,
        **catalogos
    )


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
@permisos_bp.route("/<int:permiso_id>/delete", methods=["POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def delete(permiso_id):
    permiso = db.session.get(Permiso, permiso_id) or abort(404)
    try:
        db.session.delete(permiso)
        db.session.commit()
        flash("Permiso eliminado.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"No se pudo eliminar: {e}", "danger")
    return redirect(url_for("permisos.index"))