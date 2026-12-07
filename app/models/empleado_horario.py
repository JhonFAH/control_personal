# app/models/empleado_horario.py
from app.extensions import db


class EmpleadoHorario(db.Model):
    __tablename__ = "empleados_horarios"

    empleado_horario_id = db.Column(db.Integer, primary_key=True)
    
    horario_trabajo_id = db.Column(
        db.Integer,
        db.ForeignKey("horarios_trabajo.horario_trabajo_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    empleado_id = db.Column(
        db.Integer,
        db.ForeignKey("empleados.empleado_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    fecha_asignacion_horario = db.Column(db.Date, nullable=False)
    estado = db.Column(db.Integer, nullable=False, default=1) # 1=horario activo 0=horario inactivo
    fecha_inicio = db.Column(db.Date, nullable=False)
    fecha_fin = db.Column(db.Date, nullable=True)

    # Relacion con tabla empleados.
    empleado = db.relationship("Empleado", back_populates="empleados_horarios")
    
    # Relacion con tabla horarios_trabajo.
    horario_trabajo = db.relationship("HorarioTrabajo", back_populates="empleados_horarios")

    def __repr__(self):
        return (
            f"<EmpleadoHorario {self.empleado_horario_id} "
            f"emp={self.empleado_id} ht={self.horario_trabajo_id} estado={self.estado}>"
        )