from datetime import datetime # Importamos datetime para registrar fecha y hora automáticamente.
from flask_login import UserMixin # Importamos UserMixin, una clase proporcionada por Flask-Login.

                                    # ¿Para qué sirve?
                                    # Flask-Login necesita conocer ciertas características del usuario para poder gestionar sus sesiones.
                                    # Por ejemplo:
                                    # - Saber si el usuario está autenticado.
                                    # - Saber si su cuenta está activa.
                                    # - Saber si puede acceder a contenido protegido.
                                    # - Obtener el identificador del usuario.
                                    # UserMixin proporciona automáticamente estas propiedades y métodos

from app.extensions import db # Importamos el objeto db.

# Creamos el modelo Usuario.
class Usuario(db.Model,UserMixin):
    
    # Nombre de la tabla en SQLite.
    __tablename__ = "usuarios" 
    
    # Columnas de la tabla.
    usuario_id = db.Column(db.Integer,primary_key=True)
    empleado_id = db.Column(db.Integer, db.ForeignKey("empleados.empleado_id"), nullable=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    estado_usuario = db.Column(db.Integer, default=1, nullable=False) # Estado del usuario (ej. 1 = activo, 0 = inactivo).
    fecha_creacion_usuario = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relacion con la tabla intermedia usuarios_roles.
    usuaruios_roles = db.relationship("UsuarioRol", backref="usuario", lazy=True)

    def __repr__(self):
        return f"<Usuario {self.username} (id={self.usuario_id})>"

    def get_id(self): # Le decimos a Flask-Login que usuario esta conectado.
        return str(self.usuario_id)
    
    

