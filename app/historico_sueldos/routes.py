
# Importamos las herramientas necesarias de Flask.
from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash
)
from flask_login import login_required

# Importamos las herramientas para trabajar con fechas.
from datetime import date, timedelta

# Importamos Decimal para manejar correctamente los importes monetarios.
from decimal import Decimal, InvalidOperation

# Importamos la base de datos.
from app.extensions import db

# Importamos los modelos necesarios.
from app.models.historico_sueldo import HistoricoSueldo
from app.models.empleado import Empleado
from app.models.contrato import Contrato

# Importamos el Blueprint.
from app.historico_sueldos import historico_sueldos_bp


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

# Obtenemos los empleados y contratos disponibles.
def obtener_listas():

    # Consultamos empleados activos.
    empleados = Empleado.query.filter_by(
        estado_empleado=1
    ).order_by(
        Empleado.nombre_emp.asc()
    ).all()

    # Consultamos contratos activos.
    contratos = Contrato.query.filter_by(
        estado_contrato=1
    ).order_by(
        Contrato.contrato_id.desc()
    ).all()

    return empleados, contratos


# Validamos y convertimos una fecha recibida del formulario.
def convertir_fecha(valor):

    try:
        return date.fromisoformat(valor)

    except (ValueError, TypeError):
        return None


# Validamos los datos monetarios del formulario.
def validar_importes(datos):

    errores = {}
    valores = {}

    # Obtenemos el sueldo.
    sueldo_texto = datos.get("sueldo", "").strip()

    try:

        sueldo = Decimal(sueldo_texto)

        if not sueldo.is_finite() or sueldo <= 0:
            raise InvalidOperation

        # Numeric(15,2): máximo 13 dígitos enteros y 2 decimales.
        if sueldo > Decimal("9999999999999.99"):
            raise InvalidOperation

        if sueldo != sueldo.quantize(Decimal("0.01")):
            raise InvalidOperation

        valores["sueldo"] = sueldo

    except (InvalidOperation, ValueError):

        errores["sueldo"] = (
            "Ingrese un sueldo válido, mayor que cero y con máximo dos decimales."
        )

    # Obtenemos el porcentaje de incremento.
    porcentaje_texto = datos.get(
        "porcentaje_incremento_aplicado", ""
    ).strip()

    if porcentaje_texto:

        try:

            porcentaje = Decimal(porcentaje_texto)

            if (
                not porcentaje.is_finite()
                or porcentaje < 0
                or porcentaje > Decimal("999.99")
                or porcentaje != porcentaje.quantize(Decimal("0.01"))
            ):
                raise InvalidOperation

            valores["porcentaje_incremento_aplicado"] = porcentaje

        except (InvalidOperation, ValueError):

            errores["porcentaje_incremento_aplicado"] = (
                "Ingrese un porcentaje válido con máximo dos decimales."
            )

    else:

        valores["porcentaje_incremento_aplicado"] = None

    # Validamos el motivo del incremento.
    motivo = datos.get("motivo_incremento", "").strip()

    if len(motivo) > 225:

        errores["motivo_incremento"] = (
            "El motivo no puede superar los 225 caracteres."
        )

    valores["motivo_incremento"] = motivo or None

    return valores, errores


# Comprobamos que el contrato pertenezca al empleado.
def validar_contrato_empleado(empleado_id, contrato_id):

    contrato = db.session.get(Contrato, contrato_id)

    if contrato is None:
        return None, "El contrato seleccionado no existe."

    if contrato.empleado_id != empleado_id:
        return None, "El contrato no pertenece al empleado seleccionado."

    if contrato.estado_contrato != 1:
        return None, "El contrato seleccionado está inactivo."

    return contrato, None


# ============================================================
# LISTAR HISTÓRICOS DE SUELDOS
# ============================================================

@historico_sueldos_bp.route("/")
def index():

    # Consultamos todos los históricos de sueldos.
    historicos = HistoricoSueldo.query.order_by(
        HistoricoSueldo.fecha_inicio_sueldo.desc(),
        HistoricoSueldo.historico_sueldo_id.desc()
    ).all()

    return render_template(
        "historicos_sueldos/index.html",
        historicos=historicos
    )


# ============================================================
# REGISTRAR UN NUEVO HISTÓRICO DE SUELDO
# ============================================================

