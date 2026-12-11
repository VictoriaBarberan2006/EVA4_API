from datetime import date, datetime

import oracledb

from models.registro_tiempo import RegistroTiempo


def _fecha_oracle(fecha):
    if isinstance(fecha, (date, datetime)):
        return fecha
    if "T" in fecha:
        return datetime.fromisoformat(fecha)
    return date.fromisoformat(fecha)


def _convertir_registro(fila):
    id_registro, id_empleado, fecha, horas, descripcion = fila
    return RegistroTiempo(fecha, horas, descripcion, id_registro, id_empleado)


def insertar_registro_tiempo(connection, registro, id_empleado):
    cursor = connection.cursor()
    try:
        fecha = _fecha_oracle(registro.get_fecha())
        id_registro = cursor.var(oracledb.NUMBER)
        cursor.execute(
            """
            INSERT INTO REGISTROS_TIEMPO
                (ID_EMPLEADO, FECHA, HORAS, DESCRIPCION)
            VALUES
                (:id_empleado, :fecha, :horas, :descripcion)
            RETURNING ID_REGISTRO INTO :id_registro
            """,
            {
                "id_empleado": id_empleado,
                "fecha": fecha,
                "horas": registro.get_horas(),
                "descripcion": registro.get_descripcion(),
                "id_registro": id_registro,
            },
        )
        id_generado = id_registro.getvalue()
        if isinstance(id_generado, (list, tuple)):
            id_generado = id_generado[0]
        registro.set_id_registro(int(id_generado))
        connection.commit()
    except (oracledb.Error, TypeError, ValueError):
        connection.rollback()
        raise
    finally:
        cursor.close()


def listar_registros_tiempo(connection, id_empleado=None):
    cursor = connection.cursor()
    try:
        if id_empleado is None:
            cursor.execute(
                """
                SELECT ID_REGISTRO, ID_EMPLEADO, FECHA, HORAS, DESCRIPCION
                FROM REGISTROS_TIEMPO
                ORDER BY ID_REGISTRO
                """
            )
        else:
            cursor.execute(
                """
                SELECT ID_REGISTRO, ID_EMPLEADO, FECHA, HORAS, DESCRIPCION
                FROM REGISTROS_TIEMPO
                WHERE ID_EMPLEADO = :id_empleado
                ORDER BY ID_REGISTRO
                """,
                id_empleado=id_empleado,
            )
        return [_convertir_registro(fila) for fila in cursor.fetchall()]
    finally:
        cursor.close()


def obtener_registro_tiempo(connection, id_registro):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_REGISTRO, ID_EMPLEADO, FECHA, HORAS, DESCRIPCION
            FROM REGISTROS_TIEMPO
            WHERE ID_REGISTRO = :id_registro
            """,
            id_registro=id_registro,
        )
        fila = cursor.fetchone()
        return _convertir_registro(fila) if fila else None
    finally:
        cursor.close()


def actualizar_registro_tiempo(connection, registro, id_empleado):
    cursor = connection.cursor()
    try:
        fecha = _fecha_oracle(registro.get_fecha())
        cursor.execute(
            """
            UPDATE REGISTROS_TIEMPO
            SET ID_EMPLEADO = :id_empleado,
                FECHA = :fecha,
                HORAS = :horas,
                DESCRIPCION = :descripcion
            WHERE ID_REGISTRO = :id_registro
            """,
            {
                "id_registro": registro.get_id_registro(),
                "id_empleado": id_empleado,
                "fecha": fecha,
                "horas": registro.get_horas(),
                "descripcion": registro.get_descripcion(),
            },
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


def eliminar_registro_tiempo(connection, id_registro):
    cursor = connection.cursor()
    try:
        cursor.execute(
            "DELETE FROM REGISTROS_TIEMPO WHERE ID_REGISTRO = :id_registro",
            id_registro=id_registro,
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