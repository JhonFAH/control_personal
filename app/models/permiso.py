from datetime import date, time, datetime
from app.extensions import db


class Permiso(db.Model):
    __tablename__ = "permisos"

    permiso_id = db.Column(db.Integer, primary_key=True)
    empleado_id = db.Column(
        db.Integer, 
        db.ForeignKey("empleados.empleado_id", ondelete="CASCADE"), 
        nullable=False
    )
    tipo_permiso = db.Column(db.String(50), nullable=False) # Ej. "Médico", "Personal", "Estudio"
    motivo_permiso = db.Column(db.String(50), nullable=True)
    fecha_inicio_permiso = db.Column(db.Date, nullable=False)
    fecha_fin_permiso = db.Column(db.Date, nullable=False)
    hora_inicio_permiso = db.Column(db.Time, nullable=True)
    hora_fin_permiso = db.Column(db.Time, nullable=True)
    estado_permiso = db.Column(db.Integer, nullable=False, default=1) # 1=Pendiente, 2=Aprobado, 3=Rechazado
    tipo_duracion = db.Column(db.Integer, nullable=False, default=1) # 1=Por horas, 2=Por días completos
    fecha_creacion_permiso = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relación con el empleado
    empleado = db.relationship("Empleado", back_populates="permisos")

    def __repr__(self):
        return (
            f"<Permiso {self.permiso_id} emp={self.empleado_id} "
            f"tipo={self.tipo_permiso} estado={self.estado_permiso}>"
        )