@historico_sueldos_bp.route("/create", methods=["GET", "POST"])
def create():

    empleados, contratos = obtener_listas()
    errores = {}

    if request.method == "POST":

        # Obtenemos los identificadores del formulario.
        try:
            empleado_id = int(request.form.get("empleado_id", ""))
        except (ValueError, TypeError):
            empleado_id = None

        try:
            contrato_id = int(request.form.get("contrato_id", ""))
        except (ValueError, TypeError):
            contrato_id = None

        # Validamos la fecha de inicio.
        fecha_inicio = convertir_fecha(
            request.form.get("fecha_inicio_sueldo", "")
        )

        if empleado_id is None:
            errores["empleado_id"] = "Seleccione un empleado."

        if contrato_id is None:
            errores["contrato_id"] = "Seleccione un contrato."

        if fecha_inicio is None:
            errores["fecha_inicio_sueldo"] = "Ingrese una fecha válida."

        # Validamos los importes y el motivo.
        valores, errores_importes = validar_importes(request.form)
        errores.update(errores_importes)

        # Buscamos el empleado.
        empleado = db.session.get(Empleado, empleado_id) if empleado_id else None

        if empleado is None:
            errores["empleado_id"] = "El empleado seleccionado no existe."

        elif empleado.estado_empleado != 1:
            errores["empleado_id"] = "El empleado seleccionado está inactivo."

        # Validamos el contrato.
        contrato = None

        if empleado_id and contrato_id:

            contrato, error_contrato = validar_contrato_empleado(
                empleado_id,
                contrato_id
            )

            if error_contrato:
                errores["contrato_id"] = error_contrato

        # Validamos que la fecha esté dentro del período contractual.
        if contrato and fecha_inicio:

            if fecha_inicio < contrato.fecha_inicio_c:
                errores["fecha_inicio_sueldo"] = (
                    "La fecha de inicio del sueldo no puede ser anterior al contrato."
                )

            if (
                contrato.fecha_fin_c
                and fecha_inicio > contrato.fecha_fin_c
            ):
                errores["fecha_inicio_sueldo"] = (
                    "La fecha de inicio del sueldo supera la fecha de finalización del contrato."
                )

        # Verificamos que no existan errores.
        if not errores:

            # Consultamos los históricos anteriores del empleado.
            anteriores = HistoricoSueldo.query.filter_by(
                empleado_id=empleado_id
            ).all()

            sueldo_vigente = None

            # Comprobamos que no existan períodos superpuestos.
            for historico in anteriores:

                # No se permite insertar un período antes o en la fecha
                # de inicio de otro histórico ya registrado.
                if historico.fecha_inicio_sueldo >= fecha_inicio:

                    errores["fecha_inicio_sueldo"] = (
                        "Ya existe un histórico con esa fecha o una fecha posterior."
                    )
                    break

                # No se permite superponer un nuevo sueldo con un período cerrado.
                if (
                    historico.fecha_fin_sueldo is not None
                    and historico.fecha_fin_sueldo >= fecha_inicio
                ):

                    errores["fecha_inicio_sueldo"] = (
                        "La fecha seleccionada se superpone con otro histórico."
                    )
                    break

                # Identificamos el sueldo vigente.
                if historico.fecha_fin_sueldo is None:

                    if sueldo_vigente is not None:
                        errores["fecha_inicio_sueldo"] = (
                            "El empleado tiene más de un sueldo vigente. Revise sus históricos."
                        )
                        break

                    sueldo_vigente = historico

            if not errores:

                try:

                    # Si existe un sueldo vigente, lo cerramos
                    # un día antes del nuevo sueldo.
                    if sueldo_vigente:

                        if fecha_inicio <= sueldo_vigente.fecha_inicio_sueldo:
                            raise ValueError(
                                "La nueva fecha debe ser posterior al inicio del sueldo vigente."
                            )

                        sueldo_vigente.fecha_fin_sueldo = (
                            fecha_inicio - timedelta(days=1)
                        )

                    # Creamos el nuevo histórico.
                    nuevo_historico = HistoricoSueldo(
                        empleado_id=empleado_id,
                        contrato_id=contrato_id,
                        sueldo=valores["sueldo"],
                        porcentaje_incremento_aplicado=(
                            valores["porcentaje_incremento_aplicado"]
                        ),
                        motivo_incremento=valores["motivo_incremento"],
                        fecha_inicio_sueldo=fecha_inicio,
                        fecha_fin_sueldo=None,
                        fecha_registro_hs=date.today()
                    )

                    db.session.add(nuevo_historico)

                    # Guardamos ambos cambios en una misma transacción.
                    db.session.commit()

                    flash(
                        "El histórico de sueldo se registró correctamente.",
                        "success"
                    )

                    return redirect(
                        url_for("historicos_sueldos.index")
                    )

                except Exception:

                    db.session.rollback()

                    flash(
                        "Ocurrió un error al registrar el histórico de sueldo.",
                        "danger"
                    )

    return render_template(
        "historicos_sueldos/create.html",
        empleados=empleados,
        contratos=contratos,
        errores=errores
    )


