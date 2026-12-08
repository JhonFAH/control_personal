# Creacion de guardia que controla el tiempo de INACTIVIDAD DE SESSION.

from flask import session, redirect, url_for, flash, request
from flask_login import current_user, logout_user
from datetime import datetime, timezone, timedelta 

def init_session_timeout(app):
    """Configura el cierre automático de sesión por inactividad."""
    
    @app.before_request
    def check_inactive_session():
        # 1. Ignorar la ruta de la API del ESP32
        if request.endpoint == 'asistencias.api_marcar_asistencia':
            return

        # 2. Si el usuario no está logueado, no hay nada que revisar
        if not current_user.is_authenticated:
            return

        ahora = datetime.now(timezone.utc)
        ultima_actividad_str = session.get('ultima_actividad')
        
        if ultima_actividad_str:
            ultima_actividad = datetime.fromisoformat(ultima_actividad_str)
            
            # Leemos el tiempo límite desde la configuración de la app
            tiempo_limite = timedelta(minutes=app.config['INACTIVE_SESSION_TIMEOUT'])
            
            # Si pasó más tiempo del permitido, cerramos la sesión
            if (ahora - ultima_actividad) > tiempo_limite:
                logout_user()
                session.clear()
                flash("Tu sesión ha expirado por inactividad. Por favor, ingresa de nuevo.", "warning")
                return redirect(url_for('auth.login'))
                
        # Actualizamos la marca de tiempo con cada clic que haga el usuario
        session['ultima_actividad'] = ahora.isoformat()