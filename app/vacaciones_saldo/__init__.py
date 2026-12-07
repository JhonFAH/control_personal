# CREACION DE BLUEPRINT PARA vacaciones_saldo.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "vacaciones_saldo".
from flask import Blueprint

# Creamos el objeto Blueprint llamado "vacaciones_saldo_bp"
vacaciones_saldo_bp = Blueprint(
    "vacaciones_saldo", __name__, url_prefix="/vacaciones_saldo", template_folder="templates"
)

# Importamos las rutas que estan dentro de app/vacaciones_saldo/routes.py
from app.vacaciones_saldo import routes