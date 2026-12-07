
# Importamos las herramientas necesarias de Flask.
from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash
)

# Importamos las herramientas para trabajar con fechas y decimales.
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

# Importamos la base de datos.
from app.extensions import db

# Importamos los modelos.
from app.models.contrato import Contrato
from app.models.empleado import Empleado
from app.models.puesto import Puesto

# Importamos el Blueprint.
from app.contratos import contratos_bp


# ---------------------------------------------------------
# FUNCIONES AUXILIARES
# ---------------------------------------------------------

# Obtenemos los empleados y puestos para los formularios.
def obtener_listas():

    empleados = Empleado.query.order_by(
        Empleado.empleado_id
    ).all()

    puestos = Puesto.query.order_by(
        Puesto.puesto_id
    ).all()

    return empleados, puestos


# Validamos y convertimos los datos recibidos del formulario.
def validar_contrato(datos):

    errores = {}
    valores = {}

    # Validamos el empleado.
    try:
        empleado_id = int(datos.get("empleado_id", ""))
        empleado = db.session.get(Empleado, empleado_id)

        if empleado is None:
            errores["empleado_id"] = "Seleccione un empleado válido."
        else:
            valores["empleado_id"] = empleado_id

    except (ValueError, TypeError):
        errores["empleado_id"] = "Debe seleccionar un empleado."


    # Validamos el puesto.
    try:
        puesto_id = int(datos.get("puesto_id", ""))
        puesto = db.session.get(Puesto, puesto_id)

        if puesto is None:
            errores["puesto_id"] = "Seleccione un puesto válido."
        else:
            valores["puesto_id"] = puesto_id

    except (ValueError, TypeError):
        errores["puesto_id"] = "Debe seleccionar un puesto."


    # Validamos las fechas.
    for campo in [
        "fecha_inicio_c",
        "fecha_fin_c",
        "fecha_retiro_real"
    ]:

        valor = datos.get(campo, "").strip()

        if not valor:
            valores[campo] = None
            continue

        try:
            valores[campo] = date.fromisoformat(valor)

        except ValueError:
            errores[campo] = "La fecha ingresada no es válida."


    # La fecha de inicio es obligatoria.
    if valores.get("fecha_inicio_c") is None:
        errores["fecha_inicio_c"] = "La fecha de inicio es obligatoria."


    # Validamos que la fecha final no sea anterior a la inicial.
    fecha_inicio = valores.get("fecha_inicio_c")
    fecha_fin = valores.get("fecha_fin_c")

    if fecha_inicio and fecha_fin and fecha_fin < fecha_inicio:
        errores["fecha_fin_c"] = (
            "La fecha de finalización no puede ser anterior "
            "a la fecha de inicio."
        )


    # Validamos el motivo de retiro.
    motivo = datos.get("motivo_retiro", "").strip()

    if len(motivo) > 125:
        errores["motivo_retiro"] = (
            "El motivo de retiro no puede superar los 125 caracteres."
        )

    valores["motivo_retiro"] = motivo or None


    # Validamos el sueldo acordado.
    try:
        sueldo = Decimal(datos.get("sueldo_acordado", ""))

        if not sueldo.is_finite() or sueldo <= 0:
            errores["sueldo_acordado"] = (
                "El sueldo debe ser un número mayor que cero."
            )
        elif sueldo.as_tuple().exponent < -2:
            errores["sueldo_acordado"] = (
                "El sueldo admite como máximo dos decimales."
            )
        else:
            valores["sueldo_acordado"] = sueldo

    except (InvalidOperation, ValueError):
        errores["sueldo_acordado"] = "Ingrese un sueldo válido."


    # Validamos el tipo de contrato.
    try:
        tipo = int(datos.get("tipo_contrato", ""))

        if tipo <= 0:
            errores["tipo_contrato"] = "Seleccione un tipo de contrato."
        else:
            valores["tipo_contrato"] = tipo

    except (ValueError, TypeError):
        errores["tipo_contrato"] = "Seleccione un tipo de contrato válido."


    # Validamos el estado.
    try:
        estado = int(datos.get("estado_contrato", "1"))

        if estado not in (0, 1):
            errores["estado_contrato"] = "Estado no válido."
        else:
            valores["estado_contrato"] = estado

    except (ValueError, TypeError):
        errores["estado_contrato"] = "Seleccione un estado válido."


    return valores, errores


