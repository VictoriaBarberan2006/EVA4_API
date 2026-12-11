"""Conexión a Oracle Database para la gestión de empleados.

Los datos de conexión se leen desde .env (ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN).
También se aceptan los nombres usados en la versión anterior (user, password, local_dsn).
"""
import os
import sys

import oracledb
from dotenv import load_dotenv

load_dotenv()


def _leer(nombre, alternativo):
    return (os.getenv(nombre) or os.getenv(alternativo) or "").strip()


def conectar_oracle():
    dsn = _leer("ORACLE_DSN", "local_dsn")
    user = _leer("ORACLE_USER", "user")
    password = _leer("ORACLE_PASSWORD", "password")
    if not (dsn and user and password):
        raise ValueError("Falta configurar ORACLE_USER, ORACLE_PASSWORD y ORACLE_DSN en el archivo .env")

    return oracledb.connect(user=user, password=password, dsn=dsn)


ARCHIVO_ESQUEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sql", "esquema_oracle.sql")
TABLA_YA_EXISTE = 955  # ORA-00955: el nombre ya está siendo usado por otro objeto


def leer_sentencias(ruta=ARCHIVO_ESQUEMA):
    """Devuelve las sentencias del archivo SQL, sin comentarios '--' ni ';' final."""
    with open(ruta, encoding="utf-8") as archivo:
        lineas = [linea for linea in archivo if not linea.strip().startswith("--")]
    return [sentencia.strip() for sentencia in "".join(lineas).split(";") if sentencia.strip()]


def crear_tablas(connection):
    """Crea las tablas del esquema. Las que ya existen se omiten. Devuelve (creadas, omitidas)."""
    creadas, omitidas = [], []
    cursor = connection.cursor()
    try:
        for sentencia in leer_sentencias():
            tabla = sentencia.split()[2]  # CREATE TABLE <NOMBRE>
            try:
                cursor.execute(sentencia)
                creadas.append(tabla)
            except oracledb.DatabaseError as error:
                if error.args[0].code != TABLA_YA_EXISTE:
                    raise
                omitidas.append(tabla)
    finally:
        cursor.close()
    return creadas, omitidas


if __name__ == "__main__":
    conexion = conectar_oracle()
    if "--crear-tablas" in sys.argv:
        try:
            creadas, omitidas = crear_tablas(conexion)
            print("Tablas creadas:", ", ".join(creadas) or "ninguna")
            print("Ya existían:", ", ".join(omitidas) or "ninguna")
        finally:
            conexion.close()
        sys.exit()
    print("Conexión exitosa a Oracle Database")
    cursor = conexion.cursor()
    cursor.execute("SELECT * FROM dual")
    print(cursor.fetchone())
    cursor.close()
    conexion.close()
