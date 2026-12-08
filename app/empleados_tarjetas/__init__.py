# CREACION DE BLUEPRINT PARA empleados_tarjetas.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "empleados_tarjetas".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "empleados_tarjetas_bp"
empleados_tarjetas_bp = Blueprint(
    "empleados_tarjetas", __name__, url_prefix="/empleados_tarjetas", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/empleados_tarjetas/routes.py
from app.empleados_tarjetas import routes