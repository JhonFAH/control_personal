# app/models/vacacion_saldo.py
from app.extensions import db


class VacacionSaldo(db.Model):
    __tablename__ = "vacaciones_saldo"

    vacacion_saldo_id = db.Column(db.Integer, primary_key=True)
    empleado_id = db.Column(
        db.Integer,
        db.ForeignKey("empleados.empleado_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    gestion = db.Column(db.Date, nullable=False)
    dias_otorgados = db.Column(db.Numeric(5, 1), nullable=False)
    dias_tomados = db.Column(db.Numeric(5, 1), nullable=False, default=0)
    dias_restantes = db.Column(db.Numeric(5, 1), nullable=False)
    dias_acumulados = db.Column(db.Numeric(5, 1), nullable=False, default=0)
    fecha_creacion_registro = db.Column(db.Date, nullable=False)

    # Relacion con tabla empleado.
    empleado = db.relationship("Empleado", back_populates="vacaciones_saldo")

    def __repr__(self):
        return (
            f"<VacacionSaldo {self.vacacion_saldo_id} emp={self.empleado_id} "
            f"gestion={self.gestion} restantes={self.dias_restantes}>"
        )