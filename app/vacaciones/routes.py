from datetime import date
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, abort,
)
from flask_login import login_required

from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models.vacacion import Vacacion
from app.models.vacacion_saldo import VacacionSaldo
from app.models.empleado import Empleado

from app.vacaciones import vacaciones_bp


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _cargar_catalogos():
    """Catálogo de empleados y estados para el <select>."""
    return {
        "empleados": Empleado.query.order_by(
            Empleado.apellido_pat, Empleado.apellido_mat, Empleado.nombre_emp
        ).all(),
        "estados_vacacion": [
            (1, "Pendiente"),
            (2, "Aprobada"),
            (3, "Rechazada"),
            (0, "Cancelada"),
        ],
    }


def _parse_date(valor):
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return None


def _validar_vacacion(form, vacacion_id=None):
    """Valida el formulario y devuelve (errores, datos_limpios)."""
    errores = {}
    datos = {}

    # Empleado
    empleado_id = form.get("empleado_id", type=int)
    if not empleado_id:
        errores["empleado_id"] = "Debes seleccionar un empleado."
    else:
        datos["empleado_id"] = empleado_id

    # Días solicitados
    try:
        dias = float(form.get("dias_solicitado") or 0)
        if dias <= 0:
            raise ValueError
        datos["dias_solicitado"] = dias
    except (TypeError, ValueError):
        errores["dias_solicitado"] = "Los días solicitados deben ser un número mayor a 0."

    # Fechas
    f_inicio = _parse_date(form.get("fecha_inicio_v"))
    f_fin = _parse_date(form.get("fecha_fin_v"))
    f_solicitud = _parse_date(form.get("fecha_solicitud_v")) or date.today()
    f_respuesta = _parse_date(form.get("fecha_respuesta_v"))

    if not f_inicio:
        errores["fecha_inicio_v"] = "La fecha de inicio es obligatoria."
    if not f_fin:
        errores["fecha_fin_v"] = "La fecha fin es obligatoria."
    if f_inicio and f_fin and f_fin < f_inicio:
        errores["fecha_fin_v"] = "La fecha fin no puede ser anterior a la fecha de inicio."

    datos["fecha_inicio_v"] = f_inicio
    datos["fecha_fin_v"] = f_fin
    datos["fecha_solicitud_v"] = f_solicitud
    datos["fecha_respuesta_v"] = f_respuesta

    # Estado
    estado = form.get("estado_vacacion", type=int)
    datos["estado_vacacion"] = estado if estado in (0, 1, 2, 3) else 1

    # Regla de negocio: no solapar vacaciones activas (pendientes o aprobadas)
    if datos.get("empleado_id") and f_inicio and f_fin and datos["estado_vacacion"] in (1, 2):
        q = Vacacion.query.filter(
            Vacacion.empleado_id == datos["empleado_id"],
            Vacacion.estado_vacacion.in_([1, 2]),
            Vacacion.fecha_inicio_v <= f_fin,
            Vacacion.fecha_fin_v >= f_inicio,
        )
        if vacacion_id:
            q = q.filter(Vacacion.vacacion_id != vacacion_id)
        if q.first():
            errores["fecha_inicio_v"] = (
                "El empleado ya tiene vacaciones pendientes o aprobadas en ese rango de fechas."
            )

    return errores, datos


