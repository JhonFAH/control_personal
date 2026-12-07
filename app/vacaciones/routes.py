
# Importamos las herramientas necesarias de Flask.
from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash
)

# Importamos las herramientas para trabajar con fechas.
from datetime import date

# Importamos Decimal para manejar los días solicitados.
from decimal import Decimal, InvalidOperation

# Importamos el objeto db.
from app.extensions import db

# Importamos los modelos.
from app.models.vacacion import Vacacion
from app.models.empleado import Empleado

# Importamos el Blueprint.
from app.vacaciones import vacaciones_bp


# ============================================================
# CONSTANTES DE ESTADOS DE VACACIONES
# ============================================================

class EstadoVacacion:

    PENDIENTE = 1
    APROBADA = 2
    RECHAZADA = 3
    CANCELADA = 4


# Diccionario para mostrar los nombres de los estados.
ESTADOS_VACACION = {
    EstadoVacacion.PENDIENTE: "Pendiente",
    EstadoVacacion.APROBADA: "Aprobada",
    EstadoVacacion.RECHAZADA: "Rechazada",
    EstadoVacacion.CANCELADA: "Cancelada"
}


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

# Consultamos los empleados disponibles.
def obtener_empleados(vacacion=None):

    consulta = Empleado.query.filter_by(
        estado_empleado=1
    )

    # Si estamos editando, también permitimos mostrar
    # al empleado actual aunque esté inactivo.
    if vacacion:

        consulta = consulta.filter(
            db.or_(
                Empleado.estado_empleado == 1,
                Empleado.empleado_id == vacacion.empleado_id
            )
        )

    return consulta.order_by(
        Empleado.nombre_emp.asc()
    ).all()


# Convertimos una fecha recibida del formulario.
def convertir_fecha(valor):

    try:
        return date.fromisoformat(valor)

    except (ValueError, TypeError):
        return None


# Validamos los días solicitados.
def convertir_dias(valor):

    try:

        dias = Decimal(valor)

        if not dias.is_finite():
            raise InvalidOperation

        if dias <= 0 or dias > Decimal("9999.9"):
            raise InvalidOperation

        # El modelo permite un decimal.
        if dias != dias.quantize(Decimal("0.1")):
            raise InvalidOperation

        return dias

    except (InvalidOperation, ValueError, TypeError):

        return None


# Comprobamos que las fechas no se superpongan
# con otras vacaciones aprobadas del empleado.
def existe_superposicion(
    empleado_id,
    fecha_inicio,
    fecha_fin,
    vacacion_id=None
):

    consulta = Vacacion.query.filter(
        Vacacion.empleado_id == empleado_id,
        Vacacion.estado_vacacion == EstadoVacacion.APROBADA,
        Vacacion.fecha_inicio_v <= fecha_fin,
        Vacacion.fecha_fin_v >= fecha_inicio
    )

    # Excluimos el registro actual cuando estamos editando.
    if vacacion_id is not None:

        consulta = consulta.filter(
            Vacacion.vacacion_id != vacacion_id
        )

    return consulta.first() is not None


# ============================================================
# LISTAR VACACIONES
# ============================================================

@vacaciones_bp.route("/")
def index():

    # Consultamos todas las solicitudes.
    vacaciones = Vacacion.query.order_by(
        Vacacion.fecha_solicitud_v.desc(),
        Vacacion.vacacion_id.desc()
    ).all()

    return render_template(
        "vacaciones/index.html",
        vacaciones=vacaciones,
        estados=ESTADOS_VACACION
    )


# ============================================================
# REGISTRAR SOLICITUD DE VACACIONES
# ============================================================

