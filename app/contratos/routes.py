from datetime import date
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, abort,
)
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models.contrato import Contrato
from app.models.historico_sueldo import HistoricoSueldo
from app.models.empleado import Empleado
from app.models.puesto import Puesto

from app.contratos import contratos_bp

from flask_login import login_required

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _cargar_catalogos():
    """Catálogos para los <select> del formulario, usando los nombres reales del diagrama."""
    return {
        "empleados": Empleado.query.order_by(
            Empleado.apellido_pat, Empleado.apellido_mat, Empleado.nombre_emp
        ).all(),
        "puestos": Puesto.query.order_by(Puesto.nombre_puesto).all(),
        "tipos_contrato": [
            (1, "Indefinido"),
            (2, "Temporal"),
            (3, "Por obra"),
        ],
        "estados_contrato": [
            (1, "Activo"),
            (0, "Inactivo"),
        ],
    }


def _parse_date(valor):
    """Devuelve date o None desde string YYYY-MM-DD."""
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return None


def _validar_contrato(form, contrato_id=None):
    """Valida el formulario y devuelve (errores, datos_limpios)."""
    errores = {}
    datos = {}

    empleado_id = form.get("empleado_id", type=int)
    if not empleado_id:
        errores["empleado_id"] = "Debes seleccionar un empleado."
    else:
        datos["empleado_id"] = empleado_id

    puesto_id = form.get("puesto_id", type=int)
    if not puesto_id:
        errores["puesto_id"] = "Debes seleccionar un puesto."
    else:
        datos["puesto_id"] = puesto_id

    fecha_inicio = _parse_date(form.get("fecha_inicio_c"))
    if not fecha_inicio:
        errores["fecha_inicio_c"] = "La fecha de inicio es obligatoria."
    else:
        datos["fecha_inicio_c"] = fecha_inicio

    fecha_fin = _parse_date(form.get("fecha_fin_c"))
    if fecha_fin and fecha_inicio and fecha_fin < fecha_inicio:
        errores["fecha_fin_c"] = "La fecha fin no puede ser anterior a la fecha inicio."
    datos["fecha_fin_c"] = fecha_fin

    datos["fecha_retiro_real"] = _parse_date(form.get("fecha_retiro_real"))
    datos["motivo_retiro"] = (form.get("motivo_retiro") or "").strip() or None

    try:
        sueldo = float(form.get("sueldo_acordado") or 0)
        if sueldo <= 0:
            raise ValueError
        datos["sueldo_acordado"] = sueldo
    except (TypeError, ValueError):
        errores["sueldo_acordado"] = "El sueldo debe ser un número mayor a 0."

    tipo = form.get("tipo_contrato", type=int)
    if tipo is None:
        errores["tipo_contrato"] = "Debes seleccionar un tipo de contrato."
    else:
        datos["tipo_contrato"] = tipo

    estado = form.get("estado_contrato", type=int)
    datos["estado_contrato"] = estado if estado in (0, 1) else 1

    # Regla de negocio: un empleado no puede tener dos contratos ACTIVOS solapados.
    if datos.get("empleado_id") and datos.get("fecha_inicio_c") and datos.get("estado_contrato") == 1:
        q = Contrato.query.filter(
            Contrato.empleado_id == datos["empleado_id"],
            Contrato.estado_contrato == 1,
            Contrato.fecha_inicio_c <= (datos.get("fecha_fin_c") or date.max),
            db.or_(
                Contrato.fecha_fin_c.is_(None),
                Contrato.fecha_fin_c >= datos["fecha_inicio_c"],
            ),
        )
        if contrato_id:
            q = q.filter(Contrato.contrato_id != contrato_id)
        if q.first():
            errores["empleado_id"] = (
                "El empleado ya tiene un contrato activo que se solapa con estas fechas."
            )

    return errores, datos


# ---------------------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------------------
@contratos_bp.route("/", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def index():
    q = (request.args.get("q") or "").strip()
    estado = request.args.get("estado", type=int)

    query = Contrato.query.join(Empleado).join(Puesto)

    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Empleado.nombre_emp.ilike(like),
                Empleado.apellido_pat.ilike(like),
                Empleado.apellido_mat.ilike(like),
                Empleado.cod_emp.ilike(like),
                Puesto.nombre_puesto.ilike(like),
            )
        )
    if estado in (0, 1):
        query = query.filter(Contrato.estado_contrato == estado)

    contratos = query.order_by(Contrato.fecha_inicio_c.desc()).all()

    return render_template(
        "contratos/index.html",
        contratos=contratos,
        q=q,
        estado=estado,
    )


