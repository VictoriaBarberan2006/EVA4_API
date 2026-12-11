from datetime import date, datetime

import oracledb

from models.empleado import Empleado

def _convertir_empleado(fila, clase=Empleado):
    id_empleado, nombre, direccion, telefono, email, fecha_ingreso, salario = fila
    if isinstance(fecha_ingreso, (date, datetime)):
        fecha_ingreso = fecha_ingreso.strftime("%Y-%m-%d")
    return clase(
        nombre,
        direccion,
        telefono,
        email,
        id_empleado,
        fecha_ingreso,
        salario,
    )


def insertar_empleado(connection, empleado):
    datos = empleado.mostrar_datos()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO EMPLEADOS
                (ID_EMPLEADO, NOMBRE, DIRECCION, TELEFONO, EMAIL, FECHA_INGRESO, SALARIO)
            VALUES
                (:id_empleado, :nombre, :direccion, :telefono, :email,
                 TO_DATE(:fecha_ingreso, 'YYYY-MM-DD'), :salario)
            """,
            datos,
        )
        connection.commit()
    except oracledb.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def listar_empleados(connection, clase=Empleado):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_EMPLEADO, NOMBRE, DIRECCION, TELEFONO, EMAIL, FECHA_INGRESO, SALARIO
            FROM EMPLEADOS
            ORDER BY ID_EMPLEADO
            """
        )
        return [_convertir_empleado(fila, clase) for fila in cursor.fetchall()]
    finally:
        cursor.close()


def obtener_empleado(connection, id_empleado, clase=Empleado):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_EMPLEADO, NOMBRE, DIRECCION, TELEFONO, EMAIL, FECHA_INGRESO, SALARIO
            FROM EMPLEADOS
            WHERE ID_EMPLEADO = :id_empleado
            """,
            id_empleado=id_empleado,
        )
        fila = cursor.fetchone()
        return _convertir_empleado(fila, clase) if fila else None
    finally:
        cursor.close()


def actualizar_empleado(connection, empleado):
    datos = empleado.mostrar_datos()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE EMPLEADOS
            SET NOMBRE = :nombre,
                DIRECCION = :direccion,
                TELEFONO = :telefono,
                EMAIL = :email,
                FECHA_INGRESO = TO_DATE(:fecha_ingreso, 'YYYY-MM-DD'),
                SALARIO = :salario
            WHERE ID_EMPLEADO = :id_empleado
            """,
            datos,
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


def eliminar_empleado(connection, id_empleado):
    cursor = connection.cursor()
    try:
        cursor.execute(
            "DELETE FROM EMPLEADOS WHERE ID_EMPLEADO = :id_empleado",
            id_empleado=id_empleado,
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
