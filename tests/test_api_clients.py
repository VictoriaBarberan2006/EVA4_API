import json
import unittest
from decimal import Decimal
from unittest import mock

import requests

import api_clients
import negocio
from api_clients import ClienteClima, ClienteMoneda, ServicioExternoError

CLAVE_SECRETA = "CLAVE-SUPER-SECRETA-123"


def respuesta(status, cuerpo):
    r = requests.Response()
    r.status_code = status
    r._content = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode()
    return r


CLIMA_OK = {
    "location": {"name": "Santiago", "region": "Region Metropolitana", "country": "Chile",
                 "localtime": "2026-12-03 21:00"},
    "current": {"temp_c": 22.5, "feelslike_c": 21.9, "humidity": 40, "wind_kph": 12.2,
                "precip_mm": 0.0, "condition": {"text": "Despejado"}},
}


class Base(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.multiple(
            "config", api_key_clima=lambda: CLAVE_SECRETA, api_key_moneda=lambda: CLAVE_SECRETA
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.sesion = mock.Mock(spec=requests.Session)


class TestClima(Base):
    def cliente(self):
        return ClienteClima(sesion=self.sesion, timeout=3)

    def test_ok(self):
        self.sesion.get.return_value = respuesta(200, CLIMA_OK)
        clima = self.cliente().clima_actual("Santiago")
        self.assertEqual(clima["temperatura_c"], 22.5)
        self.assertEqual(clima["pais"], "Chile")
        self.assertEqual(self.sesion.get.call_args.kwargs["timeout"], 3)
        self.assertEqual(self.sesion.get.call_args.kwargs["params"]["q"], "Santiago")

    def test_ciudad_inexistente(self):
        self.sesion.get.return_value = respuesta(400, {"error": {"code": 1006, "message": "No matching"}})
        with self.assertRaisesRegex(ServicioExternoError, "No se encontró la ciudad"):
            self.cliente().clima_actual("Zzzzz")

    def test_codigos_http(self):
        for status, texto in [(401, "clave"), (403, "denegado"), (404, "no existe"),
                              (429, "límite"), (500, "no está disponible"), (503, "no está disponible"),
                              (418, "inesperado")]:
            self.sesion.get.return_value = respuesta(status, {"error": {"code": 2006}})
            with self.assertRaisesRegex(ServicioExternoError, texto, msg=str(status)):
                self.cliente().clima_actual("Santiago")

    def test_timeout_y_conexion_no_filtran_la_clave(self):
        for exc in (
            requests.exceptions.Timeout(f"https://api.weatherapi.com/?key={CLAVE_SECRETA}"),
            requests.exceptions.ConnectionError(f"https://api.weatherapi.com/?key={CLAVE_SECRETA}"),
            requests.exceptions.RequestException(f"https://api.weatherapi.com/?key={CLAVE_SECRETA}"),
        ):
            self.sesion.get.side_effect = exc
            with self.assertRaises(ServicioExternoError) as ctx:
                self.cliente().clima_actual("Santiago")
            self.assertNotIn(CLAVE_SECRETA, str(ctx.exception))
            self.assertIsNone(ctx.exception.__cause__)
            self.assertTrue(ctx.exception.__suppress_context__)

    def test_json_invalido_o_inesperado(self):
        for cuerpo in (b"<html>", b"[1,2]", json.dumps({"location": {}}).encode(),
                       json.dumps({"location": CLIMA_OK["location"],
                                   "current": {**CLIMA_OK["current"], "temp_c": "abc"}}).encode()):
            self.sesion.get.return_value = respuesta(200, cuerpo)
            with self.assertRaises(ServicioExternoError):
                self.cliente().clima_actual("Santiago")


class TestMoneda(Base):
    def cliente(self):
        return ClienteMoneda(sesion=self.sesion, timeout=3)

    def test_ok_y_clave_en_header(self):
        self.sesion.get.return_value = respuesta(200, b'{"data": {"CLP": 951.1234567}}')
        tasa = self.cliente().tipos_de_cambio("USD", ["CLP"])
        self.assertEqual(tasa["CLP"], Decimal("951.1234567"))
        kw = self.sesion.get.call_args.kwargs
        self.assertEqual(kw["headers"], {"apikey": CLAVE_SECRETA})
        self.assertNotIn("apikey", kw["params"])
        self.assertNotIn(CLAVE_SECRETA, str(kw["params"]))

    def test_errores(self):
        for status, texto in [(401, "clave"), (422, "no son válidos"), (429, "límite"), (500, "no está disponible")]:
            self.sesion.get.return_value = respuesta(status, {"message": "x"})
            with self.assertRaisesRegex(ServicioExternoError, texto, msg=str(status)):
                self.cliente().tipos_de_cambio("USD", ["CLP"])

    def test_respuesta_incompleta_o_invalida(self):
        for cuerpo in ({"data": {}}, {"data": {"CLP": 0}}, {"data": {"CLP": -1}},
                       {"data": {"CLP": None}}, {"data": []}, {"otra": 1}):
            self.sesion.get.return_value = respuesta(200, cuerpo)
            with self.assertRaises(ServicioExternoError, msg=str(cuerpo)):
                self.cliente().tipos_de_cambio("USD", ["CLP"])

    def test_sin_clave_configurada(self):
        with mock.patch("config.api_key_moneda", side_effect=__import__("config").ConfigError("falta")):
            with self.assertRaises(__import__("config").ConfigError):
                self.cliente().tipos_de_cambio("USD", ["CLP"])


class TestNegocio(unittest.TestCase):
    def test_pago(self):
        self.assertEqual(negocio.calcular_pago(Decimal("1000"), Decimal("0.00105")), Decimal("1.05"))
        self.assertEqual(negocio.calcular_pago(Decimal("100"), Decimal("951.1234567")), Decimal("95112.35"))

    def test_alertas(self):
        base = {"precipitacion_mm": 0, "temperatura_c": 20, "viento_kph": 10, "humedad": 50}
        self.assertEqual(negocio.evaluar_condiciones(base), [])
        malo = {"precipitacion_mm": 5, "temperatura_c": 38, "viento_kph": 50, "humedad": 95}
        self.assertEqual(len(negocio.evaluar_condiciones(malo)), 4)
        self.assertEqual(len(negocio.evaluar_condiciones({**base, "temperatura_c": 0})), 1)


class TestSesion(unittest.TestCase):
    def test_sesion_tiene_reintentos_acotados(self):
        adaptador = api_clients._crear_sesion().get_adapter("https://api.weatherapi.com")
        self.assertEqual(adaptador.max_retries.total, 2)


if __name__ == "__main__":
    unittest.main()
