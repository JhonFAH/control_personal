# Creamos la aplicacion (Aplication Factory).


from flask import Flask
from flask_migrate import Migrate
from app.extensions import db, bcrypt, login_manager, csrf # Importamos los 3 elementos que definimos en extensions.py.

migrate = Migrate()

# Importamos los modelos.
from app.models import (
        Usuario,
    )


# Creamos la aplicacion
def create_app():
    app = Flask(__name__)
    
    app.config.from_object("app.config.Config") # Cargamos todas las configuraciones de app/config.py en la configuracion de la aplicacion.

    # Inicializamos la extenciones que creamos en extensions.py.Aquí conectamos las extensiones con nuestra aplicación Flask.
                                                                # Diferencia:
                                                                # - En extensions.py creamos las extensiones.
                                                                # - En create_app() las inicializamos para nuestra aplicación.
    db.init_app(app)# Inicializacion de la base de datos. SQLAlchemy ya puede trabajar con la configuración de base de datos de esta aplicación.
    bcrypt.init_app(app) # habilita el cifrado de contraseñas
    login_manager.init_app(app) # configura Flask-Login.
    migrate.init_app(app,db) # conecta Flask-Migrate con Flask y SQLAlchemy.
    
    csrf.init_app(app) # Activamos la proteccion CSRF
    
    
    # Flask-Login necesita saber cómo recuperar un usuario cuando existe una sesión autenticada.
    @login_manager.user_loader # Creamos función que busca en la base de datos al usuario que tiene una sesión iniciada para que Flask-Login pueda reconocerlo.
    def load_user(user_id):
        return Usuario.query.get(int(user_id)) # Buscamos al usuario en la tabla usuarios.
    
    # Importacion de Blueprints.
    from app.main import main_bp
    from app.auth import auth_bp
    from app.puestos import puestos_bp
    from app.empleados import empleados_bp
    from app.contratos import contratos_bp
    from app.vacaciones import vacaciones_bp
    from app.vacaciones_saldo import vacaciones_saldo_bp
    from app.horarios_trabajo import horarios_trabajo_bp
    from app.empleados_horarios import empleados_horarios_bp
    from app.tarjetas_control import tarjetas_control_bp
    from app.empleados_tarjetas import empleados_tarjetas_bp
    from app.permisos import permisos_bp
    from app.asistencias import asistencias_bp
    
    # Registro de Blueprint.
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(puestos_bp)
    app.register_blueprint(empleados_bp)
    app.register_blueprint(contratos_bp)
    app.register_blueprint(vacaciones_bp)
    app.register_blueprint(vacaciones_saldo_bp)
    app.register_blueprint(horarios_trabajo_bp)
    app.register_blueprint(empleados_horarios_bp)
    app.register_blueprint(tarjetas_control_bp)
    app.register_blueprint(empleados_tarjetas_bp)
    app.register_blueprint(permisos_bp)
    app.register_blueprint(asistencias_bp)
    
    
    # =========================================================
    # NUEVO: INICIALIZAR EL CONTROL DE INACTIVIDAD
    # =========================================================
    from app.core.session_manager import init_session_timeout # Importamos la funcion init_session_timeout que esta dentro de app/core/.
    init_session_timeout(app)
    # =========================================================
    
    
    
    # with app.app_context(): # Activar el contexto de la aplicación Flas, kpermite a Flask conocer cuál es la aplicación que se está ejecutando y acceder a sus configuraciones y extensiones.
    #     db.create_all()# Indicamos a sqlalchemy que cree las tablas correspondientes a los modelos registrados.
    
    return app
    