"""Almacenamiento local con SQLite: usuarios e historial de consultas.

Los valores se pasan siempre con '?' (consultas parametrizadas) y nunca pegados al texto
SQL; así se evita la inyección SQL.
"""
import json
import os
import sqlite3

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
ARCHIVO = os.path.join(CARPETA, "ecotech.db")


def conectar():
    os.makedirs(CARPETA, exist_ok=True)
    return sqlite3.connect(ARCHIVO)


def crear_tablas():
    con = conectar()
    con.execute(
        "CREATE TABLE IF NOT EXISTS usuarios ("
        "nombre TEXT PRIMARY KEY, password_hash TEXT NOT NULL)"
    )
    con.execute(
        "CREATE TABLE IF NOT EXISTS consultas ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT NOT NULL, tipo TEXT NOT NULL, "
        "detalle TEXT NOT NULL, fecha TEXT DEFAULT CURRENT_TIMESTAMP)"
    )
    con.commit()
    con.close()


def hay_usuarios():
    con = conectar()
    fila = con.execute("SELECT 1 FROM usuarios LIMIT 1").fetchone()
    con.close()
    return fila is not None


def guardar_usuario(nombre, password_hash):
    con = conectar()
    con.execute("INSERT INTO usuarios (nombre, password_hash) VALUES (?, ?)", (nombre, password_hash))
    con.commit()
    con.close()


def obtener_hash(nombre):
    """Devuelve el hash guardado del usuario, o None si no existe."""
    con = conectar()
    fila = con.execute("SELECT password_hash FROM usuarios WHERE nombre = ?", (nombre,)).fetchone()
    con.close()
    return fila[0] if fila else None


def guardar_consulta(usuario, tipo, detalle):
    """Guarda una consulta; 'detalle' es un diccionario que se almacena como texto JSON."""
    con = conectar()
    con.execute(
        "INSERT INTO consultas (usuario, tipo, detalle) VALUES (?, ?, ?)",
        (usuario, tipo, json.dumps(detalle, ensure_ascii=False)),
    )
    con.commit()
    con.close()


def ultimas_consultas(usuario, cantidad=10):
    """Devuelve una lista de tuplas (fecha, tipo, detalle) de las últimas consultas."""
    con = conectar()
    filas = con.execute(
        "SELECT fecha, tipo, detalle FROM consultas WHERE usuario = ? ORDER BY id DESC LIMIT ?",
        (usuario, cantidad),
    ).fetchall()
    con.close()
    return filas
