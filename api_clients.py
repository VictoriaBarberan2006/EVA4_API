"""Clientes HTTP para WeatherAPI y FreeCurrencyAPI.

Todos los errores se traducen a ServicioExternoError con un mensaje seguro: nunca se
propaga el texto de la excepción original porque la URL (con la clave de WeatherAPI
en la query string) podría quedar expuesta.
"""
import logging
from decimal import Decimal

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

import config

log = logging.getLogger(__name__)


class ServicioExternoError(Exception):
    """Fallo al consumir un servicio externo. str(error) es apto para mostrar al usuario."""


MENSAJES_HTTP = {
    401: "El servicio rechazó la clave de acceso. Revise la configuración (.env).",
    403: "El acceso al servicio fue denegado (plan o cuota de la clave de API).",
    404: "El recurso solicitado no existe en el servicio.",
    422: "Los datos enviados no son válidos: la moneda no está soportada por el servicio "
         "(el plan gratuito de FreeCurrencyAPI no incluye, por ejemplo, CLP).",
    429: "Se superó el límite de consultas del servicio. Espere antes de reintentar.",
}


def _crear_sesion() -> requests.Session:
    """Sesión con reintentos acotados ante fallos transitorios (502/503/504, cortes de red)."""
    reintentos = Retry(
        total=2,
        backoff_factor=0.5,
        status_forcelist=(502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        raise_on_status=False,
    )
    sesion = requests.Session()
    sesion.mount("https://", HTTPAdapter(max_retries=reintentos))
    return sesion


class _ClienteBase:
    nombre = "servicio externo"

    def __init__(self, sesion: requests.Session | None = None, timeout: int | None = None):
        self._sesion = sesion or _crear_sesion()
        self._timeout = timeout or config.TIMEOUT

    def _mensaje_error(self, resp: requests.Response) -> str:
        if resp.status_code >= 500:
            return f"El servicio de {self.nombre} no está disponible por ahora. Intente más tarde."
        return MENSAJES_HTTP.get(
            resp.status_code, f"El servicio de {self.nombre} respondió con un error inesperado."
        )

    def _get_json(self, url: str, params: dict, headers: dict | None = None) -> dict:
        try:
            resp = self._sesion.get(url, params=params, headers=headers, timeout=self._timeout)
        except requests.exceptions.Timeout:
            log.warning("%s: tiempo de espera agotado", self.nombre)
            raise ServicioExternoError(
                f"El servicio de {self.nombre} no respondió a tiempo. Intente nuevamente."
            ) from None
        except requests.exceptions.ConnectionError:
            log.warning("%s: error de conexión", self.nombre)
            raise ServicioExternoError(
                f"No se pudo conectar con el servicio de {self.nombre}. Revise su conexión a Internet."
            ) from None
        except requests.exceptions.RequestException as exc:
            log.error("%s: error de solicitud (%s)", self.nombre, type(exc).__name__)
            raise ServicioExternoError(
                f"No se pudo completar la consulta al servicio de {self.nombre}."
            ) from None

        if resp.status_code != 200:
            log.warning("%s: HTTP %s", self.nombre, resp.status_code)
            raise ServicioExternoError(self._mensaje_error(resp))

        try:
            # parse_float=Decimal evita errores de redondeo binario en tipos de cambio.
            datos = resp.json(parse_float=Decimal)
        except ValueError:
            log.error("%s: respuesta no es JSON válido", self.nombre)
            raise ServicioExternoError(
                f"El servicio de {self.nombre} devolvió una respuesta ilegible."
            ) from None
        if not isinstance(datos, dict):
            raise ServicioExternoError(
                f"El servicio de {self.nombre} devolvió una respuesta inesperada."
            )
        return datos


class ClienteClima(_ClienteBase):
    nombre = "clima (WeatherAPI)"
    URL = "https://api.weatherapi.com/v1/current.json"

    def _mensaje_error(self, resp: requests.Response) -> str:
        if resp.status_code == 400:
            try:
                codigo = resp.json()["error"]["code"]
            except (ValueError, KeyError, TypeError):
                codigo = None
            if codigo == 1006:
                return "No se encontró la ciudad indicada. Verifique el nombre."
            return "La consulta de clima no es válida."
        return super()._mensaje_error(resp)

    def clima_actual(self, ciudad: str) -> dict:
        params = {"key": config.api_key_clima(), "q": ciudad, "lang": "es", "aqi": "no"}
        datos = self._get_json(self.URL, params)
        try:
            ubicacion, actual = datos["location"], datos["current"]
            return {
                "ciudad": str(ubicacion["name"]),
                "region": str(ubicacion.get("region", "")),
                "pais": str(ubicacion["country"]),
                "hora_local": str(ubicacion.get("localtime", "")),
                "estado": str(actual["condition"]["text"]),
                "temperatura_c": float(actual["temp_c"]),
                "sensacion_c": float(actual["feelslike_c"]),
                "humedad": float(actual["humidity"]),
                "viento_kph": float(actual["wind_kph"]),
                "precipitacion_mm": float(actual["precip_mm"]),
            }
        except (KeyError, TypeError, ValueError):
            log.error("%s: estructura de respuesta inesperada", self.nombre)
            raise ServicioExternoError(
                "La respuesta del servicio de clima no tiene el formato esperado."
            ) from None


class ClienteMoneda(_ClienteBase):
    nombre = "tipo de cambio (FreeCurrencyAPI)"
    URL = "https://api.freecurrencyapi.com/v1/latest"

    def tipos_de_cambio(self, base: str, destinos: list[str]) -> dict[str, Decimal]:
        """Retorna {moneda_destino: unidades de destino por 1 unidad de base}."""
        params = {"base_currency": base, "currencies": ",".join(destinos)}
        # La clave viaja en un header (no en la URL) para que no quede en logs ni errores.
        cabeceras = {"apikey": config.api_key_moneda()}
        datos = self._get_json(self.URL, params, cabeceras)
        tasas = datos.get("data")
        if not isinstance(tasas, dict):
            raise ServicioExternoError(
                "La respuesta del servicio de tipo de cambio no tiene el formato esperado."
            )
        resultado = {}
        for codigo in destinos:
            try:
                tasa = Decimal(str(tasas[codigo]))
            except (KeyError, ArithmeticError):
                tasa = None
            if tasa is None or not tasa.is_finite() or tasa <= 0:
                raise ServicioExternoError(f"El servicio no entregó un valor válido para {codigo}.")
            resultado[codigo] = tasa
        return resultado
