import oracledb

from empleado_repo import obtener_empleado
from models.proyecto import Proyecto


def _convertir_proyecto(fila):
    return Proyecto(*fila)


def _cargar_empleados(connection, proyecto):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_EMPLEADO
            FROM PROYECTO_EMPLEADOS
            WHERE ID_PROYECTO = :id_proyecto
            ORDER BY ID_EMPLEADO
            """,
            id_proyecto=proyecto.get_id_proyecto(),
        )
        ids_empleados = [fila[0] for fila in cursor.fetchall()]
    finally:
        cursor.close()

    for id_empleado in ids_empleados:
        empleado = obtener_empleado(connection, id_empleado)
        if empleado is not None:
            proyecto.asignar_empleado(empleado)


def _guardar_empleados(cursor, proyecto):
    for empleado in proyecto.listar_empleados():
        cursor.execute(
            """
            INSERT INTO PROYECTO_EMPLEADOS (ID_PROYECTO, ID_EMPLEADO)
            VALUES (:id_proyecto, :id_empleado)
            """,
            id_proyecto=proyecto.get_id_proyecto(),
            id_empleado=empleado.get_id_empleado(),
        )


def insertar_proyecto(connection, proyecto):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO PROYECTOS (ID_PROYECTO, NOMBRE, DESCRIPCION)
            VALUES (:id_proyecto, :nombre, :descripcion)
            """,
            proyecto.mostrar_datos(),
        )
        _guardar_empleados(cursor, proyecto)
        connection.commit()
    except oracledb.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def listar_proyectos(connection):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_PROYECTO, NOMBRE, DESCRIPCION
            FROM PROYECTOS
            ORDER BY ID_PROYECTO
            """
        )
        filas = cursor.fetchall()
    finally:
        cursor.close()
    proyectos = [_convertir_proyecto(fila) for fila in filas]
    for proyecto in proyectos:
        _cargar_empleados(connection, proyecto)
    return proyectos


def obtener_proyecto(connection, id_proyecto):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_PROYECTO, NOMBRE, DESCRIPCION
            FROM PROYECTOS
            WHERE ID_PROYECTO = :id_proyecto
            """,
            id_proyecto=id_proyecto,
        )
        fila = cursor.fetchone()
    finally:
        cursor.close()
    if fila is None:
        return None
    proyecto = _convertir_proyecto(fila)
    _cargar_empleados(connection, proyecto)
    return proyecto


def actualizar_proyecto(connection, proyecto):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE PROYECTOS
            SET NOMBRE = :nombre,
                DESCRIPCION = :descripcion
            WHERE ID_PROYECTO = :id_proyecto
            """,
            proyecto.mostrar_datos(),
        )
        if cursor.rowcount:
            cursor.execute(
                "DELETE FROM PROYECTO_EMPLEADOS WHERE ID_PROYECTO = :id_proyecto",
                id_proyecto=proyecto.get_id_proyecto(),
            )
            _guardar_empleados(cursor, proyecto)
            connection.commit()
            return True
        connection.rollback()
        return False
    except oracledb.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def eliminar_proyecto(connection, id_proyecto):
    cursor = connection.cursor()
    try:
        cursor.execute(
            "DELETE FROM PROYECTO_EMPLEADOS WHERE ID_PROYECTO = :id_proyecto",
            id_proyecto=id_proyecto,
        )
        cursor.execute(
            "DELETE FROM PROYECTOS WHERE ID_PROYECTO = :id_proyecto",
            id_proyecto=id_proyecto,
        )
        if cursor.rowcount:
            connection.commit()
            return True
        connection.rollback()
        return False
    except oracledb.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()