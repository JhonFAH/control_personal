
# ==============================================================================
# IMPORTACIONES
# ==============================================================================

from datetime import datetime, date

# Importamos las herramientas necesarias de Flask.
from flask import (
    flash,
    redirect,
    render_template,
    request,
    url_for
)

from flask_login import login_required

# Importamos IntegrityError para controlar errores de restricciones de la BD.
from sqlalchemy.exc import IntegrityError

# Importamos el Blueprint de empleados.
from app.empleados import empleados_bp

# Importamos la base de datos.
from app.extensions import db

# Importamos el modelo Empleado.
from app.models.empleado import Empleado


# ==============================================================================
# FUNCIONES AUXILIARES
# ==============================================================================

# Convertimos la fecha recibida del formulario.
def _parsear_fecha_nacimiento(valor_str):

    """Convierte una fecha YYYY-MM-DD a date."""

    if not valor_str:
        return None

    return date.fromisoformat(valor_str.strip())


# Validamos los datos recibidos del formulario.
def validar_empleado(datos, empleado_id=None):

    errores = {}
    valores = {}

    # Recuperamos los datos del formulario.
    nombre_emp = datos.get("nombre_emp", "").strip()
    apellido_pat = datos.get("apellido_pat", "").strip()
    apellido_mat = datos.get("apellido_mat", "").strip()
    ci_emp = datos.get("ci_emp", "").strip()
    ci_extencion_emp = datos.get("ci_extencion_emp", "").strip()
    fecha_nac_str = datos.get("fecha_nac_emp", "").strip()
    celular = datos.get("celular", "").strip()
    email = datos.get("email", "").strip().lower()
    estado_str = datos.get(
        "estado_empleado",
        "1"
    ).strip()

    # --------------------------------------------------------------------------
    # VALIDAMOS LOS NOMBRES.
    # --------------------------------------------------------------------------

    if not nombre_emp:

        errores["nombre_emp"] = "Los nombres son obligatorios."

    elif len(nombre_emp) > 100:

        errores["nombre_emp"] = "Los nombres no pueden superar los 100 caracteres."

    else:

        valores["nombre_emp"] = nombre_emp


    # --------------------------------------------------------------------------
    # VALIDAMOS EL APELLIDO PATERNO.
    # --------------------------------------------------------------------------

    if not apellido_pat:

        errores["apellido_pat"] = "El apellido paterno es obligatorio."

    elif len(apellido_pat) > 100:

        errores["apellido_pat"] = "El apellido paterno no puede superar los 100 caracteres."

    else:

        valores["apellido_pat"] = apellido_pat


    # --------------------------------------------------------------------------
    # VALIDAMOS EL APELLIDO MATERNO.
    # --------------------------------------------------------------------------

    if len(apellido_mat) > 100:

        errores["apellido_mat"] = "El apellido materno no puede superar los 100 caracteres."

    else:

        valores["apellido_mat"] = apellido_mat or None


    # --------------------------------------------------------------------------
    # VALIDAMOS LA CÉDULA DE IDENTIDAD.
    # --------------------------------------------------------------------------

    if not ci_emp:

        errores["ci_emp"] = "La cédula de identidad es obligatoria."

    elif len(ci_emp) > 20:

        errores["ci_emp"] = "La cédula de identidad no puede superar los 20 caracteres."

    else:

        consulta_ci = Empleado.query.filter(
            Empleado.ci_emp == ci_emp
        )

        # En edición excluimos al empleado actual.
        if empleado_id is not None:

            consulta_ci = consulta_ci.filter(
                Empleado.empleado_id != empleado_id
            )

        if consulta_ci.first():

            errores["ci_emp"] = "Esta cédula de identidad ya está registrada."

        else:

            valores["ci_emp"] = ci_emp


    # --------------------------------------------------------------------------
    # VALIDAMOS LA EXTENSIÓN.
    # --------------------------------------------------------------------------

    if not ci_extencion_emp:

        errores["ci_extencion_emp"] = "La extensión de CI es obligatoria."

    elif len(ci_extencion_emp) > 5:

        errores["ci_extencion_emp"] = "La extensión no puede superar los 5 caracteres."

    else:

        valores["ci_extencion_emp"] = ci_extencion_emp.upper()


    # --------------------------------------------------------------------------
    # VALIDAMOS LA FECHA DE NACIMIENTO.
    # --------------------------------------------------------------------------

    try:

        fecha_nac_emp = _parsear_fecha_nacimiento(
            fecha_nac_str
        )

        if fecha_nac_emp and fecha_nac_emp > date.today():

            errores["fecha_nac_emp"] = "La fecha de nacimiento no puede ser futura."

        else:

            valores["fecha_nac_emp"] = fecha_nac_emp

    except ValueError:

        errores["fecha_nac_emp"] = "La fecha de nacimiento no es válida."


    # --------------------------------------------------------------------------
    # VALIDAMOS EL CELULAR.
    # --------------------------------------------------------------------------

    if len(celular) > 20:

        errores["celular"] = "El celular no puede superar los 20 caracteres."

    else:

        valores["celular"] = celular or None


    # --------------------------------------------------------------------------
    # VALIDAMOS EL CORREO ELECTRÓNICO.
    # --------------------------------------------------------------------------

    if len(email) > 120:

        errores["email"] = "El correo electrónico no puede superar los 120 caracteres."

    elif email:

        consulta_email = Empleado.query.filter(
            db.func.lower(Empleado.email) == email
        )

        # En edición excluimos al empleado actual.
        if empleado_id is not None:

            consulta_email = consulta_email.filter(
                Empleado.empleado_id != empleado_id
            )

        if consulta_email.first():

            errores["email"] = "Este correo electrónico ya está registrado."

        else:

            valores["email"] = email

    else:

        valores["email"] = None


    # --------------------------------------------------------------------------
    # VALIDAMOS EL ESTADO DEL EMPLEADO.
    # --------------------------------------------------------------------------

    try:

        estado_empleado = int(estado_str)

        if estado_empleado not in (0, 1):

            errores["estado_empleado"] = "El estado seleccionado no es válido."

        else:

            valores["estado_empleado"] = estado_empleado

    except (ValueError, TypeError):

        errores["estado_empleado"] = "Seleccione un estado válido."


    return valores, errores


