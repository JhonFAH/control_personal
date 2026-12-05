# Centralizamos, Importamos todos los modelos.

from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.usuario_rol import UsuarioRol
from app.models.empleado import Empleado

from app.models.empleado_tarjeta import EmpleadoTarjeta
from app.models.tarjeta_control import TarjetaControl
from app.models.asistencia import Asistencia