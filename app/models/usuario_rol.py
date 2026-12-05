from datetime import datetime # Importamos datetime para registrar fecha y hora automáticamente.
from app.extensions import db # Importamos el objeto db desde app/extensions.


# Creamos el modelo "usuarios_roles" (tabla intermedia entre usuarios y roles).
class UsuarioRol(db.Model):

    # Nombre de la tabla en SQLite.
    __tablename__ = "usuarios_roles"

    # Columnas de la tabla (alineadas con el diagrama).
    usuario_rol_id = db.Column(db.Integer, primary_key=True) # Clave primaria de la asignación.
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.usuario_id"), nullable=False) # Referencia al usuario.
    rol_id = db.Column(db.Integer, db.ForeignKey("roles.rol_id"), nullable=False) # Referencia al rol.
    fecha_creacion_ur = db.Column(db.DateTime, default=datetime.utcnow, nullable=False) # Fecha en que se asignó el rol.

    # Método para representar el objeto en consola o logs.
    def __repr__(self):
        return f"<UsuarioRol usuario_id={self.usuario_id} rol_id={self.rol_id}>"


