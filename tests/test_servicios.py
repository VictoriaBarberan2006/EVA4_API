import unittest
from unittest import mock

import requests

import servicios
from servicios import ErrorServicio

CLAVE = "CLAVE-SECRETA-123"

CLIMA_OK = {
    "location": {"name": "Santiago", "country": "Chile", "localtime": "2026-12-03 21:00"},
    "current": {"temp_c": 22.5, "humidity": 40, "wind_kph": 12.2, "precip_mm": 0.0,
                "condition": {"text": "Despejado"}},
}


def respuesta_falsa(codigo, json=None):
    """Crea una respuesta HTTP de mentira para no usar Internet en las pruebas."""
    resp = mock.Mock()
    resp.status_code = codigo
    resp.json.return_value = json
    return resp


class PruebaBase(unittest.TestCase):
    def setUp(self):
        # Se simulan la lectura de la clave y requests.get (así no se usa Internet)
        parche_clave = mock.patch.object(servicios, "leer_clave", return_value=CLAVE)
        parche_clave.start()
        self.addCleanup(parche_clave.stop)
        parche_get = mock.patch("servicios.requests.get")
        self.get = parche_get.start()
        self.addCleanup(parche_get.stop)


class TestClima(PruebaBase):
    def test_respuesta_correcta(self):
        self.get.return_value = respuesta_falsa(200, CLIMA_OK)
        clima = servicios.obtener_clima("Santiago")
        self.assertEqual(clima["temperatura"], 22.5)
        self.assertEqual(clima["pais"], "Chile")

    def test_codigos_de_error(self):
        casos = {400: "no es válida", 401: "clave", 403: "clave", 404: "no encontró",
                 429: "límite", 500: "no está disponible", 503: "no está disponible",
                 418: "inesperado"}
        for codigo, texto in casos.items():
            self.get.return_value = respuesta_falsa(codigo)
            with self.assertRaisesRegex(ErrorServicio, texto, msg=str(codigo)):
                servicios.obtener_clima("Santiago")

    def test_errores_de_red_no_filtran_la_clave(self):
        url_con_clave = f"https://api.weatherapi.com/?key={CLAVE}"
        for error in (requests.exceptions.Timeout(url_con_clave),
                      requests.exceptions.ConnectionError(url_con_clave),
                      requests.exceptions.RequestException(url_con_clave)):
            self.get.side_effect = error
            with self.assertRaises(ErrorServicio) as contexto:
                servicios.obtener_clima("Santiago")
            self.assertNotIn(CLAVE, str(contexto.exception))

    def test_respuestas_raras(self):
        # JSON ilegible, JSON sin los campos esperados
        resp = respuesta_falsa(200)
        resp.json.side_effect = ValueError("no es json")
        for mala in (resp, respuesta_falsa(200, {"location": {}}), respuesta_falsa(200, [1, 2])):
            self.get.return_value = mala
            with self.assertRaises(ErrorServicio):
                servicios.obtener_clima("Santiago")


class TestCambio(PruebaBase):
    def test_respuesta_correcta_y_clave_en_header(self):
        self.get.return_value = respuesta_falsa(200, {"data": {"EUR": 0.92}})
        self.assertEqual(servicios.obtener_tipo_cambio("USD", "EUR"), 0.92)
        argumentos = self.get.call_args.kwargs
        self.assertEqual(argumentos["headers"], {"apikey": CLAVE})
        self.assertNotIn(CLAVE, str(argumentos["params"]))

    def test_moneda_no_soportada(self):
        self.get.return_value = respuesta_falsa(422)
        with self.assertRaisesRegex(ErrorServicio, "no está soportada"):
            servicios.obtener_tipo_cambio("USD", "CLP")

    def test_valores_invalidos(self):
        for malo in ({"data": {}}, {"data": {"EUR": 0}}, {"data": {"EUR": -1}},
                     {"data": {"EUR": None}}, {"otra": 1}):
            self.get.return_value = respuesta_falsa(200, malo)
            with self.assertRaises(ErrorServicio, msg=str(malo)):
                servicios.obtener_tipo_cambio("USD", "EUR")


if __name__ == "__main__":
    unittest.main()
