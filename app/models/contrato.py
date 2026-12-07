# app/models/contrato.py
from app.extensions import db


class Contrato(db.Model):
    __tablename__ = "contratos"

    contrato_id = db.Column(db.Integer, primary_key=True)
    empleado_id = db.Column(
        db.Integer,
        db.ForeignKey("empleados.empleado_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    puesto_id = db.Column(
        db.Integer,
        db.ForeignKey("puestos.puesto_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    fecha_inicio_c = db.Column(db.Date, nullable=False)
    fecha_fin_c = db.Column(db.Date, nullable=True)
    fecha_retiro_real = db.Column(db.Date, nullable=True)
    motivo_retiro = db.Column(db.String(125), nullable=True)
    sueldo_acordado = db.Column(db.Numeric(15, 2), nullable=False)
    tipo_contrato = db.Column(db.Integer, nullable=False)
    estado_contrato = db.Column(db.Integer, nullable=False, default=1) # !=activo 0=inactivo
    fecha_creacion_contrato = db.Column(db.Date, nullable=False)

    empleado = db.relationship("Empleado", back_populates="contratos")
    
    # Relacion con puestos.
    puesto = db.relationship("Puesto", back_populates="contratos")
    
    # Relacion con historico_sueldos
    historicos_sueldo = db.relationship(
        "HistoricoSueldo",
        back_populates="contrato",
    )

    def __repr__(self):
        return (
            f"<Contrato {self.contrato_id} emp={self.empleado_id} "
            f"puesto={self.puesto_id} estado={self.estado_contrato}>"
        )

