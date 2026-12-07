# CREACION DE BLUEPRINT PARA asistencias.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "puestos".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "puestos_bp"
puestos_bp = Blueprint(
    "puestos", __name__, url_prefix="/puestos", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/puestos/routes.py
from app.puestos import routes