# ==============================================================================
# RUTA: INDEX
# ==============================================================================

@empleados_bp.route("/")
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def index():

    """Lista todos los empleados."""

    empleados = Empleado.query.order_by(
        Empleado.empleado_id.desc()
    ).all()

    return render_template(
        "empleados/index.html",
        empleados=empleados
    )


# ==============================================================================
# RUTA: SHOW
# ==============================================================================

@empleados_bp.route("/<int:empleado_id>")
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def ver(empleado_id):

    """Muestra el detalle de un empleado."""

    empleado = db.get_or_404(
        Empleado,
        empleado_id
    )

    return render_template(
        "empleados/show.html",
        empleado=empleado
    )


# ==============================================================================
# RUTA: CREATE
# ==============================================================================

@empleados_bp.route("/nuevo", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def crear():

    """Registra un nuevo empleado."""

    if request.method == "POST":

        # Validamos los datos recibidos del formulario.
        valores, errores = validar_empleado(
            request.form
        )

        # Comprobamos si existen errores.
        if errores:

            for mensaje in errores.values():

                flash(mensaje, "danger")

            return render_template(
                "empleados/create.html"
            )

        # Creamos el objeto empleado.
        nuevo_empleado = Empleado(
            **valores,
            fecha_creacion_empleado=datetime.utcnow()
        )

        # Guardamos el empleado en la base de datos.
        try:

            db.session.add(nuevo_empleado)

            db.session.commit()

            flash(
                "Empleado registrado correctamente.",
                "success"
            )

            return redirect(
                url_for(
                    "empleados.ver",
                    empleado_id=nuevo_empleado.empleado_id
                )
            )

        except IntegrityError:

            db.session.rollback()

            flash(
                "No se pudo registrar el empleado. "
                "El CI o correo electrónico ya está registrado.",
                "danger"
            )

        except Exception:

            db.session.rollback()

            flash(
                "Ocurrió un error al registrar el empleado.",
                "danger"
            )

    # Si es GET, mostramos el formulario vacío.
    return render_template(
        "empleados/create.html"
    )


# ==============================================================================
# RUTA: EDIT
# ==============================================================================

@empleados_bp.route(
    "/<int:empleado_id>/editar",
    methods=["GET", "POST"]
)
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def editar(empleado_id):

    """Actualiza los datos de un empleado."""

    empleado = db.get_or_404(
        Empleado,
        empleado_id
    )

    if request.method == "POST":

        # Validamos los datos recibidos del formulario.
        valores, errores = validar_empleado(
            request.form,
            empleado_id=empleado_id
        )

        # Comprobamos si existen errores.
        if errores:

            for mensaje in errores.values():

                flash(mensaje, "danger")

            return render_template(
                "empleados/edit.html",
                empleado=empleado
            )

        # Actualizamos los campos del empleado.
        try:

            for campo, valor in valores.items():

                setattr(
                    empleado,
                    campo,
                    valor
                )

            db.session.commit()

            flash(
                "Empleado actualizado correctamente.",
                "success"
            )

            return redirect(
                url_for(
                    "empleados.ver",
                    empleado_id=empleado.empleado_id
                )
            )

        except IntegrityError:

            db.session.rollback()

            flash(
                "No se pudo actualizar. "
                "El CI o correo electrónico ya está registrado.",
                "danger"
            )

        except Exception:

            db.session.rollback()

            flash(
                "Ocurrió un error al actualizar el empleado.",
                "danger"
            )

    # Si es GET, mostramos el formulario con los datos existentes.
    return render_template(
        "empleados/edit.html",
        empleado=empleado
    )


# ==============================================================================
# RUTA: DELETE LÓGICO - DESACTIVAR EMPLEADO
# ==============================================================================

@empleados_bp.route(
    "/<int:empleado_id>/desactivar",
    methods=["POST"]
)
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def desactivar(empleado_id):

    """Desactiva un empleado sin eliminar sus registros."""

    empleado = db.get_or_404(
        Empleado,
        empleado_id
    )

    # Comprobamos si ya está inactivo.
    if empleado.estado_empleado == 0:

        flash(
            "El empleado ya se encuentra inactivo.",
            "warning"
        )

        return redirect(
            url_for("empleados.index")
        )

    try:

        # Cambiamos el estado del empleado.
        empleado.estado_empleado = 0

        db.session.commit()

        flash(
            "Empleado desactivado correctamente.",
            "success"
        )

    except Exception:

        db.session.rollback()

        flash(
            "No se pudo desactivar el empleado.",
            "danger"
        )

    return redirect(
        url_for("empleados.index")
    )