@vacaciones_bp.route("/create", methods=["GET", "POST"])
def create():

    empleados = obtener_empleados()
    errores = {}

    if request.method == "POST":

        # Obtenemos el empleado seleccionado.
        try:

            empleado_id = int(
                request.form.get("empleado_id", "")
            )

        except (ValueError, TypeError):

            empleado_id = None

        # Obtenemos las fechas.
        fecha_inicio = convertir_fecha(
            request.form.get("fecha_inicio_v", "")
        )

        fecha_fin = convertir_fecha(
            request.form.get("fecha_fin_v", "")
        )

        # Obtenemos los días solicitados.
        dias_solicitado = convertir_dias(
            request.form.get("dias_solicitado", "")
        )

        # Validamos el empleado.
        empleado = (
            db.session.get(Empleado, empleado_id)
            if empleado_id else None
        )

        if empleado is None:

            errores["empleado_id"] = (
                "Seleccione un empleado válido."
            )

        elif empleado.estado_empleado != 1:

            errores["empleado_id"] = (
                "El empleado seleccionado está inactivo."
            )

        # Validamos las fechas.
        if fecha_inicio is None:

            errores["fecha_inicio_v"] = (
                "Ingrese una fecha de inicio válida."
            )

        if fecha_fin is None:

            errores["fecha_fin_v"] = (
                "Ingrese una fecha de finalización válida."
            )

        if fecha_inicio and fecha_fin:

            if fecha_fin < fecha_inicio:

                errores["fecha_fin_v"] = (
                    "La fecha de finalización no puede ser anterior al inicio."
                )

            if fecha_inicio < date.today():

                errores["fecha_inicio_v"] = (
                    "La fecha de inicio no puede ser anterior a la fecha actual."
                )

        # Validamos los días solicitados.
        if dias_solicitado is None:

            errores["dias_solicitado"] = (
                "Ingrese una cantidad válida de días. "
                "Se permite un decimal."
            )

        # Si todo es correcto, registramos la solicitud.
        if not errores:

            nuevo_vacacion = Vacacion(
                empleado_id=empleado_id,
                dias_solicitado=dias_solicitado,
                estado_vacacion=EstadoVacacion.PENDIENTE,
                fecha_solicitud_v=date.today(),
                fecha_respuesta_v=None,
                fecha_inicio_v=fecha_inicio,
                fecha_fin_v=fecha_fin
            )

            try:

                db.session.add(nuevo_vacacion)
                db.session.commit()

                flash(
                    "La solicitud de vacaciones se registró correctamente.",
                    "success"
                )

                return redirect(
                    url_for("vacaciones.index")
                )

            except Exception:

                db.session.rollback()

                flash(
                    "Ocurrió un error al registrar la solicitud.",
                    "danger"
                )

    return render_template(
        "vacaciones/create.html",
        empleados=empleados,
        errores=errores
    )


# ============================================================
# CONSULTAR UNA SOLICITUD
# ============================================================

@vacaciones_bp.route("/<int:vacacion_id>")
def show(vacacion_id):

    vacacion = db.get_or_404(
        Vacacion,
        vacacion_id
    )

    return render_template(
        "vacaciones/show.html",
        vacacion=vacacion,
        estados=ESTADOS_VACACION
    )


# ============================================================
# EDITAR UNA SOLICITUD PENDIENTE
# ============================================================

@vacaciones_bp.route(
    "/<int:vacacion_id>/edit",
    methods=["GET", "POST"]
)
def edit(vacacion_id):

    vacacion = db.get_or_404(
        Vacacion,
        vacacion_id
    )

    # Solo permitimos editar solicitudes pendientes.
    if vacacion.estado_vacacion != EstadoVacacion.PENDIENTE:

        flash(
            "Solamente se pueden editar solicitudes pendientes.",
            "warning"
        )

        return redirect(
            url_for(
                "vacaciones.show",
                vacacion_id=vacacion_id
            )
        )

    empleados = obtener_empleados(vacacion)
    errores = {}

    if request.method == "POST":

        # Obtenemos el empleado.
        try:

            empleado_id = int(
                request.form.get("empleado_id", "")
            )

        except (ValueError, TypeError):

            empleado_id = None

        # Obtenemos las fechas.
        fecha_inicio = convertir_fecha(
            request.form.get("fecha_inicio_v", "")
        )

        fecha_fin = convertir_fecha(
            request.form.get("fecha_fin_v", "")
        )

        # Obtenemos los días solicitados.
        dias_solicitado = convertir_dias(
            request.form.get("dias_solicitado", "")
        )

        # Validamos el empleado.
        empleado = (
            db.session.get(Empleado, empleado_id)
            if empleado_id else None
        )

        if empleado is None:

            errores["empleado_id"] = (
                "Seleccione un empleado válido."
            )

        elif (
            empleado.estado_empleado != 1
            and empleado_id != vacacion.empleado_id
        ):

            errores["empleado_id"] = (
                "El empleado seleccionado está inactivo."
            )

        # Validamos las fechas.
        if fecha_inicio is None:

            errores["fecha_inicio_v"] = (
                "Ingrese una fecha de inicio válida."
            )

        if fecha_fin is None:

            errores["fecha_fin_v"] = (
                "Ingrese una fecha de finalización válida."
            )

        if fecha_inicio and fecha_fin:

            if fecha_fin < fecha_inicio:

                errores["fecha_fin_v"] = (
                    "La fecha de finalización no puede ser anterior al inicio."
                )

            if fecha_inicio < date.today():

                errores["fecha_inicio_v"] = (
                    "La fecha de inicio no puede ser anterior a la fecha actual."
                )

        if dias_solicitado is None:

            errores["dias_solicitado"] = (
                "Ingrese una cantidad válida de días."
            )

        # Si no hay errores, actualizamos la solicitud.
        if not errores:

            try:

                vacacion.empleado_id = empleado_id
                vacacion.dias_solicitado = dias_solicitado
                vacacion.fecha_inicio_v = fecha_inicio
                vacacion.fecha_fin_v = fecha_fin

                db.session.commit()

                flash(
                    "La solicitud de vacaciones se actualizó correctamente.",
                    "success"
                )

                return redirect(
                    url_for(
                        "vacaciones.show",
                        vacacion_id=vacacion.vacacion_id
                    )
                )

            except Exception:

                db.session.rollback()

                flash(
                    "Ocurrió un error al actualizar la solicitud.",
                    "danger"
                )

    return render_template(
        "vacaciones/edit.html",
        vacacion=vacacion,
        empleados=empleados,
        errores=errores
    )


