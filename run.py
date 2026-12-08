# Archivo principal para el funionamiento del sistema.

# Importamos el modulo de creacion de la aplicacion que esta en app/app.py.
from app.app import create_app

app = create_app()

# Inicializamos.
if __name__ == "__main__":
    # app.run(debug=True)
    
    # host="0.0.0.0" configuramos para que la aplicacion sea accesible desde cualquier ip, y no solo desde localhost o 127.0.0.1.
    app.run(host="0.0.0.0", port=5000, debug=True)