from datetime import datetime # Importamos datetime para registrar fechas y horas automáticamente.
from app.extensions import db # Importamos el objeto db desde app/extensions.


# Creamos el modelo "empleados".
class Empleado(db.Model):

    # Nombre de la tabla en SQLite.
    __tablename__ = "empleados"

    # Columnas de la tabla.
    empleado_id = db.Column(db.Integer, primary_key=True) # Clave primaria del empleado.    
    nombre_emp = db.Column(db.String(100), nullable=False) # Nombres del empleado.
    apellido_pat = db.Column(db.String(100), nullable=False) # Apellido paterno del empleado.
    apellido_mat = db.Column(db.String(100), nullable=True) # Apellido materno opcional.
    ci_emp = db.Column(db.String(20), unique=True, nullable=False) # Cédula de identidad única del empleado.
    ci_extencion_emp = db.Column(db.String(5), nullable= False)
    fecha_nac_emp = db.Column(db.DateTime, default=datetime.utcnow, nullable=True)
    celular = db.Column(db.String(20), nullable=True) # Teléfono de contacto.
    email = db.Column(db.String(120), unique=True, nullable=True) # Correo electrónico del empleado.
    estado_empleado = db.Column(db.Integer, default=1, nullable=False) # Estado del empleado (ej. 1 = activo, 0 = inactivo).
    fecha_creacion_empleado = db.Column(db.DateTime, default=datetime.utcnow, nullable=False) # Fecha de registro.

    # Relación con la tabla usuarios (un empleado puede tener un usuario vinculado).
    usuarios = db.relationship("Usuario", backref="empleado", lazy=True)
    
    # Relacion con tablas contratos.
    contratos = db.relationship("Contrato", back_populates="empleado")

     # Relación con el histórico de sueldos.
    historicos_sueldo = db.relationship(
        "HistoricoSueldo",
        back_populates="empleado"
    )

    # Relación con tabla vacaciones.
    vacaciones = db.relationship(
        "Vacacion",
        back_populates="empleado"
    )

    # Relacion con vacaciones_saldo.
    vacaciones_saldo = db.relationship(
        "VacacionSaldo",
        back_populates="empleado",
    )
    
    # Relacion con tabla empleados_tarjetas.
    empleados_tarjetas = db.relationship("EmpleadoTarjeta", back_populates="empleado")
    
    # Relacion con tabla asistencias.
    asistencias = db.relationship("Asistencia", back_populates="empleado")
    

    # Relacion con tabla  empleados_horarios.
    empleados_horarios = db.relationship("EmpleadoHorario", back_populates="empleado")
    
    # Relacion con tabla permisos.
    # En tu modelo Permiso:
    permisos = db.relationship("Permiso", back_populates="empleado")

    # Método para representar el objeto en consola o logs.
    def __repr__(self):
        return f"<Empleado {self.nombre_emp} {self.apellido_pat} (id={self.empleado_id})>"




