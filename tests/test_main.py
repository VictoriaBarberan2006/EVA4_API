import unittest

import main


class TestAlertas(unittest.TestCase):
    def test_generar_alertas_por_condiciones(self):
        clima = {
            "lluvia": 3.0,
            "temperatura": 36,
            "humedad": 91,
            "viento": 45,
        }
        alertas = main.obtener_alertas(clima)
        self.assertEqual(len(alertas), 4)

    def test_condiciones_favorables_sin_alertas(self):
        clima = {
            "lluvia": 1.0,
            "temperatura": 20,
            "humedad": 50,
            "viento": 10,
        }
        self.assertEqual(main.obtener_alertas(clima), [])


if __name__ == "__main__":
    unittest.main()
