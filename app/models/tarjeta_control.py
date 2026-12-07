from datetime import datetime
from app.extensions import db

class TarjetaControl(db.Model):
    __tablename__ = "tarjetas_control"

    tarjeta_control_id = db.Column(db.Integer, primary_key=True)
    uid_rfid = db.Column(db.String(50), unique=True, nullable=False)
    estado_tarjeta = db.Column(db.Integer, default=1, nullable=False) # 1= activo , 0=inactivo.
    fecha_registro_tarjeta = db.Column(db.DateTime,default=datetime.utcnow,nullable=False)

    #Relacion con con tablas empleados_tarjetas.
    empleados_tarjetas = db.relationship("EmpleadoTarjeta",back_populates="tarjeta_control")
    
    # Relacion con tabla asistencias.
    asistencias = db.relationship("Asistencia",back_populates="tarjeta_control")

    def __repr__(self):
        return (
            f"<TarjetaControl id={self.tarjeta_control_id} "
            f"cod={self.cod_tarjeta_control} uid={self.uid_rfid}>"
        )



