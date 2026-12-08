
# CFEACION DE BLUEPRINT PARA permisos.

# Importamos libreria blueprint, para manejar las rutas dentro de "permisos".
from flask import Blueprint

# # Creamos el objeto Bluerint llamado "permisos_bp", y ponemos un prefijo "/permisos". debajo de esa ruta estaran las demas rutas que creemos.
permisos_bp = Blueprint("permisos", __name__, url_prefix="/permisos", template_folder="templates")

# Importamos las rutas que estan dentro de app/permisos/routes.py
from app.permisos import routes





