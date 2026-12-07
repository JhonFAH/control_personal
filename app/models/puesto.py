# app/models/puesto.py
from app.extensions import db

class Puesto(db.Model):
    __tablename__ = "puestos"

    puesto_id = db.Column(db.Integer, primary_key=True)
    nombre_puesto = db.Column(db.String(35), nullable=False)
    descripcion_puesto = db.Column(db.String(50), nullable=True)
    estado_puesto = db.Column(db.Integer, nullable=False, default=1)
    fecha_creacion_puesto = db.Column(db.Date, nullable=False)

    # Relacion con contratos.
    contratos = db.relationship("Contrato", back_populates="puesto")

    def __repr__(self):
        return f"<Puesto {self.puesto_id} - {self.nombre_puesto}>"


