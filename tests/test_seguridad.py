import unittest

import seguridad


class TestContrasenas(unittest.TestCase):
    def test_hash_correcto_e_incorrecto(self):
        guardado = seguridad.crear_hash("Clave1234")
        self.assertNotIn("Clave1234", guardado)
        self.assertTrue(seguridad.verificar_password("Clave1234", guardado))
        self.assertFalse(seguridad.verificar_password("otra", guardado))

    def test_misma_clave_distinto_hash(self):
        self.assertNotEqual(seguridad.crear_hash("Clave1234"), seguridad.crear_hash("Clave1234"))

    def test_hash_danado_no_falla(self):
        self.assertFalse(seguridad.verificar_password("x", "texto-sin-formato"))

    def test_politica_de_contrasena(self):
        for mala in ["", "corta1", "sololetras", "12345678"]:
            with self.assertRaises(ValueError):
                seguridad.validar_password(mala)
        self.assertEqual(seguridad.validar_password("Clave1234"), "Clave1234")


class TestValidaciones(unittest.TestCase):
    def test_ciudad(self):
        self.assertEqual(seguridad.validar_ciudad("  Viña   del Mar "), "Viña del Mar")
        for mala in ["", "a", "Santiago1", "<script>", "Lima; DROP TABLE", "x" * 61]:
            with self.assertRaises(ValueError, msg=mala):
                seguridad.validar_ciudad(mala)

    def test_moneda(self):
        self.assertEqual(seguridad.validar_moneda(" eur "), "EUR")
        for mala in ["", "US", "USDD", "U$D", "123"]:
            with self.assertRaises(ValueError, msg=mala):
                seguridad.validar_moneda(mala)

    def test_monto(self):
        self.assertEqual(seguridad.validar_monto("2500,50"), 2500.5)
        for malo in ["", "abc", "-5", "0", "nan", "inf", "1e30"]:
            with self.assertRaises(ValueError, msg=malo):
                seguridad.validar_monto(malo)

    def test_usuario(self):
        self.assertEqual(seguridad.validar_usuario(" ana.diaz "), "ana.diaz")
        for malo in ["", "ab", "con espacio", "a;b", "x" * 31]:
            with self.assertRaises(ValueError, msg=malo):
                seguridad.validar_usuario(malo)


if __name__ == "__main__":
    unittest.main()
