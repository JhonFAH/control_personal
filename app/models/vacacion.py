# app/models/vacacion.py
from app.extensions import db


class Vacacion(db.Model):
    __tablename__ = "vacaciones"

    vacacion_id = db.Column(db.Integer, primary_key=True)
    empleado_id = db.Column(
        db.Integer,
        db.ForeignKey("empleados.empleado_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dias_solicitado = db.Column(db.Numeric(5, 1), nullable=False)
    estado_vacacion = db.Column(db.Integer, nullable=False, default=1) # 1=Pendiente, 2=Aprobada, 3=Rechazada, 0=Cancelada
    fecha_solicitud_v = db.Column(db.Date, nullable=False)
    fecha_respuesta_v = db.Column(db.Date, nullable=True)
    fecha_inicio_v = db.Column(db.Date, nullable=False)
    fecha_fin_v = db.Column(db.Date, nullable=False)

    # Relacion con tabla empleados.
    empleado = db.relationship("Empleado", back_populates="vacaciones")


    def __repr__(self):
        return (
            f"<Vacacion {self.vacacion_id} emp={self.empleado_id} "
            f"dias={self.dias_solicitado} estado={self.estado_vacacion}>"
        )