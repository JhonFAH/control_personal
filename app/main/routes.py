# CREACION DE RUTAS.

from flask import render_template
from flask_login import login_required # login_required protege todas las rutas para usuarios autenticados.
from app.models import Usuario # Importamos el modelo User.

from app.main import main_bp # importamos el blueprint "main_bp".

@main_bp.route("/")
def index():
    return render_template('main/index.html')

@main_bp.route("/dashboard")
@login_required # Protejemos la ruta con login_required.
def dashboard():
    return render_template('main/dashboard.html')

