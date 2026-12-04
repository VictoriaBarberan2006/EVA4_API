"""Consulta de las APIs externas: WeatherAPI (clima) y FreeCurrencyAPI (tipo de cambio)."""
import os

import requests
from dotenv import load_dotenv

load_dotenv()  # lee el archivo .env y deja las claves disponibles en os.getenv

URL_CLIMA = "https://api.weatherapi.com/v1/current.json"
URL_CAMBIO = "https://api.freecurrencyapi.com/v1/latest"
TIMEOUT = 10  # segundos máximos de espera; sin esto el programa podría quedar colgado


class ErrorServicio(Exception):
    """Error con un mensaje seguro (sin claves ni datos internos) para mostrar al usuario."""


def leer_clave(nombre):
    """Lee una clave desde .env. Nunca se escribe una clave directamente en el código."""
    clave = os.getenv(nombre, "").strip()
    if clave == "" or clave.startswith("tu_"):
        raise ErrorServicio(f"Falta configurar {nombre} en el archivo .env")
    return clave


def hacer_consulta(url, parametros, cabeceras=None):
    """Hace la petición HTTP, revisa el resultado y devuelve el JSON como diccionario.

    Si algo falla se lanza ErrorServicio con un mensaje genérico. Nunca se muestra el
    texto original del error de 'requests' porque incluye la URL, y la URL de WeatherAPI
    contiene la clave. 'from None' oculta también el error original.
    """
    try:
        respuesta = requests.get(url, params=parametros, headers=cabeceras, timeout=TIMEOUT)
    except requests.exceptions.Timeout:
        raise ErrorServicio("El servicio tardó demasiado en responder. Intente de nuevo.") from None
    except requests.exceptions.ConnectionError:
        raise ErrorServicio("No hay conexión con el servicio. Revise su Internet.") from None
    except requests.exceptions.RequestException:
        raise ErrorServicio("No se pudo completar la consulta.") from None

    # Se revisa el código de estado HTTP
    codigo = respuesta.status_code
    if codigo == 400:
        raise ErrorServicio("La consulta no es válida. Revise la ciudad escrita.")
    if codigo in (401, 403):
        raise ErrorServicio("El servicio rechazó la clave de acceso. Revise el archivo .env.")
    if codigo == 404:
        raise ErrorServicio("El servicio no encontró lo solicitado.")
    if codigo == 422:
        raise ErrorServicio(
            "Datos no válidos: la moneda no está soportada "
            "(el plan gratuito de FreeCurrencyAPI no incluye, por ejemplo, CLP)."
        )
    if codigo == 429:
        raise ErrorServicio("Se superó el límite de consultas. Espere antes de reintentar.")
    if codigo >= 500:
        raise ErrorServicio("El servicio no está disponible por ahora. Intente más tarde.")
    if codigo != 200:
        raise ErrorServicio("El servicio respondió con un error inesperado.")

    try:
        return respuesta.json()
    except ValueError:
        raise ErrorServicio("El servicio devolvió una respuesta ilegible.") from None


def obtener_clima(ciudad):
    """Devuelve un diccionario con el clima actual de la ciudad."""
    parametros = {"key": leer_clave("WEATHER_API_KEY"), "q": ciudad, "lang": "es"}
    datos = hacer_consulta(URL_CLIMA, parametros)
    try:
        return {
            "ciudad": datos["location"]["name"],
            "pais": datos["location"]["country"],
            "hora_local": datos["location"]["localtime"],
            "estado": datos["current"]["condition"]["text"],
            "temperatura": datos["current"]["temp_c"],
            "humedad": datos["current"]["humidity"],
            "viento": datos["current"]["wind_kph"],
            "lluvia": datos["current"]["precip_mm"],
        }
    except (KeyError, TypeError):
        raise ErrorServicio("La respuesta del servicio de clima no tiene el formato esperado.") from None


def obtener_tipo_cambio(moneda_base, moneda_destino):
    """Devuelve cuántas unidades de moneda_destino equivalen a 1 unidad de moneda_base."""
    parametros = {"base_currency": moneda_base, "currencies": moneda_destino}
    # La clave va en un header y no en la URL, así no queda visible en ningún mensaje
    cabeceras = {"apikey": leer_clave("CURRENCY_API_KEY")}
    datos = hacer_consulta(URL_CAMBIO, parametros, cabeceras)
    try:
        tasa = datos["data"][moneda_destino]
    except (KeyError, TypeError):
        raise ErrorServicio("La respuesta del servicio de cambio no tiene el formato esperado.") from None
    if not isinstance(tasa, (int, float)) or tasa <= 0:
        raise ErrorServicio("El servicio entregó un tipo de cambio no válido.")
    return tasa
