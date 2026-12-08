# CREACION DE BLUEPRINT PARA asistencias.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "asistencias".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "asistencias_bp"
asistencias_bp = Blueprint(
    "asistencias", __name__, url_prefix="/asistencias", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/asistencias/routes.py
from app.asistencias import routes