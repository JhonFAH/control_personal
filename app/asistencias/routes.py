from datetime import date, datetime
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.asistencia import Asistencia, TipoAsistencia
from app.models.empleado import Empleado
from app.models.tarjeta_control import TarjetaControl  # Ajusta la ruta si está en otro archivo

# Si ya creaste asistencias_bp en app/asistencias/__init__.py, puedes importarlo desde allí:
# from app.asistencias import asistencias_bp
asistencias_bp = Blueprint("asistencias", __name__, url_prefix="/asistencias")


# ==============================================================================
# FUNCIONES AUXILIARES DE PARSEO
# ==============================================================================

def _parsear_fecha(fecha_str):
    """Convierte 'YYYY-MM-DD' de un input type='date' a objeto date."""
    if not fecha_str:
        return None
    return datetime.strptime(fecha_str.strip(), "%Y-%m-%d").date()


def _parsear_hora(hora_str):
    """
    Convierte 'HH:MM' o 'HH:MM:SS' de un input type='time' a objeto time.
    Si el navegador envía '08:30', strptime('%H:%M') lo convierte a time(8, 30).
    """
    if not hora_str:
        return None
    valor = hora_str.strip()
    for formato in ("%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(valor, formato).time()
        except ValueError:
            continue
    raise ValueError("Formato de hora inválido")


# ==============================================================================
# RUTAS CRUD DE ASISTENCIAS
# ==============================================================================

@asistencias_bp.route("/")
@login_required
def index():
    """
    READ (Listado): Muestra el registro de asistencias ordenado por fecha y hora
    más recientes primero, junto con las opciones para filtrar o crear.
    """
    asistencias = (
        Asistencia.query.order_by(
            Asistencia.fecha_asistencia.desc(),
            Asistencia.hora_asistencia.desc(),
            Asistencia.asistencia_id.desc(),
        ).all()
    )
    return render_template(
        "asistencias/index.html",
        asistencias=asistencias,
        TipoAsistencia=TipoAsistencia,
    )


@asistencias_bp.route("/<int:asistencia_id>")
@login_required
def ver(asistencia_id):
    """
    READ (Detalle): Muestra los datos completos de una marcación de asistencia
    (empleado, tarjeta de control, código, fecha, hora, tipo y observación).
    """
    asistencia = Asistencia.query.get_or_404(asistencia_id)
    return render_template(
        "asistencias/detalle.html",
        asistencia=asistencia,
        TipoAsistencia=TipoAsistencia,
    )


@asistencias_bp.route("/nuevo", methods=["GET", "POST"])
@login_required
def crear():
    """
    CREATE (Registro): Muestra el formulario para registrar una asistencia (GET)
    o guarda el nuevo registro en la base de datos (POST).
    """
    empleados = Empleado.query.filter_by(estado_empleado=1).order_by(Empleado.apellido_pat).all()
    tarjetas = TarjetaControl.query.order_by(TarjetaControl.tarjeta_control_id.desc()).all()

    if request.method == "POST":
        # 1. Extraer y limpiar los datos enviados desde el formulario.
        empleado_id_str = request.form.get("empleado_id", "").strip()
        tarjeta_id_str = request.form.get("tarjeta_control_id", "").strip()
        cod_asistencia = request.form.get("cod_asistencia", "").strip()
        fecha_str = request.form.get("fecha_asistencia", "").strip()
        hora_str = request.form.get("hora_asistencia", "").strip()
        tipo_str = request.form.get("tipo_asistencia", str(TipoAsistencia.ENTRADA)).strip()
        observacion_raw = request.form.get("observacion_asistencia", "").strip()

        # Respeta el límite de 40 caracteres definido en db.String(40).
        observacion_asistencia = observacion_raw[:40] if observacion_raw else None

        # 2. Validar campos obligatorios (NOT NULL en el modelo).
        if not empleado_id_str or not tarjeta_id_str or not cod_asistencia:
            flash("Empleado, tarjeta de control y código de asistencia son obligatorios.", "danger")
            return render_template(
                "asistencias/form.html",
                asistencia=None,
                empleados=empleados,
                tarjetas=tarjetas,
                TipoAsistencia=TipoAsistencia,
            )

        # 3. Convertir claves foráneas y tipo de asistencia a enteros.
        try:
            empleado_id = int(empleado_id_str)
            tarjeta_control_id = int(tarjeta_id_str)
            tipo_asistencia = int(tipo_str)
        except ValueError:
            flash("Valores numéricos inválidos en empleado, tarjeta o tipo.", "danger")
            return render_template(
                "asistencias/form.html",
                asistencia=None,
                empleados=empleados,
                tarjetas=tarjetas,
                TipoAsistencia=TipoAsistencia,
            )

        if tipo_asistencia not in (TipoAsistencia.ENTRADA, TipoAsistencia.SALIDA):
            tipo_asistencia = TipoAsistencia.ENTRADA

        # 4. Convertir fecha y hora; si se dejan vacías al crear, usar fecha y hora actuales.
        try:
            fecha_asistencia = _parsear_fecha(fecha_str) if fecha_str else date.today()
            hora_asistencia = _parsear_hora(hora_str) if hora_str else datetime.now().time()
        except ValueError:
            flash("La fecha o la hora no tienen un formato válido.", "danger")
            return render_template(
                "asistencias/form.html",
                asistencia=None,
                empleados=empleados,
                tarjetas=tarjetas,
                TipoAsistencia=TipoAsistencia,
            )

        # 5. Instanciar el modelo Asistencia.
        nueva_asistencia = Asistencia(
            empleado_id=empleado_id,
            tarjeta_control_id=tarjeta_control_id,
            cod_asistencia=cod_asistencia,
            fecha_asistencia=fecha_asistencia,
            hora_asistencia=hora_asistencia,
            tipo_asistencia=tipo_asistencia,
            observacion_asistencia=observacion_asistencia,
        )

        # 6. Guardar en la base de datos manejando errores de integridad.
        try:
            db.session.add(nueva_asistencia)
            db.session.commit()
            flash("Asistencia registrada correctamente.", "success")
            return redirect(url_for("asistencias.index"))
        except IntegrityError:
            db.session.rollback()
            flash(
                "Error de integridad: verifica que el empleado y la tarjeta existan o que el código no esté duplicado.",
                "danger",
            )
            return render_template(
                "asistencias/form.html",
                asistencia=nueva_asistencia,
                empleados=empleados,
                tarjetas=tarjetas,
                TipoAsistencia=TipoAsistencia,
            )

    # En GET, renderiza el formulario vacío.
    return render_template(
        "asistencias/form.html",
        asistencia=None,
        empleados=empleados,
        tarjetas=tarjetas,
        TipoAsistencia=TipoAsistencia,
    )


@asistencias_bp.route("/<int:asistencia_id>/editar", methods=["GET", "POST"])
@login_required
def editar(asistencia_id):
    """
    UPDATE (Edición): Carga una asistencia existente (GET) o actualiza sus datos
    en la base de datos (POST).
    """
    asistencia = Asistencia.query.get_or_404(asistencia_id)
    empleados = Empleado.query.order_by(Empleado.apellido_pat).all()
    tarjetas = TarjetaControl.query.order_by(TarjetaControl.tarjeta_control_id.desc()).all()

    if request.method == "POST":
        empleado_id_str = request.form.get("empleado_id", "").strip()
        tarjeta_id_str = request.form.get("tarjeta_control_id", "").strip()
        cod_asistencia = request.form.get("cod_asistencia", "").strip()
        fecha_str = request.form.get("fecha_asistencia", "").strip()
        hora_str = request.form.get("hora_asistencia", "").strip()
        tipo_str = request.form.get("tipo_asistencia", str(asistencia.tipo_asistencia)).strip()
        observacion_raw = request.form.get("observacion_asistencia", "").strip()

        observacion_asistencia = observacion_raw[:40] if observacion_raw else None

        if not empleado_id_str or not tarjeta_id_str or not cod_asistencia:
            flash("Empleado, tarjeta de control y código de asistencia son obligatorios.", "danger")
            return render_template(
                "asistencias/form.html",
                asistencia=asistencia,
                empleados=empleados,
                tarjetas=tarjetas,
                TipoAsistencia=TipoAsistencia,
            )

        try:
            empleado_id = int(empleado_id_str)
            tarjeta_control_id = int(tarjeta_id_str)
            tipo_asistencia = int(tipo_str)
        except ValueError:
            flash("Valores numéricos inválidos en empleado, tarjeta o tipo.", "danger")
            return render_template(
                "asistencias/form.html",
                asistencia=asistencia,
                empleados=empleados,
                tarjetas=tarjetas,
                TipoAsistencia=TipoAsistencia,
            )

        if tipo_asistencia not in (TipoAsistencia.ENTRADA, TipoAsistencia.SALIDA):
            tipo_asistencia = asistencia.tipo_asistencia

        try:
            fecha_parseada = _parsear_fecha(fecha_str)
            hora_parseada = _parsear_hora(hora_str)
            if not fecha_parseada or not hora_parseada:
                raise ValueError("Fecha y hora requeridas")
        except ValueError:
            flash("La fecha o la hora no tienen un formato válido.", "danger")
            return render_template(
                "asistencias/form.html",
                asistencia=asistencia,
                empleados=empleados,
                tarjetas=tarjetas,
                TipoAsistencia=TipoAsistencia,
            )

        # Actualizar atributos del registro existente.
        asistencia.empleado_id = empleado_id
        asistencia.tarjeta_control_id = tarjeta_control_id
        asistencia.cod_asistencia = cod_asistencia
        asistencia.fecha_asistencia = fecha_parseada
        asistencia.hora_asistencia = hora_parseada
        asistencia.tipo_asistencia = tipo_asistencia
        asistencia.observacion_asistencia = observacion_asistencia

        try:
            db.session.commit()
            flash("Asistencia actualizada correctamente.", "success")
            return redirect(url_for("asistencias.index"))
        except IntegrityError:
            db.session.rollback()
            flash(
                "No se pudo actualizar: revisa las relaciones de empleado/tarjeta o restricciones de la tabla.",
                "danger",
            )
            return render_template(
                "asistencias/form.html",
                asistencia=asistencia,
                empleados=empleados,
                tarjetas=tarjetas,
                TipoAsistencia=TipoAsistencia,
            )

    return render_template(
        "asistencias/form.html",
        asistencia=asistencia,
        empleados=empleados,
        tarjetas=tarjetas,
        TipoAsistencia=TipoAsistencia,
    )


@asistencias_bp.route("/<int:asistencia_id>/eliminar", methods=["POST"])
@login_required
def eliminar(asistencia_id):
    """
    DELETE (Eliminación): Elimina un registro de asistencia por su ID
    mediante petición POST.
    """
    asistencia = Asistencia.query.get_or_404(asistencia_id)

    try:
        db.session.delete(asistencia)
        db.session.commit()
        flash("Registro de asistencia eliminado correctamente.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("No se pudo eliminar el registro por restricciones de integridad.", "danger")

    return redirect(url_for("asistencias.index"))