# ---------------------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------------------
@vacaciones_bp.route("/", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def index():
    q = (request.args.get("q") or "").strip()
    estado = request.args.get("estado", type=int)

    query = Vacacion.query.join(Empleado)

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
    if estado in (0, 1, 2, 3):
        query = query.filter(Vacacion.estado_vacacion == estado)

    vacaciones = query.order_by(Vacacion.fecha_inicio_v.desc()).all()

    return render_template(
        "vacaciones/index.html",
        vacaciones=vacaciones,
        q=q,
        estado=estado,
        estados_vacacion=_cargar_catalogos()["estados_vacacion"],
    )


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------
@vacaciones_bp.route("/create", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def create():
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_vacacion(request.form)

        if not errores:
            try:
                vacacion = Vacacion(
                    empleado_id=datos["empleado_id"],
                    dias_solicitado=datos["dias_solicitado"],
                    estado_vacacion=datos["estado_vacacion"],
                    fecha_solicitud_v=datos["fecha_solicitud_v"],
                    fecha_respuesta_v=datos["fecha_respuesta_v"],
                    fecha_inicio_v=datos["fecha_inicio_v"],
                    fecha_fin_v=datos["fecha_fin_v"],
                )
                db.session.add(vacacion)
                db.session.flush() # Obtenemos el ID de la vacación

                # ---- LÓGICA DE INTEGRACIÓN CON SALDOS ----
                # Si se crea directamente como Aprobada (estado 2), descontamos
                if vacacion.estado_vacacion == 2:
                    gestion_vacacion = date(vacacion.fecha_inicio_v.year, 1, 1)
                    saldo = VacacionSaldo.query.filter_by(
                        empleado_id=vacacion.empleado_id, 
                        gestion=gestion_vacacion
                    ).first()
                    
                    if not saldo:
                        db.session.rollback()
                        errores["_general"] = f"El empleado no tiene saldo registrado para el año {vacacion.fecha_inicio_v.year}. Regístralo primero en Saldos de Vacaciones."
                        return render_template("vacaciones/create.html", errores=errores, **_cargar_catalogos())
                        
                    if float(saldo.dias_restantes) < float(vacacion.dias_solicitado):
                        db.session.rollback()
                        errores["_general"] = f"Saldo insuficiente. El empleado solo tiene {saldo.dias_restantes} días disponibles."
                        return render_template("vacaciones/create.html", errores=errores, **_cargar_catalogos())
                        
                    saldo.dias_tomados = float(saldo.dias_tomados) + float(vacacion.dias_solicitado)
                    saldo.dias_restantes = float(saldo.dias_restantes) - float(vacacion.dias_solicitado)
                # ------------------------------------------

                db.session.commit()
                flash("Solicitud de vacaciones registrada correctamente.", "success")
                return redirect(url_for("vacaciones.show", vacacion_id=vacacion.vacacion_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al guardar la vacación: {e}", "danger")
                errores["_general"] = "No se pudo guardar la solicitud."

    return render_template(
        "vacaciones/create.html",
        errores=errores,
        **_cargar_catalogos(),
    )


# ---------------------------------------------------------------------------
# EDIT
# ---------------------------------------------------------------------------
@vacaciones_bp.route("/<int:vacacion_id>/edit", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def edit(vacacion_id):
    vacacion = db.session.get(Vacacion, vacacion_id) or abort(404)
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_vacacion(request.form, vacacion_id=vacacion_id)

        if not errores:
            try:
                # Guardamos el estado y días anteriores antes de modificar
                estado_anterior = vacacion.estado_vacacion
                dias_anteriores = float(vacacion.dias_solicitado)
                fecha_inicio_anterior = vacacion.fecha_inicio_v

                # Actualizamos los campos
                vacacion.empleado_id = datos["empleado_id"]
                vacacion.dias_solicitado = datos["dias_solicitado"]
                vacacion.estado_vacacion = datos["estado_vacacion"]
                vacacion.fecha_solicitud_v = datos["fecha_solicitud_v"]
                vacacion.fecha_respuesta_v = datos["fecha_respuesta_v"]
                vacacion.fecha_inicio_v = datos["fecha_inicio_v"]
                vacacion.fecha_fin_v = datos["fecha_fin_v"]

                # ---- LÓGICA DE INTEGRACIÓN CON SALDOS ----
                # 1. Buscamos el saldo del año actual de la vacación
                gestion_vacacion = date(vacacion.fecha_inicio_v.year, 1, 1)
                saldo = VacacionSaldo.query.filter_by(
                    empleado_id=vacacion.empleado_id, 
                    gestion=gestion_vacacion
                ).first()

                # Caso A: Si antes NO estaba aprobada y ahora SÍ -> Descontamos
                if estado_anterior != 2 and vacacion.estado_vacacion == 2:
                    if not saldo:
                        db.session.rollback()
                        errores["_general"] = f"El empleado no tiene saldo registrado para el año {vacacion.fecha_inicio_v.year}."
                        return render_template("vacaciones/edit.html", vacacion=vacacion, errores=errores, **_cargar_catalogos())
                        
                    if float(saldo.dias_restantes) < float(vacacion.dias_solicitado):
                        db.session.rollback()
                        errores["_general"] = f"Saldo insuficiente. Solo tiene {saldo.dias_restantes} días disponibles."
                        return render_template("vacaciones/edit.html", vacacion=vacacion, errores=errores, **_cargar_catalogos())
                        
                    saldo.dias_tomados = float(saldo.dias_tomados) + float(vacacion.dias_solicitado)
                    saldo.dias_restantes = float(saldo.dias_restantes) - float(vacacion.dias_solicitado)

                # Caso B: Si antes SÍ estaba aprobada y ahora NO -> Devolvemos
                elif estado_anterior == 2 and vacacion.estado_vacacion != 2:
                    # Usamos la fecha de inicio anterior por si se cambió el año
                    gestion_anterior = date(fecha_inicio_anterior.year, 1, 1)
                    saldo_anterior = VacacionSaldo.query.filter_by(
                        empleado_id=vacacion.empleado_id, 
                        gestion=gestion_anterior
                    ).first()
                    
                    if saldo_anterior:
                        saldo_anterior.dias_tomados = float(saldo_anterior.dias_tomados) - dias_anteriores
                        saldo_anterior.dias_restantes = float(saldo_anterior.dias_restantes) + dias_anteriores

                # Caso C: Sigue aprobada, pero cambiaron los días o el año
                elif estado_anterior == 2 and vacacion.estado_vacacion == 2:
                    if fecha_inicio_anterior.year != vacacion.fecha_inicio_v.year:
                        # Se cambió de año, devolvemos al saldo viejo y descontamos del nuevo
                        gestion_anterior = date(fecha_inicio_anterior.year, 1, 1)
                        saldo_anterior = VacacionSaldo.query.filter_by(empleado_id=vacacion.empleado_id, gestion=gestion_anterior).first()
                        if saldo_anterior:
                            saldo_anterior.dias_tomados = float(saldo_anterior.dias_tomados) - dias_anteriores
                            saldo_anterior.dias_restantes = float(saldo_anterior.dias_restantes) + dias_anteriores
                        
                        if saldo:
                            saldo.dias_tomados = float(saldo.dias_tomados) + float(vacacion.dias_solicitado)
                            saldo.dias_restantes = float(saldo.dias_restantes) - float(vacacion.dias_solicitado)
                    else:
                        # Mismo año, solo ajustamos la diferencia de días
                        diferencia = float(vacacion.dias_solicitado) - dias_anteriores
                        if saldo:
                            saldo.dias_tomados = float(saldo.dias_tomados) + diferencia
                            saldo.dias_restantes = float(saldo.dias_restantes) - diferencia
                # ------------------------------------------

                db.session.commit()
                flash("Solicitud actualizada correctamente.", "success")
                return redirect(url_for("vacaciones.show", vacacion_id=vacacion.vacacion_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al actualizar: {e}", "danger")
                errores["_general"] = "No se pudo actualizar la solicitud."

    return render_template(
        "vacaciones/edit.html",
        vacacion=vacacion,
        errores=errores,
        **_cargar_catalogos(),
    )


# ---------------------------------------------------------------------------
# SHOW
# ---------------------------------------------------------------------------
@vacaciones_bp.route("/<int:vacacion_id>", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def show(vacacion_id):
    vacacion = db.session.get(Vacacion, vacacion_id) or abort(404)

    return render_template(
        "vacaciones/show.html",
        vacacion=vacacion,
        **_cargar_catalogos(),
    )


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
@vacaciones_bp.route("/<int:vacacion_id>/delete", methods=["POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def delete(vacacion_id):
    vacacion = db.session.get(Vacacion, vacacion_id) or abort(404)
    try:
        # Si se va a eliminar una vacación que estaba aprobada, devolvemos los días
        if vacacion.estado_vacacion == 2:
            gestion_vacacion = date(vacacion.fecha_inicio_v.year, 1, 1)
            saldo = VacacionSaldo.query.filter_by(
                empleado_id=vacacion.empleado_id, 
                gestion=gestion_vacacion
            ).first()
            if saldo:
                saldo.dias_tomados = float(saldo.dias_tomados) - float(vacacion.dias_solicitado)
                saldo.dias_restantes = float(saldo.dias_restantes) + float(vacacion.dias_solicitado)

        db.session.delete(vacacion)
        db.session.commit()
        flash("Solicitud eliminada.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"No se pudo eliminar: {e}", "danger")
    return redirect(url_for("vacaciones.index"))