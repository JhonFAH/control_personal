# Configuracion de la aplicacion flask

# Creamos una clase llamada config
class Config:
    # Clave secreta para proteger las sesiones de Flask
    SECRET_KEY = "mi-clave-super-secreta"

    # Ruta de conexión a la base de datos SQLite
    SQLALCHEMY_DATABASE_URI = "sqlite:///database.db"

    # Desactivamos el seguimiento adicional de modificaciones
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
     # Tiempo de inactividad permitido en minutos (30 por defecto)
    INACTIVE_SESSION_TIMEOUT = 3
    