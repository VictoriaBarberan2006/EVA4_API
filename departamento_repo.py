import oracledb

from empleado_repo import obtener_empleado
from models.departamento import Departamento


def _convertir_departamento(fila):
    return Departamento(*fila)


def _cargar_empleados(connection, departamento):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_EMPLEADO
            FROM DEPARTAMENTO_EMPLEADOS
            WHERE ID_DEPARTAMENTO = :id_departamento
            ORDER BY ID_EMPLEADO
            """,
            id_departamento=departamento.get_id_departamento(),
        )
        ids_empleados = [fila[0] for fila in cursor.fetchall()]
    finally:
        cursor.close()

    for id_empleado in ids_empleados:
        empleado = obtener_empleado(connection, id_empleado)
        if empleado is not None:
            departamento.asignar_empleado(empleado)


def _guardar_empleados(cursor, departamento):
    for empleado in departamento.listar_empleados():
        cursor.execute(
            """
            INSERT INTO DEPARTAMENTO_EMPLEADOS (ID_DEPARTAMENTO, ID_EMPLEADO)
            VALUES (:id_departamento, :id_empleado)
            """,
            id_departamento=departamento.get_id_departamento(),
            id_empleado=empleado.get_id_empleado(),
        )


def insertar_departamento(connection, departamento):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO DEPARTAMENTOS (ID_DEPARTAMENTO, NOMBRE)
            VALUES
                (:id_departamento, :nombre)
            """,
            departamento.mostrar_datos(),
        )
        _guardar_empleados(cursor, departamento)
        connection.commit()
    except oracledb.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def listar_departamentos(connection):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_DEPARTAMENTO, NOMBRE
            FROM DEPARTAMENTOS
            ORDER BY ID_DEPARTAMENTO
            """
        )
        filas = cursor.fetchall()
    finally:
        cursor.close()
    departamentos = [_convertir_departamento(fila) for fila in filas]
    for departamento in departamentos:
        _cargar_empleados(connection, departamento)
    return departamentos


def obtener_departamento(connection, id_departamento):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_DEPARTAMENTO, NOMBRE
            FROM DEPARTAMENTOS
            WHERE ID_DEPARTAMENTO = :id_departamento
            """,
            id_departamento=id_departamento,
        )
        fila = cursor.fetchone()
    finally:
        cursor.close()
    if fila is None:
        return None
    departamento = _convertir_departamento(fila)
    _cargar_empleados(connection, departamento)
    return departamento


def actualizar_departamento(connection, departamento):
    datos = departamento.mostrar_datos()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE DEPARTAMENTOS
            SET NOMBRE = :nombre
            WHERE ID_DEPARTAMENTO = :id_departamento
            """,
            datos,
        )
        if cursor.rowcount:
            cursor.execute(
                "DELETE FROM DEPARTAMENTO_EMPLEADOS WHERE ID_DEPARTAMENTO = :id_departamento",
                id_departamento=departamento.get_id_departamento(),
            )
            _guardar_empleados(cursor, departamento)
            connection.commit()
            return True
        connection.rollback()
        return False
    except oracledb.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def eliminar_departamento(connection, id_departamento):
    cursor = connection.cursor()
    try:
        cursor.execute(
            "DELETE FROM DEPARTAMENTO_EMPLEADOS WHERE ID_DEPARTAMENTO = :id_departamento",
            id_departamento=id_departamento,
        )
        cursor.execute(
            "DELETE FROM DEPARTAMENTOS WHERE ID_DEPARTAMENTO = :id_departamento",
            id_departamento=id_departamento,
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
