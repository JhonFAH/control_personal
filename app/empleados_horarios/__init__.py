# CREACION DE BLUEPRINT PARA asistencias.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "empleados_horarios".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "empleados_horarios_bp"
empleados_horarios_bp = Blueprint(
    "empleados_horarios", __name__, url_prefix="/empleados_horarios", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/empleados_horarios/routes.py
from app.empleados_horarios import routes