# Archivo principal para el funionamiento del sistema.

# Importamos el modulo de creacion de la aplicacion que esta en app/app.py.
from app.app import create_app

app = create_app()

# Inicializamos.
if __name__ == "__main__":
    app.run(debug=True)