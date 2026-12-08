# CREACION DE BLUEPRINT PARA asistencias.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "tarjetas_control".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "tarjetas_control_bp"
tarjetas_control_bp = Blueprint(
    "tarjetas_control", __name__, url_prefix="/tarjetas_control", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/tarjetas_control/routes.py
from app.tarjetas_control import routes