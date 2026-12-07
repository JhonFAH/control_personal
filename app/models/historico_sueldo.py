# app/models/historico_sueldo.py
from app.extensions import db

class HistoricoSueldo(db.Model):
    __tablename__ = "historico_sueldos"

    historico_sueldo_id = db.Column(db.Integer, primary_key=True)
    empleado_id = db.Column(
        db.Integer,
        db.ForeignKey("empleados.empleado_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    contrato_id = db.Column(
        db.Integer,
        db.ForeignKey("contratos.contrato_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sueldo = db.Column(db.Numeric(15, 2), nullable=False)
    porcentaje_incremento_aplicado = db.Column(db.Numeric(5, 2), nullable=True)
    motivo_incremento = db.Column(db.String(225), nullable=True)
    fecha_inicio_sueldo = db.Column(db.Date, nullable=False)
    fecha_fin_sueldo = db.Column(db.Date, nullable=True)
    fecha_registro_hs = db.Column(db.Date, nullable=False)

    # Relacion con Empleado.
    empleado = db.relationship("Empleado", back_populates="historicos_sueldo")
    
    # Relacion con contratos.
    contrato = db.relationship("Contrato", back_populates="historicos_sueldo")

    def __repr__(self):
        return (
            f"<HistoricoSueldo id={self.historico_sueldo_id} "
            f"emp={self.empleado_id} contrato={self.contrato_id} "
            f"sueldo={self.sueldo}>"
        )