from datetime import date
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, abort,
)
from flask_login import login_required

from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models.vacacion_saldo import VacacionSaldo
from app.models.empleado import Empleado

from app.vacaciones_saldo import vacaciones_saldo_bp


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _cargar_catalogos():
    return {
        "empleados": Empleado.query.order_by(
            Empleado.apellido_pat, Empleado.apellido_mat, Empleado.nombre_emp
        ).all(),
    }


def _parse_date(valor):
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return None


def _validar_saldo(form, saldo_id=None):
    errores = {}
    datos = {}

    # 1. Empleado
    empleado_id = form.get("empleado_id", type=int)
    if not empleado_id:
        errores["empleado_id"] = "Debes seleccionar un empleado."
    else:
        datos["empleado_id"] = empleado_id

    # 2. Gestión (Año) - CORREGIDO AQUÍ
    gestion_anio = form.get("gestion", type=int)
    if not gestion_anio:
        errores["gestion"] = "La gestión (año) es obligatoria."
    else:
        # Convertimos el entero (ej. 2026) al primer día de ese año (2026-01-01)
        datos["gestion"] = date(gestion_anio, 1, 1)

    # 3. Días Otorgados
    try:
        otorgados = float(form.get("dias_otorgados") or 0)
        if otorgados < 0:
            raise ValueError
        datos["dias_otorgados"] = otorgados
    except (TypeError, ValueError):
        errores["dias_otorgados"] = "Los días otorgados deben ser un número positivo."

    # 4. Días Tomados
    try:
        tomados = float(form.get("dias_tomados") or 0)
        if tomados < 0:
            raise ValueError
        datos["dias_tomados"] = tomados
    except (TypeError, ValueError):
        errores["dias_tomados"] = "Los días tomados deben ser un número positivo."

    # 5. Días Acumulados
    try:
        acumulados = float(form.get("dias_acumulados") or 0)
        if acumulados < 0:
            raise ValueError
        datos["dias_acumulados"] = acumulados
    except (TypeError, ValueError):
        errores["dias_acumulados"] = "Los días acumulados deben ser un número positivo."

    # 6. Calcular días restantes automáticamente
    datos["dias_restantes"] = datos.get("dias_otorgados", 0) + datos.get("dias_acumulados", 0) - datos.get("dias_tomados", 0)
    
    if datos["dias_restantes"] < 0:
        errores["dias_tomados"] = "Los días tomados no pueden superar la suma de otorgados y acumulados."

    # 7. Evitar duplicar gestión para el mismo empleado
    if datos.get("empleado_id") and datos.get("gestion"):
        q = VacacionSaldo.query.filter_by(
            empleado_id=datos["empleado_id"],
            gestion=datos["gestion"]
        )
        if saldo_id:
            q = q.filter(VacacionSaldo.vacacion_saldo_id != saldo_id)
        if q.first():
            errores["gestion"] = "Ya existe un saldo registrado para este empleado en esta gestión."

    return errores, datos


# ---------------------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------------------
@vacaciones_saldo_bp.route("/", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def index():
    q = (request.args.get("q") or "").strip()
    gestion_anio = request.args.get("gestion", type=int)

    query = VacacionSaldo.query.join(Empleado)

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
    if gestion_anio:
        query = query.filter(db.extract('year', VacacionSaldo.gestion) == gestion_anio)

    saldos = query.order_by(VacacionSaldo.gestion.desc(), Empleado.apellido_pat).all()

    return render_template(
        "vacaciones_saldo/index.html",
        saldos=saldos,
        q=q,
        gestion_anio=gestion_anio,
    )


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------
@vacaciones_saldo_bp.route("/create", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def create():
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_saldo(request.form)

        if not errores:
            try:
                saldo = VacacionSaldo(
                    empleado_id=datos["empleado_id"],
                    gestion=datos["gestion"],
                    dias_otorgados=datos["dias_otorgados"],
                    dias_tomados=datos["dias_tomados"],
                    dias_restantes=datos["dias_restantes"],
                    dias_acumulados=datos["dias_acumulados"],
                    fecha_creacion_registro=date.today(),
                )
                db.session.add(saldo)
                db.session.commit()

                flash("Saldo de vacaciones registrado correctamente.", "success")
                return redirect(url_for("vacaciones_saldo.show", saldo_id=saldo.vacacion_saldo_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al guardar el saldo: {e}", "danger")
                errores["_general"] = "No se pudo guardar el saldo."

    return render_template(
        "vacaciones_saldo/create.html",
        errores=errores,
        **_cargar_catalogos(),
    )


# ---------------------------------------------------------------------------
# EDIT
# ---------------------------------------------------------------------------
@vacaciones_saldo_bp.route("/<int:saldo_id>/edit", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def edit(saldo_id):
    saldo = db.session.get(VacacionSaldo, saldo_id) or abort(404)
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_saldo(request.form, saldo_id=saldo_id)

        if not errores:
            try:
                saldo.empleado_id = datos["empleado_id"]
                saldo.gestion = datos["gestion"]
                saldo.dias_otorgados = datos["dias_otorgados"]
                saldo.dias_tomados = datos["dias_tomados"]
                saldo.dias_restantes = datos["dias_restantes"]
                saldo.dias_acumulados = datos["dias_acumulados"]

                db.session.commit()
                flash("Saldo de vacaciones actualizado correctamente.", "success")
                return redirect(url_for("vacaciones_saldo.show", saldo_id=saldo.vacacion_saldo_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al actualizar: {e}", "danger")
                errores["_general"] = "No se pudo actualizar el saldo."

    return render_template(
        "vacaciones_saldo/edit.html",
        saldo=saldo,
        errores=errores,
        **_cargar_catalogos(),
    )


# ---------------------------------------------------------------------------
# SHOW
# ---------------------------------------------------------------------------
@vacaciones_saldo_bp.route("/<int:saldo_id>", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def show(saldo_id):
    saldo = db.session.get(VacacionSaldo, saldo_id) or abort(404)

    return render_template(
        "vacaciones_saldo/show.html",
        saldo=saldo,
        **_cargar_catalogos(),
    )


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
@vacaciones_saldo_bp.route("/<int:saldo_id>/delete", methods=["POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def delete(saldo_id):
    saldo = db.session.get(VacacionSaldo, saldo_id) or abort(404)
    try:
        db.session.delete(saldo)
        db.session.commit()
        flash("Saldo eliminado.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"No se pudo eliminar: {e}", "danger")
    return redirect(url_for("vacaciones_saldo.index"))