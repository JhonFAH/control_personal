from datetime import date, datetime
from flask import (
    render_template, request, redirect,
    url_for, flash, abort,
)
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db, csrf 
from app.models.asistencia import Asistencia, TipoAsistencia
from app.models.empleado import Empleado
from app.models.tarjeta_control import TarjetaControl
from app.models.empleado_tarjeta import EmpleadoTarjeta

from flask_login import login_required  # Importamos la librería

from flask import jsonify

from app.asistencias import asistencias_bp


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _cargar_catalogos():
    return {
        "empleados": Empleado.query.order_by(
            Empleado.apellido_pat, Empleado.apellido_mat, Empleado.nombre_emp
        ).all(),
        "tipos_asistencia": [
            (TipoAsistencia.ENTRADA, "Entrada"),
            (TipoAsistencia.SALIDA, "Salida"),
        ]
    }


def _obtener_tarjeta_activa(empleado_id):
    """Busca la tarjeta RFID que el empleado tiene asignada actualmente."""
    hoy = datetime.now()
    asignacion = EmpleadoTarjeta.query.filter(
        EmpleadoTarjeta.empleado_id == empleado_id,
        EmpleadoTarjeta.fecha_asignacion_tarjeta <= hoy,
        db.or_(
            EmpleadoTarjeta.fecha_baja_tarjeta.is_(None),
            EmpleadoTarjeta.fecha_baja_tarjeta >= hoy
        )
    ).first()
    
    return asignacion.tarjeta_control_id if asignacion else None


def _validar_asistencia(form, asistencia_id=None):
    errores = {}
    datos = {}

    empleado_id = form.get("empleado_id", type=int)
    if not empleado_id:
        errores["empleado_id"] = "Debes seleccionar un empleado."
    else:
        datos["empleado_id"] = empleado_id

    tipo = form.get("tipo_asistencia", type=int)
    if tipo not in (TipoAsistencia.ENTRADA, TipoAsistencia.SALIDA):
        errores["tipo_asistencia"] = "Debes seleccionar un tipo válido."
    else:
        datos["tipo_asistencia"] = tipo

    observacion = (form.get("observacion_asistencia") or "").strip()
    datos["observacion_asistencia"] = observacion or None

    # VALIDACIÓN CLAVE: Verificar que el empleado tenga tarjeta activa
    if datos.get("empleado_id"):
        tarjeta_id = _obtener_tarjeta_activa(datos["empleado_id"])
        if not tarjeta_id:
            errores["empleado_id"] = "Este empleado no tiene una tarjeta RFID activa asignada. Asígnele una primero."
        else:
            datos["tarjeta_control_id"] = tarjeta_id

    return errores, datos


# ---------------------------------------------------------------------------
# INDEX
# ---------------------------------------------------------------------------
@asistencias_bp.route("/", methods=["GET"])

@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def index():
    q = (request.args.get("q") or "").strip()
    fecha_filtro = request.args.get("fecha")
    tipo_filtro = request.args.get("tipo", type=int)

    query = Asistencia.query.join(Empleado)

    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Empleado.nombre_emp.ilike(like),
                Empleado.apellido_pat.ilike(like),
                Empleado.apellido_mat.ilike(like),
                Asistencia.cod_asistencia.ilike(like),
            )
        )
    
    if fecha_filtro:
        try:
            f = datetime.strptime(fecha_filtro, "%Y-%m-%d").date()
            query = query.filter(Asistencia.fecha_asistencia == f)
        except ValueError:
            pass

    if tipo_filtro in (TipoAsistencia.ENTRADA, TipoAsistencia.SALIDA):
        query = query.filter(Asistencia.tipo_asistencia == tipo_filtro)

    # Ordenar por fecha y hora descendente (las más recientes primero)
    asistencias = query.order_by(
        Asistencia.fecha_asistencia.desc(), 
        Asistencia.hora_asistencia.desc()
    ).all()
    
    catalogos = _cargar_catalogos()

    return render_template(
        "asistencias/index.html",
        asistencias=asistencias,
        q=q,
        fecha_filtro=fecha_filtro,
        tipo_filtro=tipo_filtro,
        tipos_asistencia=catalogos["tipos_asistencia"],
    )