# ============================================================
# CONSULTAR UN HISTÓRICO DE SUELDO
# ============================================================

@historico_sueldos_bp.route("/<int:historico_id>")
def show(historico_id):

    historico = db.get_or_404(
        HistoricoSueldo,
        historico_id
    )

    return render_template(
        "historicos_sueldos/show.html",
        historico=historico
    )


# ============================================================
# EDITAR UN HISTÓRICO DE SUELDO
# ============================================================

@historico_sueldos_bp.route(
    "/<int:historico_id>/edit",
    methods=["GET", "POST"]
)
def edit(historico_id):

    historico = db.get_or_404(
        HistoricoSueldo,
        historico_id
    )

    errores = {}

    if request.method == "POST":

        # Validamos el sueldo, porcentaje y motivo.
        valores, errores = validar_importes(request.form)

        if not errores:

            try:

                # Actualizamos los datos permitidos.
                historico.sueldo = valores["sueldo"]

                historico.porcentaje_incremento_aplicado = (
                    valores["porcentaje_incremento_aplicado"]
                )

                historico.motivo_incremento = (
                    valores["motivo_incremento"]
                )

                db.session.commit()

                flash(
                    "El histórico de sueldo se actualizó correctamente.",
                    "success"
                )

                return redirect(
                    url_for(
                        "historicos_sueldos.show",
                        historico_id=historico.historico_sueldo_id
                    )
                )

            except Exception:

                db.session.rollback()

                flash(
                    "Ocurrió un error al actualizar el histórico.",
                    "danger"
                )

    return render_template(
        "historicos_sueldos/edit.html",
        historico=historico,
        errores=errores
    )


# ============================================================
# FINALIZAR UN SUELDO VIGENTE
# ============================================================

@historico_sueldos_bp.route(
    "/<int:historico_id>/finalizar",
    methods=["POST"]
)
def finalizar(historico_id):

    historico = db.get_or_404(
        HistoricoSueldo,
        historico_id
    )

    # Comprobamos si ya está finalizado.
    if historico.fecha_fin_sueldo is not None:

        flash(
            "Este histórico de sueldo ya está finalizado.",
            "warning"
        )

        return redirect(
            url_for(
                "historicos_sueldos.show",
                historico_id=historico_id
            )
        )

    # Obtenemos la fecha de finalización del formulario.
    fecha_fin = convertir_fecha(
        request.form.get("fecha_fin_sueldo", "")
    )

    if fecha_fin is None:

        flash("Ingrese una fecha de finalización válida.", "danger")

        return redirect(
            url_for(
                "historicos_sueldos.show",
                historico_id=historico_id
            )
        )

    # La fecha de finalización no puede ser anterior al inicio.
    if fecha_fin < historico.fecha_inicio_sueldo:

        flash(
            "La fecha de finalización no puede ser anterior a la fecha de inicio.",
            "danger"
        )

        return redirect(
            url_for(
                "historicos_sueldos.show",
                historico_id=historico_id
            )
        )

    # Comprobamos que no se superponga con el siguiente histórico.
    siguiente = HistoricoSueldo.query.filter(
        HistoricoSueldo.empleado_id == historico.empleado_id,
        HistoricoSueldo.fecha_inicio_sueldo > historico.fecha_inicio_sueldo
    ).order_by(
        HistoricoSueldo.fecha_inicio_sueldo.asc()
    ).first()

    if siguiente and fecha_fin >= siguiente.fecha_inicio_sueldo:

        flash(
            "La fecha de finalización se superpone con el siguiente histórico.",
            "danger"
        )

        return redirect(
            url_for(
                "historicos_sueldos.show",
                historico_id=historico_id
            )
        )

    try:

        # Finalizamos el sueldo.
        historico.fecha_fin_sueldo = fecha_fin

        db.session.commit()

        flash(
            "El sueldo se finalizó correctamente.",
            "success"
        )

    except Exception:

        db.session.rollback()

        flash(
            "Ocurrió un error al finalizar el sueldo.",
            "danger"
        )

    return redirect(
        url_for(
            "historicos_sueldos.show",
            historico_id=historico_id
        )
    )
