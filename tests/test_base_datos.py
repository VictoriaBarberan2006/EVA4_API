import os
import tempfile
import unittest
from unittest import mock

import base_datos


class TestBaseDatos(unittest.TestCase):
    def setUp(self):
        # Cada prueba usa una base de datos temporal, no la real
        self.carpeta = tempfile.TemporaryDirectory()
        for nombre, valor in [("CARPETA", self.carpeta.name),
                              ("ARCHIVO", os.path.join(self.carpeta.name, "test.db"))]:
            parche = mock.patch.object(base_datos, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)
        self.addCleanup(self.carpeta.cleanup)
        base_datos.crear_tablas()

    def test_usuarios(self):
        self.assertFalse(base_datos.hay_usuarios())
        base_datos.guardar_usuario("admin", "hash-de-prueba")
        self.assertTrue(base_datos.hay_usuarios())
        self.assertEqual(base_datos.obtener_hash("admin"), "hash-de-prueba")
        self.assertIsNone(base_datos.obtener_hash("fantasma"))

    def test_inyeccion_sql_no_funciona(self):
        base_datos.guardar_usuario("admin", "hash")
        self.assertIsNone(base_datos.obtener_hash("' OR '1'='1"))

    def test_historial_por_usuario(self):
        base_datos.guardar_consulta("admin", "pago", {"total": 10.5})
        base_datos.guardar_consulta("otro", "clima", {})
        historial = base_datos.ultimas_consultas("admin")
        self.assertEqual(len(historial), 1)
        self.assertIn("10.5", historial[0][2])


if __name__ == "__main__":
    unittest.main()
