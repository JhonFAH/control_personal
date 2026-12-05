# CFEACION DE BLUEPRINT PARA main.

# Importamos la libreria Blueprint, para manejar las rutas dentro de "main".
from flask import Blueprint

# Creamos el objeto Bluerint llamado "main_bp"
main_bp = Blueprint("main", __name__, url_prefix="", template_folder="templates")

# Importamos las rutas que estan dentro de app/main/routes.py
from app.main import routes


