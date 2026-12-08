# app/models/horario_detalle.py
from app.extensions import db


class HorarioDetalle(db.Model):
    __tablename__ = "horarios_detalle"

    horario_detalle_id = db.Column(db.Integer, primary_key=True)
    horario_trabajo_id = db.Column(
        db.Integer,
        db.ForeignKey("horarios_trabajo.horario_trabajo_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    dia_semana = db.Column(db.Integer, nullable=False) # 1=lunes, 2=martes ....
    hora_inicio = db.Column(db.Time, nullable=False)
    hora_fin = db.Column(db.Time, nullable=False)
    tipo_jornada = db.Column(db.Integer, nullable=True) # 1=jornada completa, 2=media jornada
    cruza_medianoche = db.Column(db.Boolean, nullable=False, default=False)

    # Relacion con tabla horarios_trabajo
    horario_trabajo = db.relationship("HorarioTrabajo", back_populates="horarios_detalle")

    def __repr__(self):
        return (
            f"<HorarioDetalle id={self.horario_detalle_id} "
            f"ht={self.horario_trabajo_id} dia={self.dia_semana} "
            f"{self.hora_inicio}-{self.hora_fin}>"
        )






