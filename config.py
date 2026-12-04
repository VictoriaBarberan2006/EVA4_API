"""Configuración central. Las variables sensibles se leen desde .env (nunca desde el código)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
load_dotenv(BASE_DIR / ".env")


class ConfigError(Exception):
    """Falta una variable de entorno obligatoria (el mensaje no incluye valores)."""


def _entero(nombre: str, defecto: int, minimo: int, maximo: int) -> int:
    try:
        valor = int(os.getenv(nombre, defecto))
    except (TypeError, ValueError):
        return defecto
    return valor if minimo <= valor <= maximo else defecto


def _requerida(nombre: str) -> str:
    valor = os.getenv(nombre, "").strip()
    # "tu_..." es el texto de relleno de .env.example: se trata como no configurada.
    if not valor or valor.startswith("tu_"):
        raise ConfigError(f"Falta configurar {nombre} en el archivo .env")
    return valor


def api_key_clima() -> str:
    return _requerida("WEATHER_API_KEY")


def api_key_moneda() -> str:
    return _requerida("CURRENCY_API_KEY")


TIMEOUT = _entero("REQUEST_TIMEOUT", 10, 1, 60)
MAX_INTENTOS_LOGIN = _entero("MAX_LOGIN_ATTEMPTS", 3, 1, 10)
DB_PATH = DATA_DIR / "ecotech.db"
LOG_PATH = DATA_DIR / "app.log"
