# app/models/horario_trabajo.py
from app.extensions import db


class HorarioTrabajo(db.Model):
    __tablename__ = "horarios_trabajo"

    horario_trabajo_id = db.Column(db.Integer, primary_key=True)
    turno_ht = db.Column(db.String(10), nullable=False)
    tolerancia_atrazo_ht = db.Column(db.Time, nullable=False)
    fecha_creacion_horario = db.Column(db.Date, nullable=False)
    estado_ht = db.Column(db.Integer, nullable=False, default=1)

    # Relacion con tabla empleados_horarios.
    empleados_horarios = db.relationship(
        "EmpleadoHorario",
        back_populates="horario_trabajo",
    )
    
    # Relacion con tabla horarios_detalle.
    horarios_detalle = db.relationship(
        "HorarioDetalle",
        back_populates="horario_trabajo",
    )

    def __repr__(self):
        return f"<HorarioTrabajo {self.horario_trabajo_id} - {self.turno_ht}>"