# ---------------------------------------------------------
# READ: LISTAR CONTRATOS
# ---------------------------------------------------------

@contratos_bp.route("/")
def index():

    contratos = Contrato.query.order_by(
        Contrato.contrato_id.desc()
    ).all()

    return render_template(
        "contratos/index.html",
        contratos=contratos
    )


# ---------------------------------------------------------
# CREATE: REGISTRAR CONTRATO
# ---------------------------------------------------------

@contratos_bp.route("/create", methods=["GET", "POST"])
def create():

    empleados, puestos = obtener_listas()

    if request.method == "POST":

        valores, errores = validar_contrato(request.form)

        if errores:

            for mensaje in errores.values():
                flash(mensaje, "danger")

            return render_template(
                "contratos/create.html",
                empleados=empleados,
                puestos=puestos
            )

        # Creamos una instancia del modelo Contrato.
        nuevo_contrato = Contrato(
            **valores,
            fecha_creacion_contrato=date.today()
        )

        try:
            db.session.add(nuevo_contrato)
            db.session.commit()

            flash("Contrato registrado correctamente.", "success")

            return redirect(
                url_for(
                    "contratos.show",
                    contrato_id=nuevo_contrato.contrato_id
                )
            )

        except Exception:
            db.session.rollback()

            flash("Ocurrió un error al registrar el contrato.", "danger")


    return render_template(
        "contratos/create.html",
        empleados=empleados,
        puestos=puestos
    )


# ---------------------------------------------------------
# READ: MOSTRAR DETALLE DEL CONTRATO
# ---------------------------------------------------------

@contratos_bp.route("/<int:contrato_id>")
def show(contrato_id):

    contrato = db.get_or_404(Contrato, contrato_id)

    return render_template(
        "contratos/show.html",
        contrato=contrato
    )


# ---------------------------------------------------------
# UPDATE: EDITAR CONTRATO
# ---------------------------------------------------------

@contratos_bp.route("/<int:contrato_id>/edit", methods=["GET", "POST"])
def edit(contrato_id):

    contrato = db.get_or_404(Contrato, contrato_id)

    empleados, puestos = obtener_listas()

    # No permitimos editar un contrato desactivado.
    if contrato.estado_contrato == 0:

        flash("No se puede editar un contrato inactivo.", "warning")

        return redirect(
            url_for("contratos.show", contrato_id=contrato_id)
        )

    if request.method == "POST":

        valores, errores = validar_contrato(request.form)

        if errores:

            for mensaje in errores.values():
                flash(mensaje, "danger")

            return render_template(
                "contratos/edit.html",
                contrato=contrato,
                empleados=empleados,
                puestos=puestos,
                errores=errores
            )

        try:
            # Actualizamos los campos del contrato.
            for campo, valor in valores.items():
                setattr(contrato, campo, valor)

            # No modificamos fecha_creacion_contrato.
            db.session.commit()

            flash("Contrato actualizado correctamente.", "success")

            return redirect(
                url_for(
                    "contratos.show",
                    contrato_id=contrato.contrato_id
                )
            )

        except Exception:
            db.session.rollback()

            flash("Ocurrió un error al actualizar el contrato.", "danger")


    return render_template(
        "contratos/edit.html",
        contrato=contrato,
        empleados=empleados,
        puestos=puestos,
        errores=errores
    )


# ---------------------------------------------------------
# DELETE LÓGICO: DESACTIVAR CONTRATO
# ---------------------------------------------------------

@contratos_bp.route(
    "/<int:contrato_id>/desactivar",
    methods=["POST"]
)
def desactivar(contrato_id):

    contrato = db.get_or_404(Contrato, contrato_id)

    if contrato.estado_contrato == 0:

        flash("El contrato ya se encuentra inactivo.", "warning")

        return redirect(
            url_for("contratos.index")
        )

    try:
        contrato.estado_contrato = 0

        db.session.commit()

        flash("Contrato desactivado correctamente.", "success")

    except Exception:
        db.session.rollback()

        flash("No se pudo desactivar el contrato.", "danger")

    return redirect(
        url_for("contratos.index")
    )
