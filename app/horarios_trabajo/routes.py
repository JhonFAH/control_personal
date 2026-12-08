from datetime import date, datetime, time
from flask import (
    render_template, request, redirect,
    url_for, flash, abort,
)
from sqlalchemy.exc import SQLAlchemyError

from flask_login import login_required

from app.extensions import db
from app.models.horario_trabajo import HorarioTrabajo
from app.models.horario_detalle import HorarioDetalle
from app.models.empleado_horario import EmpleadoHorario # Para evitar error al borrar

from app.horarios_trabajo import horarios_trabajo_bp

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _cargar_catalogos():
    return {
        "estados_ht": [
            (1, "Activo"),
            (0, "Inactivo"),
        ],
        "dias_semana_catalogo": [
            (1, "Lunes"), (2, "Martes"), (3, "Miércoles"), 
            (4, "Jueves"), (5, "Viernes"), (6, "Sábado"), (7, "Domingo")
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


def _validar_horario(form, horario_id=None):
    errores = {}
    datos = {}

    # Turno
    turno = (form.get("turno_ht") or "").strip()
    if not turno:
        errores["turno_ht"] = "El nombre del turno es obligatorio."
    elif len(turno) > 10:
        errores["turno_ht"] = "El turno no puede tener más de 10 caracteres."
    else:
        datos["turno_ht"] = turno

    # Tolerancia
    tolerancia = _parse_time(form.get("tolerancia_atrazo_ht"))
    if not tolerancia:
        errores["tolerancia_atrazo_ht"] = "La tolerancia es obligatoria (formato HH:MM)."
    else:
        datos["tolerancia_atrazo_ht"] = tolerancia

    # Estado
    estado = form.get("estado_ht", type=int)
    datos["estado_ht"] = estado if estado in (0, 1) else 1

    return errores, datos


# ---------------------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------------------
@horarios_trabajo_bp.route("/", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def index():
    q = (request.args.get("q") or "").strip()
    estado = request.args.get("estado", type=int)

    query = HorarioTrabajo.query

    if q:
        like = f"%{q}%"
        query = query.filter(HorarioTrabajo.turno_ht.ilike(like))
    
    if estado in (0, 1):
        query = query.filter(HorarioTrabajo.estado_ht == estado)

    horarios = query.order_by(HorarioTrabajo.turno_ht).all()
    catalogos = _cargar_catalogos()

    return render_template(
        "horarios_trabajo/index.html",
        horarios=horarios,
        q=q,
        estado=estado,
        estados_ht=catalogos["estados_ht"],
    )


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------
@horarios_trabajo_bp.route("/create", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def create():
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_horario(request.form)

        dias_semana = request.form.getlist("dia_semana[]")
        horas_inicio = request.form.getlist("hora_inicio[]")
        horas_fin = request.form.getlist("hora_fin[]")
        cruza_medianoche = request.form.getlist("cruza_medianoche[]")

        if not dias_semana:
            errores["_general"] = "Debes agregar al menos un día de trabajo al horario."

        if not errores:
            try:
                # 1. Guardar Maestro
                horario = HorarioTrabajo(
                    turno_ht=datos["turno_ht"],
                    tolerancia_atrazo_ht=datos["tolerancia_atrazo_ht"],
                    fecha_creacion_horario=date.today(),
                    estado_ht=datos["estado_ht"],
                )
                db.session.add(horario)
                db.session.flush()

                # 2. Guardar Detalles
                for i in range(len(dias_semana)):
                    if dias_semana[i]:
                        h_inicio = _parse_time(horas_inicio[i] if i < len(horas_inicio) else None)
                        h_fin = _parse_time(horas_fin[i] if i < len(horas_fin) else None)
                        
                        # Si no se llenó la hora de entrada o salida, no guardamos esa fila
                        if not h_inicio or not h_fin:
                            continue

                        # Verificamos si el checkbox de cruza medianoche existe
                        cruza = False
                        if i < len(cruza_medianoche) and cruza_medianoche[i] == '1':
                            cruza = True

                        detalle = HorarioDetalle(
                            horario_trabajo_id=horario.horario_trabajo_id,
                            dia_semana=int(dias_semana[i]),
                            hora_inicio=h_inicio,
                            hora_fin=h_fin,
                            cruza_medianoche=cruza
                        )
                        db.session.add(detalle)

                db.session.commit()
                flash("Horario registrado correctamente.", "success")
                return redirect(url_for("horarios_trabajo.show", horario_id=horario.horario_trabajo_id))

            except Exception as e: # Uso Exception general para capturar errores de modelo
                db.session.rollback()
                flash(f"Error al guardar el horario: {e}", "danger")
                errores["_general"] = f"Error interno: {e}"

    catalogos = _cargar_catalogos()
    return render_template(
        "horarios_trabajo/create.html",
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# EDIT (Agregado completo)
# ---------------------------------------------------------------------------
@horarios_trabajo_bp.route("/<int:horario_id>/edit", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def edit(horario_id):
    horario = db.session.get(HorarioTrabajo, horario_id) or abort(404)
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_horario(request.form, horario_id=horario_id)

        dias_semana = request.form.getlist("dia_semana[]")
        horas_inicio = request.form.getlist("hora_inicio[]")
        horas_fin = request.form.getlist("hora_fin[]")
        cruza_medianoche = request.form.getlist("cruza_medianoche[]")

        if not dias_semana:
            errores["_general"] = "Debes agregar al menos un día de trabajo al horario."

        if not errores:
            try:
                # 1. Actualizar Maestro
                horario.turno_ht = datos["turno_ht"]
                horario.tolerancia_atrazo_ht = datos["tolerancia_atrazo_ht"]
                horario.estado_ht = datos["estado_ht"]

                # 2. Borrar Detalles Anteriores
                HorarioDetalle.query.filter_by(horario_trabajo_id=horario.horario_trabajo_id).delete()

                # 3. Insertar Nuevos Detalles
                for i in range(len(dias_semana)):
                    if dias_semana[i]:
                        h_inicio = _parse_time(horas_inicio[i] if i < len(horas_inicio) else None)
                        h_fin = _parse_time(horas_fin[i] if i < len(horas_fin) else None)
                        
                        if not h_inicio or not h_fin:
                            continue

                        cruza = False
                        if i < len(cruza_medianoche) and cruza_medianoche[i] == '1':
                            cruza = True

                        detalle = HorarioDetalle(
                            horario_trabajo_id=horario.horario_trabajo_id,
                            dia_semana=int(dias_semana[i]),
                            hora_inicio=h_inicio,
                            hora_fin=h_fin,
                            cruza_medianoche=cruza
                        )
                        db.session.add(detalle)

                db.session.commit()
                flash("Horario actualizado correctamente.", "success")
                return redirect(url_for("horarios_trabajo.show", horario_id=horario.horario_trabajo_id))

            except Exception as e:
                db.session.rollback()
                flash(f"Error al actualizar: {e}", "danger")
                errores["_general"] = f"Error interno: {e}"

    catalogos = _cargar_catalogos()
    return render_template(
        "horarios_trabajo/edit.html",
        horario=horario,
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# SHOW
# ---------------------------------------------------------------------------
@horarios_trabajo_bp.route("/<int:horario_id>", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def show(horario_id):
    horario = db.session.get(HorarioTrabajo, horario_id) or abort(404)
    catalogos = _cargar_catalogos()

    return render_template(
        "horarios_trabajo/show.html",
        horario=horario,
        **catalogos
    )


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
@horarios_trabajo_bp.route("/<int:horario_id>/delete", methods=["POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def delete(horario_id):
    horario = db.session.get(HorarioTrabajo, horario_id) or abort(404)
    try:
        # Si un empleado ya está usando este horario, el ondelete="RESTRICT" 
        # de tu base de datos evitará que se borre.
        db.session.delete(horario)
        db.session.commit()
        flash("Horario eliminado.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash("No se puede eliminar el horario porque ya está asignado a uno o más empleados.", "danger")
    return redirect(url_for("horarios_trabajo.index"))