# ---------------------------------------------------------------------------
# CREATE (Marcación de Asistencia)
# ---------------------------------------------------------------------------
@asistencias_bp.route("/create", methods=["GET", "POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def create():
    errores = {}

    if request.method == "POST":
        errores, datos = _validar_asistencia(request.form)

        if not errores:
            try:
                ahora = datetime.now()
                
                # Generar un código de asistencia único (ej. AST-20261208-1430)
                cod_generado = f"AST-{ahora.strftime('%Y%m%d-%H%M%S')}"

                asistencia = Asistencia(
                    empleado_id=datos["empleado_id"],
                    tarjeta_control_id=datos["tarjeta_control_id"],
                    cod_asistencia=cod_generado,
                    fecha_asistencia=ahora.date(),
                    hora_asistencia=ahora.time(),
                    tipo_asistencia=datos["tipo_asistencia"],
                    observacion_asistencia=datos["observacion_asistencia"],
                )
                db.session.add(asistencia)
                db.session.commit()

                flash(f"Asistencia registrada a las {ahora.strftime('%H:%M:%S')}.", "success")
                return redirect(url_for("asistencias.index")) # Redirigimos al index para seguir marcando

            except SQLAlchemyError as e:
                db.session.rollback()
                flash(f"Error al registrar la asistencia: {e}", "danger")
                errores["_general"] = "No se pudo registrar la asistencia."

    catalogos = _cargar_catalogos()
    return render_template(
        "asistencias/create.html",
        errores=errores,
        **catalogos
    )


# ---------------------------------------------------------------------------
# SHOW
# ---------------------------------------------------------------------------
@asistencias_bp.route("/<int:asistencia_id>", methods=["GET"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def show(asistencia_id):
    asistencia = db.session.get(Asistencia, asistencia_id) or abort(404)
    catalogos = _cargar_catalogos()

    return render_template(
        "asistencias/show.html",
        asistencia=asistencia,
        **catalogos
    )


# ---------------------------------------------------------------------------
# DELETE
# ---------------------------------------------------------------------------
@asistencias_bp.route("/<int:asistencia_id>/delete", methods=["POST"])
@login_required # Protegemos la ruta, para que solo accedan usuarios autenticados.

def delete(asistencia_id):
    asistencia = db.session.get(Asistencia, asistencia_id) or abort(404)
    try:
        db.session.delete(asistencia)
        db.session.commit()
        flash("Registro de asistencia eliminado.", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"No se pudo eliminar: {e}", "danger")
    return redirect(url_for("asistencias.index"))




# ---------------------------------------------------------------------------
# API PARA EL ESP32 (REGISTRO AUTOMÁTICO POR RFID)
# ---------------------------------------------------------------------------
@asistencias_bp.route("/api/marcar", methods=["POST"])

@csrf.exempt # Decimos a Flask que ignore la validación CSRF solo para la ruta de la API.

def api_marcar_asistencia():
    """
    Endpoint que recibe el ESP32.
    Recibe: {"uid": "A1B2C3D4"}
    """
    # 1. Recibir los datos JSON
    data = request.get_json(silent=True)
    if not data or "uid" not in data:
        return jsonify({"status": "error", "mensaje": "Falta el campo 'uid' en el JSON"}), 400

    uid_rfid = data.get("uid").strip().upper()

    # 2. Buscar la tarjeta en la base de datos
    tarjeta = TarjetaControl.query.filter_by(uid_rfid=uid_rfid).first()
    if not tarjeta:
        return jsonify({"status": "error", "mensaje": "Tarjeta no registrada"}), 404
    
    if tarjeta.estado_tarjeta == 0:
        return jsonify({"status": "error", "mensaje": "Tarjeta inactiva/bloqueada"}), 403

    # 3. Buscar qué empleado tiene asignada esa tarjeta HOY
    ahora = datetime.now()
    asignacion = EmpleadoTarjeta.query.filter(
        EmpleadoTarjeta.tarjeta_control_id == tarjeta.tarjeta_control_id,
        EmpleadoTarjeta.fecha_asignacion_tarjeta <= ahora,
        db.or_(
            EmpleadoTarjeta.fecha_baja_tarjeta.is_(None),
            EmpleadoTarjeta.fecha_baja_tarjeta >= ahora
        )
    ).first()

    if not asignacion:
        return jsonify({"status": "error", "mensaje": "La tarjeta no está asignada a ningún empleado actualmente"}), 403

    empleado_id = asignacion.empleado_id
    empleado = Empleado.query.get(empleado_id)

    # 4. Lógica Automática: ¿Es Entrada o Salida?
    # Buscamos si ya marcó hoy. Si ya marcó entrada, esta será salida.
    ultima_marcacion = Asistencia.query.filter_by(
        empleado_id=empleado_id, 
        fecha_asistencia=ahora.date()
    ).order_by(Asistencia.hora_asistencia.desc()).first()

    tipo = TipoAsistencia.ENTRADA
    if ultima_marcacion:
        if ultima_marcacion.tipo_asistencia == TipoAsistencia.ENTRADA:
            tipo = TipoAsistencia.SALIDA
        else:
            # Si ya marcó salida, podríamos evitar que marque otra vez o registrar otra entrada
            return jsonify({"status": "error", "mensaje": "El empleado ya completó sus marcaciones de hoy"}), 400

    # 5. Guardar la asistencia
    try:
        cod_generado = f"AST-ESP32-{ahora.strftime('%Y%m%d%H%M%S')}"
        
        nueva_asistencia = Asistencia(
            empleado_id=empleado_id,
            tarjeta_control_id=tarjeta.tarjeta_control_id,
            cod_asistencia=cod_generado,
            fecha_asistencia=ahora.date(),
            hora_asistencia=ahora.time(),
            tipo_asistencia=tipo,
            observacion_asistencia="Registro automático por lector RFID",
        )
        db.session.add(nueva_asistencia)
        db.session.commit()

        tipo_str = "ENTRADA" if tipo == TipoAsistencia.ENTRADA else "SALIDA"
        return jsonify({
            "status": "success", 
            "mensaje": f"Marcación exitosa: {tipo_str}",
            "empleado": f"{empleado.nombre_emp} {empleado.apellido_pat}",
            "tipo": tipo_str,
            "hora": ahora.strftime('%H:%M:%S')
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "mensaje": f"Error en base de datos: {str(e)}"}), 500