
# CFEACION DE BLUEPRINT PARA auth.

# Importamos libreria blueprint, para manejar las rutas dentro de "auth".
from flask import Blueprint

# # Creamos el objeto Bluerint llamado "auth_bp", y ponemos un prefijo "/auth". debajo de esa ruta estaran las demas rutas que creemos.
auth_bp = Blueprint("auth", __name__, url_prefix="/auth", template_folder="templates")

# Importamos las rutas que estan dentro de app/auth/routes.py
from app.auth import routes





