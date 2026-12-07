
# app/vacaciones_saldo/routes.py

# ============================================================
# IMPORTACIONES
# ============================================================

# Importamos las herramientas necesarias de Flask.
from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash
)

# Importamos date para trabajar con fechas.
from datetime import date

# Importamos Decimal para manejar cantidades de días.
from decimal import Decimal, InvalidOperation

# Importamos el objeto db.
from app.extensions import db

# Importamos los modelos.
from app.models.vacacion_saldo import VacacionSaldo
from app.models.empleado import Empleado

# Importamos el Blueprint.
from app.vacaciones_saldo import vacaciones_saldo_bp


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

# Consultamos los empleados activos.
def obtener_empleados():

    return Empleado.query.filter_by(
        estado_empleado=1
    ).order_by(
        Empleado.nombre_emp.asc()
    ).all()


# Convertimos una fecha recibida del formulario.
def convertir_fecha(valor):

    try:
        return date.fromisoformat(valor)

    except (ValueError, TypeError):
        return None


# Convertimos los días a Decimal.
def convertir_dias(valor):

    try:

        dias = Decimal(valor)

        # Comprobamos que sea un número válido.
        if not dias.is_finite():
            raise InvalidOperation

        # No permitimos cantidades negativas.
        if dias < 0 or dias > Decimal("9999.9"):
            raise InvalidOperation

        # Permitimos solamente un decimal.
        if dias != dias.quantize(Decimal("0.1")):
            raise InvalidOperation

        return dias

    except (InvalidOperation, ValueError, TypeError):

        return None


# Calculamos los días restantes.
def calcular_dias_restantes(
    dias_otorgados,
    dias_acumulados,
    dias_tomados
):

    return dias_otorgados + dias_acumulados - dias_tomados


# Comprobamos si ya existe un saldo para el empleado
# durante la misma gestión.
def existe_saldo(empleado_id, gestion, saldo_id=None):

    consulta = VacacionSaldo.query.filter(
        VacacionSaldo.empleado_id == empleado_id,
        VacacionSaldo.gestion == gestion
    )

    # Excluimos el registro actual cuando estamos editando.
    if saldo_id is not None:

        consulta = consulta.filter(
            VacacionSaldo.vacacion_saldo_id != saldo_id
        )

    return consulta.first() is not None


# ============================================================
# LISTAR SALDOS DE VACACIONES
# ============================================================

@vacaciones_saldo_bp.route("/")
def index():

    # Consultamos todos los saldos registrados.
    saldos = VacacionSaldo.query.order_by(
        VacacionSaldo.gestion.desc(),
        VacacionSaldo.vacacion_saldo_id.desc()
    ).all()

    return render_template(
        "vacaciones_saldo/index.html",
        saldos=saldos
    )


# ============================================================
# REGISTRAR SALDO DE VACACIONES
# ============================================================

