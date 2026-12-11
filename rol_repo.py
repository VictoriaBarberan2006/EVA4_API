import oracledb

from models.rol import Rol


def _convertir_rol(fila, permisos=()):
    id_rol, nombre = fila
    rol = Rol(id_rol, nombre)
    for permiso in permisos:
        rol.conceder_permiso(permiso)
    return rol


def _guardar_permisos(cursor, id_rol, permisos):
    for permiso in permisos:
        cursor.execute(
            """
            INSERT INTO ROL_PERMISOS (ID_ROL, PERMISO)
            VALUES (:id_rol, :permiso)
            """,
            id_rol=id_rol,
            permiso=permiso,
        )


def insertar_rol(connection, rol):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO ROLES (ID_ROL, NOMBRE)
            VALUES (:id_rol, :nombre)
            """,
            rol.mostrar_datos(),
        )
        _guardar_permisos(cursor, rol.get_id_rol(), rol.listar_permisos())
        connection.commit()
    except oracledb.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def listar_roles(connection):
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT ID_ROL, NOMBRE FROM ROLES ORDER BY ID_ROL")
        filas = cursor.fetchall()
        roles = []
        for fila in filas:
            id_rol = fila[0]
            cursor.execute(
                """
                SELECT PERMISO
                FROM ROL_PERMISOS
                WHERE ID_ROL = :id_rol
                ORDER BY PERMISO
                """,
                id_rol=id_rol,
            )
            permisos = [permiso[0] for permiso in cursor.fetchall()]
            roles.append(_convertir_rol(fila, permisos))
        return roles
    finally:
        cursor.close()


def obtener_rol(connection, id_rol):
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT ID_ROL, NOMBRE FROM ROLES WHERE ID_ROL = :id_rol",
            id_rol=id_rol,
        )
        fila = cursor.fetchone()
        if fila is None:
            return None
        cursor.execute(
            """
            SELECT PERMISO
            FROM ROL_PERMISOS
            WHERE ID_ROL = :id_rol
            ORDER BY PERMISO
            """,
            id_rol=id_rol,
        )
        permisos = [permiso[0] for permiso in cursor.fetchall()]
        return _convertir_rol(fila, permisos)
    finally:
        cursor.close()


def actualizar_rol(connection, rol):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE ROLES
            SET NOMBRE = :nombre
            WHERE ID_ROL = :id_rol
            """,
            rol.mostrar_datos(),
        )
        if not cursor.rowcount:
            connection.rollback()
            return False
        cursor.execute(
            "DELETE FROM ROL_PERMISOS WHERE ID_ROL = :id_rol",
            id_rol=rol.get_id_rol(),
        )
        _guardar_permisos(cursor, rol.get_id_rol(), rol.listar_permisos())
        connection.commit()
        return True
    except oracledb.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def eliminar_rol(connection, id_rol):
    cursor = connection.cursor()
    try:
        cursor.execute(
            "DELETE FROM ROL_PERMISOS WHERE ID_ROL = :id_rol",
            id_rol=id_rol,
        )
        cursor.execute("DELETE FROM ROLES WHERE ID_ROL = :id_rol", id_rol=id_rol)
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