# ============================================================
# APROBAR SOLICITUD DE VACACIONES
# ============================================================

@vacaciones_bp.route(
    "/<int:vacacion_id>/aprobar",
    methods=["POST"]
)
def aprobar(vacacion_id):

    vacacion = db.get_or_404(
        Vacacion,
        vacacion_id
    )

    # Solamente se pueden aprobar solicitudes pendientes.
    if vacacion.estado_vacacion != EstadoVacacion.PENDIENTE:

        flash(
            "Esta solicitud ya fue procesada.",
            "warning"
        )

        return redirect(
            url_for(
                "vacaciones.show",
                vacacion_id=vacacion_id
            )
        )

    # Verificamos que no existan vacaciones aprobadas
    # que coincidan con el período solicitado.
    if existe_superposicion(
        vacacion.empleado_id,
        vacacion.fecha_inicio_v,
        vacacion.fecha_fin_v,
        vacacion.vacacion_id
    ):

        flash(
            "No se puede aprobar: el empleado tiene otra vacación aprobada en ese período.",
            "danger"
        )

        return redirect(
            url_for(
                "vacaciones.show",
                vacacion_id=vacacion_id
            )
        )

    try:

        # Cambiamos el estado a aprobada.
        vacacion.estado_vacacion = EstadoVacacion.APROBADA

        # Registramos la fecha de respuesta.
        vacacion.fecha_respuesta_v = date.today()

        db.session.commit()

        flash(
            "La solicitud de vacaciones fue aprobada.",
            "success"
        )

    except Exception:

        db.session.rollback()

        flash(
            "Ocurrió un error al aprobar la solicitud.",
            "danger"
        )

    return redirect(
        url_for(
            "vacaciones.show",
            vacacion_id=vacacion_id
        )
    )


# ============================================================
# RECHAZAR SOLICITUD DE VACACIONES
# ============================================================

@vacaciones_bp.route(
    "/<int:vacacion_id>/rechazar",
    methods=["POST"]
)
def rechazar(vacacion_id):

    vacacion = db.get_or_404(
        Vacacion,
        vacacion_id
    )

    if vacacion.estado_vacacion != EstadoVacacion.PENDIENTE:

        flash(
            "Esta solicitud ya fue procesada.",
            "warning"
        )

        return redirect(
            url_for(
                "vacaciones.show",
                vacacion_id=vacacion_id
            )
        )

    try:

        vacacion.estado_vacacion = EstadoVacacion.RECHAZADA
        vacacion.fecha_respuesta_v = date.today()

        db.session.commit()

        flash(
            "La solicitud de vacaciones fue rechazada.",
            "success"
        )

    except Exception:

        db.session.rollback()

        flash(
            "Ocurrió un error al rechazar la solicitud.",
            "danger"
        )

    return redirect(
        url_for(
            "vacaciones.show",
            vacacion_id=vacacion_id
        )
    )


# ============================================================
# CANCELAR SOLICITUD DE VACACIONES
# ============================================================

@vacaciones_bp.route(
    "/<int:vacacion_id>/cancelar",
    methods=["POST"]
)
def cancelar(vacacion_id):

    vacacion = db.get_or_404(
        Vacacion,
        vacacion_id
    )

    # No permitimos cancelar solicitudes ya canceladas o rechazadas.
    if vacacion.estado_vacacion not in (
        EstadoVacacion.PENDIENTE,
        EstadoVacacion.APROBADA
    ):

        flash(
            "Esta solicitud no se puede cancelar.",
            "warning"
        )

        return redirect(
            url_for(
                "vacaciones.show",
                vacacion_id=vacacion_id
            )
        )

    try:

        vacacion.estado_vacacion = EstadoVacacion.CANCELADA
        vacacion.fecha_respuesta_v = date.today()

        db.session.commit()

        flash(
            "La solicitud de vacaciones fue cancelada.",
            "success"
        )

    except Exception:

        db.session.rollback()

        flash(
            "Ocurrió un error al cancelar la solicitud.",
            "danger"
        )

    return redirect(
        url_for(
            "vacaciones.show",
            vacacion_id=vacacion_id
        )
    )
