# CREACION DE BLUEPRINT PARA empleados.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "empleados".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "empleados_bp"
empleados_bp = Blueprint(
    "empleados", __name__, url_prefix="/empleados", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/empleados/routes.py
from app.empleados import routes