# ---------------------------------------------------------------------------
# CREATE
# ---------------------------------------------------------------------------
@contratos_bp.route("/create", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def create():
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_contrato(request.form)

        if not errores:
            try:
                contrato = Contrato(
                    empleado_id=datos["empleado_id"],
                    puesto_id=datos["puesto_id"],
                    fecha_inicio_c=datos["fecha_inicio_c"],
                    fecha_fin_c=datos["fecha_fin_c"],
                    fecha_retiro_real=datos["fecha_retiro_real"],
                    motivo_retiro=datos["motivo_retiro"],
                    sueldo_acordado=datos["sueldo_acordado"],
                    tipo_contrato=datos["tipo_contrato"],
                    estado_contrato=datos["estado_contrato"],
                    fecha_creacion_contrato=date.today(),
                )
                db.session.add(contrato)
                db.session.flush()  # Obtener contrato_id

                # Registro inicial del histórico salarial (versión 1 del sueldo)
                historico = HistoricoSueldo(
                    empleado_id=contrato.empleado_id,
                    contrato_id=contrato.contrato_id,
                    sueldo=contrato.sueldo_acordado,
                    porcentaje_incremento_aplicado=None,
                    motivo_incremento="Sueldo inicial de contratación",
                    fecha_inicio_sueldo=contrato.fecha_inicio_c,
                    fecha_fin_sueldo=None,
                    fecha_registro_hs=date.today(),
                )
                db.session.add(historico)
                db.session.commit()

                flash("Contrato registrado correctamente.", "success")
                return redirect(url_for("contratos.show", contrato_id=contrato.contrato_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al guardar el contrato: {e}", "danger")
                errores["_general"] = "No se pudo guardar el contrato."

    return render_template(
        "contratos/create.html",
        errores=errores,
        **_cargar_catalogos(),
    )


# ---------------------------------------------------------------------------
# EDIT
# ---------------------------------------------------------------------------
@contratos_bp.route("/<int:contrato_id>/edit", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def edit(contrato_id):
    contrato = db.session.get(Contrato, contrato_id) or abort(404)
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_contrato(request.form, contrato_id=contrato_id)

        if not errores:
            try:
                sueldo_anterior = float(contrato.sueldo_acordado)
                sueldo_nuevo = float(datos["sueldo_acordado"])

                contrato.empleado_id = datos["empleado_id"]
                contrato.puesto_id = datos["puesto_id"]
                contrato.fecha_inicio_c = datos["fecha_inicio_c"]
                contrato.fecha_fin_c = datos["fecha_fin_c"]
                contrato.fecha_retiro_real = datos["fecha_retiro_real"]
                contrato.motivo_retiro = datos["motivo_retiro"]
                contrato.sueldo_acordado = datos["sueldo_acordado"]
                contrato.tipo_contrato = datos["tipo_contrato"]
                contrato.estado_contrato = datos["estado_contrato"]

                if sueldo_nuevo != sueldo_anterior:
                    hoy = date.today()
                    vigente = (
                        HistoricoSueldo.query
                        .filter_by(contrato_id=contrato.contrato_id)
                        .filter(HistoricoSueldo.fecha_fin_sueldo.is_(None))
                        .order_by(HistoricoSueldo.fecha_inicio_sueldo.desc())
                        .first()
                    )
                    if vigente:
                        vigente.fecha_fin_sueldo = hoy

                    pct = round(((sueldo_nuevo - sueldo_anterior) / sueldo_anterior) * 100, 2)

                    db.session.add(HistoricoSueldo(
                        empleado_id=contrato.empleado_id,
                        contrato_id=contrato.contrato_id,
                        sueldo=datos["sueldo_acordado"],
                        porcentaje_incremento_aplicado=pct,
                        motivo_incremento="Ajuste por edición de contrato",
                        fecha_inicio_sueldo=hoy,
                        fecha_fin_sueldo=None,
                        fecha_registro_hs=hoy,
                    ))

                db.session.commit()
                flash("Contrato actualizado correctamente.", "success")
                return redirect(url_for("contratos.show", contrato_id=contrato.contrato_id))

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al actualizar: {e}", "danger")
                errores["_general"] = "No se pudo actualizar el contrato."

    return render_template(
        "contratos/edit.html",
        contrato=contrato,
        errores=errores,
        **_cargar_catalogos(),
    )


# ---------------------------------------------------------------------------
# SHOW
# ---------------------------------------------------------------------------
@contratos_bp.route("/<int:contrato_id>", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def show(contrato_id):
    contrato = db.session.get(Contrato, contrato_id) or abort(404)

    historicos = (
        HistoricoSueldo.query
        .filter_by(contrato_id=contrato.contrato_id)
        .order_by(HistoricoSueldo.fecha_inicio_sueldo.desc())
        .all()
    )

    return render_template(
        "contratos/show.html",
        contrato=contrato,
        historicos=historicos,
        **_cargar_catalogos(),
    )


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
@contratos_bp.route("/<int:contrato_id>/delete", methods=["POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def delete(contrato_id):
    contrato = db.session.get(Contrato, contrato_id) or abort(404)
    try:
        db.session.delete(contrato)  # ondelete CASCADE elimina históricos
        db.session.commit()
        flash("Contrato eliminado.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"No se pudo eliminar: {e}", "danger")
    return redirect(url_for("contratos.index"))


# ---------------------------------------------------------------------------
# Acción rápida: finalizar contrato (retiro)
# ---------------------------------------------------------------------------
@contratos_bp.route("/<int:contrato_id>/finalizar", methods=["POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def finalizar(contrato_id):
    contrato = db.session.get(Contrato, contrato_id) or abort(404)
    try:
        hoy = date.today()
        contrato.fecha_retiro_real = hoy
        contrato.fecha_fin_c = hoy
        contrato.estado_contrato = 0
        contrato.motivo_retiro = (request.form.get("motivo_retiro") or "Retiro").strip()

        vigente = (
            HistoricoSueldo.query
            .filter_by(contrato_id=contrato.contrato_id)
            .filter(HistoricoSueldo.fecha_fin_sueldo.is_(None))
            .first()
        )
        if vigente:
            vigente.fecha_fin_sueldo = hoy

        db.session.commit()
        flash("Contrato finalizado.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"Error: {e}", "danger")
    return redirect(url_for("contratos.show", contrato_id=contrato_id))