
from datetime import datetime # Importamos datetime para registrar fecha y horas automaticamente.

from app.extensions import db # Importamos el objeto db desde app/extensions.

# Creamos el modelo "roles".
class Rol(db.Model):
    
    # Nombre de la tabla en SQLite.
    __tablename__ = "roles" 
    
    # Columnas de la tabla (alineadas con el diagrama).
    rol_id = db.Column(db.Integer, primary_key=True) # Clave primaria del rol.
    nombre_rol = db.Column(db.String(75), unique=True, nullable=False) # Nombre único del rol.
    descripcion_rol = db.Column(db.String(225), nullable=True) # Descripción opcional del rol.
    estado_rol = db.Column(db.Integer, default=1, nullable=False) # Estado del rol (ej. 1 = activo, 0 = inactivo).
    fecha_creacion_rol = db.Column(db.DateTime, default=datetime.utcnow, nullable=False) # Fecha de creación.

    # Relación con la tabla intermedia usuarios_roles.
    usuarios_roles = db.relationship("UsuarioRol", backref="rol", lazy=True)
    
    # Método para representar el objeto en consola o logs.
    def __repr__(self):
        return f"<Rol {self.nombre_rol} (id={self.rol_id})>"
    

    