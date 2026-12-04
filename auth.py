"""Autenticación: registro e inicio de sesión contra la base local."""
import seguridad
from db import Repositorio


def registrar_usuario(repo: Repositorio, usuario: str, password: str) -> str:
    """Valida y guarda un usuario con su contraseña hasheada. Retorna el nombre normalizado."""
    nombre = seguridad.validar_usuario(usuario)
    seguridad.validar_password_nueva(password)
    repo.crear_usuario(nombre, seguridad.hash_password(password))
    return nombre


def verificar_credenciales(repo: Repositorio, usuario: str, password: str) -> bool:
    """True solo si usuario y contraseña son correctos; nunca indica cuál de los dos falló."""
    usuario = (usuario or "").strip()
    if not usuario or not password:
        return False
    almacenado = repo.obtener_hash(usuario)
    valido = seguridad.verificar_password(password, almacenado or seguridad.HASH_RELLENO)
    return valido and almacenado is not None
