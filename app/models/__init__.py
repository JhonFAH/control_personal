# Centralizamos, Importamos todos los modelos.

from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.usuario_rol import UsuarioRol

from app.models.empleado import Empleado

from app.models.empleado_tarjeta import EmpleadoTarjeta
from app.models.tarjeta_control import TarjetaControl
from app.models.asistencia import Asistencia

from app.models.empleado_horario import EmpleadoHorario
from app.models.horario_trabajo import HorarioTrabajo
from app.models.horario_detalle import HorarioDetalle

from app.models.puesto import Puesto
from app.models.contrato import Contrato
from app.models.historico_sueldo import HistoricoSueldo

from app.models.vacacion import Vacacion
from app.models.vacacion_saldo import VacacionSaldo

from app.models.permiso import Permiso