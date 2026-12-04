"""Persistencia local en SQLite (usuarios e historial de consultas). Solo consultas parametrizadas."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import config


class UsuarioExistenteError(Exception):
    pass


class Repositorio:
    def __init__(self, ruta: Path | str | None = None):
        self._ruta = Path(ruta) if ruta else config.DB_PATH
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        with self._conectar() as con:
            con.execute(
                """CREATE TABLE IF NOT EXISTS usuarios (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       nombre TEXT NOT NULL UNIQUE,
                       password_hash TEXT NOT NULL,
                       creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"""
            )
            con.execute(
                """CREATE TABLE IF NOT EXISTS consultas (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       usuario TEXT NOT NULL,
                       tipo TEXT NOT NULL,
                       detalle TEXT NOT NULL,
                       creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"""
            )

    @contextmanager
    def _conectar(self):
        """Abre la conexión, confirma (commit) o revierte (rollback) y siempre la cierra."""
        con = sqlite3.connect(self._ruta)
        try:
            with con:
                yield con
        finally:
            con.close()

    def hay_usuarios(self) -> bool:
        with self._conectar() as con:
            return con.execute("SELECT 1 FROM usuarios LIMIT 1").fetchone() is not None

    def crear_usuario(self, nombre: str, password_hash: str) -> None:
        try:
            with self._conectar() as con:
                con.execute(
                    "INSERT INTO usuarios (nombre, password_hash) VALUES (?, ?)",
                    (nombre, password_hash),
                )
        except sqlite3.IntegrityError:
            raise UsuarioExistenteError("El usuario ya existe.") from None

    def obtener_hash(self, nombre: str) -> str | None:
        with self._conectar() as con:
            fila = con.execute(
                "SELECT password_hash FROM usuarios WHERE nombre = ?", (nombre,)
            ).fetchone()
        return fila[0] if fila else None

    def registrar_consulta(self, usuario: str, tipo: str, detalle: dict) -> None:
        with self._conectar() as con:
            con.execute(
                "INSERT INTO consultas (usuario, tipo, detalle) VALUES (?, ?, ?)",
                (usuario, tipo, json.dumps(detalle, ensure_ascii=False, default=str)),
            )

    def ultimas_consultas(self, usuario: str, limite: int = 10) -> list[dict]:
        with self._conectar() as con:
            filas = con.execute(
                "SELECT creado_en, tipo, detalle FROM consultas "
                "WHERE usuario = ? ORDER BY id DESC LIMIT ?",
                (usuario, limite),
            ).fetchall()
        return [{"fecha": f, "tipo": t, "detalle": json.loads(d)} for f, t, d in filas]
