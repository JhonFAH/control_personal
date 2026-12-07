from datetime import datetime # Importamos datetime para registrar fechas y horas automáticamente.
from app.extensions import db # Importamos el objeto db desde app/extensions.



class EmpleadoTarjeta(db.Model):
    __tablename__ = "empleados_tarjetas"

    empleado_tarjeta_id = db.Column(db.Integer, primary_key=True)
    tarjeta_control_id = db.Column(db.Integer,db.ForeignKey("tarjetas_control.tarjeta_control_id"),nullable=False)
    empleado_id = db.Column(db.Integer,db.ForeignKey("empleados.empleado_id"),nullable=False)
    fecha_asignacion_tarjeta = db.Column(db.DateTime, default= datetime.utcnow, nullable=True)
    fecha_baja_tarjeta = db.Column(db.DateTime, default=datetime.utcnow, nullable=True)

    # Relacion con tabla empleados.
    empleado = db.relationship("Empleado", back_populates="empleados_tarjetas")
    
    # Relacion con tabla tarjetas_control.
    tarjeta_control = db.relationship("TarjetaControl",back_populates="empleados_tarjetas")

    def __repr__(self):
        return (
            f"<EmpleadoTarjeta id={self.empleado_tarjeta_id} "
            f"cod={self.empleado_tarjeta_id} empleado_id={self.empleado_id}>"
        )