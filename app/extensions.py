
# centralizamos las herramientas que utilizaremos en diferentes módulos del proyecto

# Importacion de las librerias
from flask_sqlalchemy import SQLAlchemy # Libreria que nos Permite trabajar con la base de datos mediante modelos y consultas ORM.
from flask_login import LoginManager # Libreria que nos permite Administra el inicio y cierre de sesión de los usuarios.    
from flask_bcrypt import Bcrypt # Libreria que nos 	Permite generar y verificar hashes seguros de contraseñas.
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy() # Creamos una instancia llamada "db" de sqlalchemy.

bcrypt = Bcrypt() # Creamos una instancia llamada "bcrypt" de Flask-Bcrypt.

login_manager = LoginManager() # Creamos una instancia de Flask-Login.
login_manager.login_view = "auth.login" # Ruta de la plantilla login, Esta configuración indica a Flask-Login a qué ruta debe enviar al usuario cuando intenta ingresar a una página protegida sin haber iniciado sesión.

csrf = CSRFProtect() # Proteccion contra ataques CSRF. 
