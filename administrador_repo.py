from empleado_repo import (
    actualizar_empleado,
    eliminar_empleado,
    insertar_empleado,
    listar_empleados,
    obtener_empleado,
)
from models.administrador import Administrador


def insertar_administrador(connection, administrador):
    insertar_empleado(connection, administrador)


def listar_administradores(connection):
    return listar_empleados(connection, Administrador)


def obtener_administrador(connection, id_empleado):
    return obtener_empleado(connection, id_empleado, Administrador)


def actualizar_administrador(connection, administrador):
    return actualizar_empleado(connection, administrador)


def eliminar_administrador(connection, id_empleado):
    return eliminar_empleado(connection, id_empleado)