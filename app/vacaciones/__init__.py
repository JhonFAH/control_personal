# CREACION DE BLUEPRINT PARA asistencias.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "vacaciones".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "vacaciones_bp"
vacaciones_bp = Blueprint(
    "vacaciones", __name__, url_prefix="/vacaciones", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/vacaciones/routes.py
from app.vacaciones import routes