"""Hash de contraseñas y validación de entradas del usuario."""
import hashlib
import hmac
import os
import re
import unicodedata
from decimal import Decimal, InvalidOperation

ALGORITMO = "pbkdf2_sha256"
ITERACIONES = 600_000

RE_USUARIO = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
RE_MONEDA = re.compile(r"^[A-Z]{3}$")
# Letras Unicode separadas por un espacio, guion, apóstrofe o punto (sin dígitos ni símbolos).
RE_CIUDAD = re.compile(r"^[^\W\d_]+(?:[ '.\-]{1,2}[^\W\d_]+)*$")

MONTO_MAXIMO = Decimal("1000000000000")


class ValidacionError(ValueError):
    """Entrada de usuario inválida; el mensaje es seguro de mostrar."""


# --- Contraseñas -----------------------------------------------------------

def hash_password(password: str) -> str:
    """PBKDF2-HMAC-SHA256 con sal aleatoria. Formato: algoritmo$iteraciones$sal$hash."""
    sal = os.urandom(16)
    derivado = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), sal, ITERACIONES)
    return f"{ALGORITMO}${ITERACIONES}${sal.hex()}${derivado.hex()}"


def verificar_password(password: str, almacenado: str) -> bool:
    try:
        algoritmo, iteraciones, sal_hex, hash_hex = almacenado.split("$")
        if algoritmo != ALGORITMO:
            return False
        derivado = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(sal_hex), int(iteraciones)
        )
        return hmac.compare_digest(derivado, bytes.fromhex(hash_hex))
    except (ValueError, AttributeError):
        return False


# Hash de relleno: se verifica cuando el usuario no existe para que el tiempo de
# respuesta no revele qué usuarios están registrados.
HASH_RELLENO = hash_password("relleno-no-valido")


# --- Validación de entradas ------------------------------------------------

def validar_usuario(texto: str) -> str:
    usuario = (texto or "").strip()
    if not RE_USUARIO.fullmatch(usuario):
        raise ValidacionError(
            "El usuario debe tener 3 a 30 caracteres: letras, números, '.', '_' o '-'."
        )
    return usuario


def validar_password_nueva(password: str) -> str:
    if not password or not (8 <= len(password) <= 128):
        raise ValidacionError("La contraseña debe tener entre 8 y 128 caracteres.")
    if not (any(c.isalpha() for c in password) and any(c.isdigit() for c in password)):
        raise ValidacionError("La contraseña debe incluir al menos una letra y un número.")
    return password


def validar_ciudad(texto: str) -> str:
    ciudad = unicodedata.normalize("NFC", " ".join((texto or "").split()))
    if not (2 <= len(ciudad) <= 60) or not RE_CIUDAD.fullmatch(ciudad):
        raise ValidacionError(
            "Ciudad inválida: use solo letras (2 a 60 caracteres), sin números ni símbolos."
        )
    return ciudad


def validar_moneda(texto: str) -> str:
    codigo = (texto or "").strip().upper()
    if not RE_MONEDA.fullmatch(codigo):
        raise ValidacionError("Código de moneda inválido: use 3 letras (ej.: USD, CLP, EUR).")
    return codigo


def validar_monto(texto: str) -> Decimal:
    limpio = (texto or "").strip().replace(" ", "")
    if "," in limpio and "." not in limpio:
        limpio = limpio.replace(",", ".")
    try:
        monto = Decimal(limpio)
    except InvalidOperation:
        raise ValidacionError("Monto inválido: ingrese un número (ej.: 1500000 o 2500.50).") from None
    if not monto.is_finite() or monto <= 0 or monto > MONTO_MAXIMO:
        raise ValidacionError("El monto debe ser un número positivo y razonable.")
    return monto
