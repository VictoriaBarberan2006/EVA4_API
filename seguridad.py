"""Seguridad: contraseñas con hash y validación de lo que escribe el usuario.

Las funciones validar_* devuelven el dato limpio, o lanzan ValueError con un mensaje
que se puede mostrar al usuario.
"""
import hashlib
import hmac
import math
import os

ITERACIONES = 600_000  # más vueltas = más lento para un atacante que pruebe contraseñas


# ---------- Contraseñas ----------

def crear_hash(password):
    """Convierte la contraseña en un texto irreversible: 'sal$hash'.

    La sal es un valor aleatorio distinto para cada usuario; así, dos usuarios con la
    misma contraseña tienen hashes diferentes.
    """
    sal = os.urandom(16)
    hash_bytes = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), sal, ITERACIONES)
    return sal.hex() + "$" + hash_bytes.hex()


def verificar_password(password, guardado):
    """Devuelve True si la contraseña coincide con el hash guardado."""
    try:
        sal_hex, hash_hex = guardado.split("$")
        sal = bytes.fromhex(sal_hex)
        hash_bytes = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), sal, ITERACIONES)
        # compare_digest compara en tiempo constante (evita ataques por tiempo de respuesta)
        return hmac.compare_digest(hash_bytes.hex(), hash_hex)
    except ValueError:
        return False  # el hash guardado está dañado


# ---------- Validación de entradas ----------

def validar_usuario(texto):
    usuario = texto.strip()
    # Se aceptan letras, números y los símbolos . _ -
    sin_simbolos = usuario.replace(".", "").replace("_", "").replace("-", "")
    if not (3 <= len(usuario) <= 30) or not sin_simbolos.isalnum() or not sin_simbolos.isascii():
        raise ValueError("Usuario inválido: 3 a 30 caracteres (letras, números, '.', '_' o '-').")
    return usuario


def validar_password(password):
    if not (8 <= len(password) <= 128):
        raise ValueError("La contraseña debe tener entre 8 y 128 caracteres.")
    tiene_letra = any(c.isalpha() for c in password)
    tiene_numero = any(c.isdigit() for c in password)
    if not (tiene_letra and tiene_numero):
        raise ValueError("La contraseña debe incluir al menos una letra y un número.")
    return password


def validar_ciudad(texto):
    ciudad = " ".join(texto.split())  # quita espacios repetidos
    solo_letras = ciudad.replace(" ", "").replace("-", "").replace("'", "").replace(".", "")
    if not (2 <= len(ciudad) <= 60) or not solo_letras.isalpha():
        raise ValueError("Ciudad inválida: use solo letras (2 a 60 caracteres).")
    return ciudad


def validar_moneda(texto):
    codigo = texto.strip().upper()
    if len(codigo) != 3 or not codigo.isalpha() or not codigo.isascii():
        raise ValueError("Moneda inválida: use un código de 3 letras (ej.: USD, EUR).")
    return codigo


def validar_monto(texto):
    try:
        monto = float(texto.strip().replace(",", "."))  # acepta 2500,50 y 2500.50
    except ValueError:
        raise ValueError("Monto inválido: ingrese un número (ej.: 1500 o 2500.50).") from None
    if not math.isfinite(monto) or monto <= 0 or monto > 1_000_000_000_000:
        raise ValueError("El monto debe ser un número positivo y razonable.")
    return monto
