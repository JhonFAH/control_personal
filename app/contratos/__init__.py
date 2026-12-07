# CREACION DE BLUEPRINT PARA asistencias.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "contratos".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "contratos_bp"
contratos_bp = Blueprint(
    "contratos", __name__, url_prefix="/contratos", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/contratos/routes.py
from app.contratos import routes