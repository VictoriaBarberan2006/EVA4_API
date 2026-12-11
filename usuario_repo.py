import oracledb

from empleado_repo import obtener_empleado
from models.usuario import Usuario
from rol_repo import obtener_rol


def _cargar_roles(connection, id_usuario):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_ROL
            FROM USUARIO_ROLES
            WHERE ID_USUARIO = :id_usuario
            ORDER BY ID_ROL
            """,
            id_usuario=id_usuario,
        )
        ids_roles = [fila[0] for fila in cursor.fetchall()]
    finally:
        cursor.close()

    roles = []
    for id_rol in ids_roles:
        rol = obtener_rol(connection, id_rol)
        if rol is not None:
            roles.append(rol)
    return roles


def _convertir_usuario(connection, fila):
    (
        id_usuario,
        nombre_usuario,
        email_usuario,
        contrasena,
        id_empleado,
        activo,
    ) = fila
    empleado = (
        obtener_empleado(connection, id_empleado)
        if id_empleado is not None
        else None
    )
    usuario = Usuario(
        id_usuario,
        nombre_usuario,
        email_usuario,
        contrasena,
        empleado,
        bool(activo),
    )
    for rol in _cargar_roles(connection, id_usuario):
        usuario.agregar_rol(rol)
    return usuario


def insertar_usuario(connection, usuario):
    empleado = usuario.get_empleado()
    id_empleado = empleado.get_id_empleado() if empleado is not None else None
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO USUARIOS
                (ID_USUARIO, NOMBRE_USUARIO, EMAIL_USUARIO, CONTRASENA,
                 ID_EMPLEADO, ACTIVO)
            VALUES
                (:id_usuario, :nombre_usuario, :email_usuario, :contrasena,
                 :id_empleado, :activo)
            """,
            {
                "id_usuario": usuario.get_id_usuario(),
                "nombre_usuario": usuario.get_nombre_usuario(),
                "email_usuario": usuario.get_email_usuario(),
                "contrasena": usuario.get_contrasena(),
                "id_empleado": id_empleado,
                "activo": int(usuario.esta_activo()),
            },
        )
        for rol in usuario.listar_roles():
            cursor.execute(
                """
                INSERT INTO USUARIO_ROLES (ID_USUARIO, ID_ROL)
                VALUES (:id_usuario, :id_rol)
                """,
                id_usuario=usuario.get_id_usuario(),
                id_rol=rol.get_id_rol(),
            )
        connection.commit()
    except oracledb.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def listar_usuarios(connection):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_USUARIO, NOMBRE_USUARIO, EMAIL_USUARIO, CONTRASENA,
                   ID_EMPLEADO, ACTIVO
            FROM USUARIOS
            ORDER BY ID_USUARIO
            """
        )
        filas = cursor.fetchall()
    finally:
        cursor.close()
    return [_convertir_usuario(connection, fila) for fila in filas]


def obtener_usuario(connection, id_usuario):
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            SELECT ID_USUARIO, NOMBRE_USUARIO, EMAIL_USUARIO, CONTRASENA,
                   ID_EMPLEADO, ACTIVO
            FROM USUARIOS
            WHERE ID_USUARIO = :id_usuario
            """,
            id_usuario=id_usuario,
        )
        fila = cursor.fetchone()
    finally:
        cursor.close()
    return _convertir_usuario(connection, fila) if fila else None


def actualizar_usuario(connection, usuario):
    empleado = usuario.get_empleado()
    id_empleado = empleado.get_id_empleado() if empleado is not None else None
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE USUARIOS
            SET NOMBRE_USUARIO = :nombre_usuario,
                EMAIL_USUARIO = :email_usuario,
                CONTRASENA = :contrasena,
                ID_EMPLEADO = :id_empleado,
                ACTIVO = :activo
            WHERE ID_USUARIO = :id_usuario
            """,
            {
                "id_usuario": usuario.get_id_usuario(),
                "nombre_usuario": usuario.get_nombre_usuario(),
                "email_usuario": usuario.get_email_usuario(),
                "contrasena": usuario.get_contrasena(),
                "id_empleado": id_empleado,
                "activo": int(usuario.esta_activo()),
            },
        )
        if not cursor.rowcount:
            connection.rollback()
            return False
        cursor.execute(
            "DELETE FROM USUARIO_ROLES WHERE ID_USUARIO = :id_usuario",
            id_usuario=usuario.get_id_usuario(),
        )
        for rol in usuario.listar_roles():
            cursor.execute(
                """
                INSERT INTO USUARIO_ROLES (ID_USUARIO, ID_ROL)
                VALUES (:id_usuario, :id_rol)
                """,
                id_usuario=usuario.get_id_usuario(),
                id_rol=rol.get_id_rol(),
            )
        connection.commit()
        return True
    except oracledb.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def eliminar_usuario(connection, id_usuario):
    cursor = connection.cursor()
    try:
        cursor.execute(
            "DELETE FROM USUARIO_ROLES WHERE ID_USUARIO = :id_usuario",
            id_usuario=id_usuario,
        )
        cursor.execute(
            "DELETE FROM USUARIOS WHERE ID_USUARIO = :id_usuario",
            id_usuario=id_usuario,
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