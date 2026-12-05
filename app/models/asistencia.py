from datetime import date, time, datetime
from app.extensions import db


class TipoAsistencia:
    ENTRADA = 1
    SALIDA = 2

class Asistencia(db.Model):
    __tablename__ = "asistencias"

    asistencia_id = db.Column(db.Integer, primary_key=True)
    empleado_id = db.Column(db.Integer,db.ForeignKey("empleados.empleado_id"),nullable=False)
    tarjeta_control_id = db.Column(db.Integer,db.ForeignKey("tarjetas_control.tarjeta_control_id"),nullable=False)
    cod_asistencia = db.Column(db.String(20), nullable=False)
    fecha_asistencia = db.Column(db.Date, default=date.today, nullable=False)
    hora_asistencia = db.Column(db.Time,default=lambda: datetime.now().time(),nullable=False,)
    tipo_asistencia = db.Column(db.Integer,default=TipoAsistencia.ENTRADA,nullable=False)
    observacion_asistencia = db.Column(db.String(40),nullable=True)

    # Relaciones
    empleado = db.relationship("Empleado",backref=db.backref("asistencias", lazy=True))
    tarjeta_control = db.relationship("TarjetaControl",backref=db.backref("asistencias", lazy=True))

    def __repr__(self):
        return (
            f"<Asistencia id={self.asistencia_id} "
            f"empleado_id={self.empleado_id} fecha={self.fecha_asistencia} "
            f"hora={self.hora_asistencia}>"
        )