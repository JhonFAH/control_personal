# CREACION DE BLUEPRINT PARA asistencias.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "horarios_trabajo".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "horarios_trabajo_bp"
horarios_trabajo_bp = Blueprint(
    "horarios_trabajo", __name__, url_prefix="/horarios_trabajo", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/horarios_trabajo/routes.py
from app.horarios_trabajo import routes