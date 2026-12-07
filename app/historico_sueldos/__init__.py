# CREACION DE BLUEPRINT PARA asistencias.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "historico_sueldos".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "historico_sueldos_bp"
historico_sueldos_bp = Blueprint(
    "historico_sueldos", __name__, url_prefix="/historico_sueldos", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/historico_sueldos/routes.py
from app.historico_sueldos import routes