@vacaciones_saldo_bp.route("/create", methods=["GET", "POST"])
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

        # Obtenemos la gestión.
        gestion = convertir_fecha(
            request.form.get("gestion", "")
        )

        # Obtenemos los días otorgados.
        dias_otorgados = convertir_dias(
            request.form.get("dias_otorgados", "")
        )

        # Obtenemos los días tomados.
        dias_tomados = convertir_dias(
            request.form.get("dias_tomados", "")
        )

        # Obtenemos los días acumulados.
        dias_acumulados = convertir_dias(
            request.form.get("dias_acumulados", "")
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

        # Validamos la gestión.
        if gestion is None:

            errores["gestion"] = (
                "Ingrese una gestión válida."
            )

        # Validamos los días otorgados.
        if dias_otorgados is None:

            errores["dias_otorgados"] = (
                "Ingrese una cantidad válida de días otorgados."
            )

        # Validamos los días tomados.
        if dias_tomados is None:

            errores["dias_tomados"] = (
                "Ingrese una cantidad válida de días tomados."
            )

        # Validamos los días acumulados.
        if dias_acumulados is None:

            errores["dias_acumulados"] = (
                "Ingrese una cantidad válida de días acumulados."
            )

        # Comprobamos que los días tomados no superen
        # el total de días disponibles.
        if (
            dias_otorgados is not None
            and dias_tomados is not None
            and dias_acumulados is not None
        ):

            total_disponible = dias_otorgados + dias_acumulados

            if dias_tomados > total_disponible:

                errores["dias_tomados"] = (
                    "Los días tomados no pueden superar "
                    "los días otorgados más los acumulados."
                )

        # Comprobamos que no exista otro saldo
        # para el mismo empleado y gestión.
        if (
            empleado_id is not None
            and gestion is not None
            and empleado is not None
            and empleado.estado_empleado == 1
        ):

            if existe_saldo(empleado_id, gestion):

                errores["gestion"] = (
                    "Ya existe un saldo registrado "
                    "para este empleado en esa gestión."
                )

        # Si no existen errores, registramos el saldo.
        if not errores:

            dias_restantes = calcular_dias_restantes(
                dias_otorgados,
                dias_acumulados,
                dias_tomados
            )

            nuevo_saldo = VacacionSaldo(
                empleado_id=empleado_id,
                gestion=gestion,
                dias_otorgados=dias_otorgados,
                dias_tomados=dias_tomados,
                dias_restantes=dias_restantes,
                dias_acumulados=dias_acumulados,
                fecha_creacion_registro=date.today()
            )

            try:

                db.session.add(nuevo_saldo)
                db.session.commit()

                flash(
                    "El saldo de vacaciones se registró correctamente.",
                    "success"
                )

                return redirect(
                    url_for("vacaciones_saldo.index")
                )

            except Exception:

                db.session.rollback()

                flash(
                    "Ocurrió un error al registrar el saldo de vacaciones.",
                    "danger"
                )

    return render_template(
        "vacaciones_saldo/create.html",
        empleados=empleados,
        errores=errores
    )


# ============================================================
# CONSULTAR UN SALDO DE VACACIONES
# ============================================================

@vacaciones_saldo_bp.route("/<int:vacacion_saldo_id>")
def show(vacacion_saldo_id):

    # Buscamos el saldo solicitado.
    saldo = db.get_or_404(
        VacacionSaldo,
        vacacion_saldo_id
    )

    return render_template(
        "vacaciones_saldo/show.html",
        saldo=saldo
    )


# ============================================================
# EDITAR SALDO DE VACACIONES
# ============================================================

@vacaciones_saldo_bp.route(
    "/<int:vacacion_saldo_id>/edit",
    methods=["GET", "POST"]
)
def edit(vacacion_saldo_id):

    # Buscamos el saldo que se desea modificar.
    saldo = db.get_or_404(
        VacacionSaldo,
        vacacion_saldo_id
    )

    empleados = obtener_empleados()
    errores = {}

    if request.method == "POST":

        # Obtenemos el empleado.
        try:

            empleado_id = int(
                request.form.get("empleado_id", "")
            )

        except (ValueError, TypeError):

            empleado_id = None

        # Obtenemos la gestión.
        gestion = convertir_fecha(
            request.form.get("gestion", "")
        )

        # Obtenemos los días otorgados.
        dias_otorgados = convertir_dias(
            request.form.get("dias_otorgados", "")
        )

        # Obtenemos los días tomados.
        dias_tomados = convertir_dias(
            request.form.get("dias_tomados", "")
        )

        # Obtenemos los días acumulados.
        dias_acumulados = convertir_dias(
            request.form.get("dias_acumulados", "")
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
            and empleado_id != saldo.empleado_id
        ):

            errores["empleado_id"] = (
                "No puede asignar el saldo a un empleado inactivo."
            )

        # Validamos la gestión.
        if gestion is None:

            errores["gestion"] = (
                "Ingrese una gestión válida."
            )

        # Validamos los días.
        if dias_otorgados is None:

            errores["dias_otorgados"] = (
                "Ingrese una cantidad válida de días otorgados."
            )

        if dias_tomados is None:

            errores["dias_tomados"] = (
                "Ingrese una cantidad válida de días tomados."
            )

        if dias_acumulados is None:

            errores["dias_acumulados"] = (
                "Ingrese una cantidad válida de días acumulados."
            )

        # Comprobamos los días disponibles.
        if (
            dias_otorgados is not None
            and dias_tomados is not None
            and dias_acumulados is not None
        ):

            total_disponible = dias_otorgados + dias_acumulados

            if dias_tomados > total_disponible:

                errores["dias_tomados"] = (
                    "Los días tomados no pueden superar "
                    "los días disponibles."
                )

        # Comprobamos si existe otro saldo duplicado.
        if (
            empleado is not None
            and gestion is not None
            and (
                empleado.estado_empleado == 1
                or empleado_id == saldo.empleado_id
            )
        ):

            if existe_saldo(
                empleado_id,
                gestion,
                saldo.vacacion_saldo_id
            ):

                errores["gestion"] = (
                    "Ya existe un saldo para ese empleado "
                    "en esa gestión."
                )

        # Si no existen errores, actualizamos el registro.
        if not errores:

            dias_restantes = calcular_dias_restantes(
                dias_otorgados,
                dias_acumulados,
                dias_tomados
            )

            try:

                saldo.empleado_id = empleado_id
                saldo.gestion = gestion
                saldo.dias_otorgados = dias_otorgados
                saldo.dias_tomados = dias_tomados
                saldo.dias_acumulados = dias_acumulados
                saldo.dias_restantes = dias_restantes

                db.session.commit()

                flash(
                    "El saldo de vacaciones se actualizó correctamente.",
                    "success"
                )

                return redirect(
                    url_for(
                        "vacaciones_saldo.show",
                        vacacion_saldo_id=saldo.vacacion_saldo_id
                    )
                )

            except Exception:

                db.session.rollback()

                flash(
                    "Ocurrió un error al actualizar el saldo.",
                    "danger"
                )

    return render_template(
        "vacaciones_saldo/edit.html",
        saldo=saldo,
        empleados=empleados,
        errores=errores
    )


# ============================================================
# ELIMINAR SALDO DE VACACIONES
# ============================================================

@vacaciones_saldo_bp.route(
    "/<int:vacacion_saldo_id>/delete",
    methods=["POST"]
)
def delete(vacacion_saldo_id):

    # Buscamos el saldo que se desea eliminar.
    saldo = db.get_or_404(
        VacacionSaldo,
        vacacion_saldo_id
    )

    try:

        db.session.delete(saldo)
        db.session.commit()

        flash(
            "El saldo de vacaciones se eliminó correctamente.",
            "success"
        )

    except Exception:

        db.session.rollback()

        flash(
            "Ocurrió un error al eliminar el saldo de vacaciones.",
            "danger"
        )

    return redirect(
        url_for("vacaciones_saldo.index")
    )
