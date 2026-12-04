import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import auth
import seguridad
from db import Repositorio, UsuarioExistenteError


class TestPasswords(unittest.TestCase):
    def test_hash_y_verificacion(self):
        h = seguridad.hash_password("Clave1234")
        self.assertNotIn("Clave1234", h)
        self.assertTrue(seguridad.verificar_password("Clave1234", h))
        self.assertFalse(seguridad.verificar_password("otra", h))

    def test_sal_distinta_por_hash(self):
        self.assertNotEqual(seguridad.hash_password("Clave1234"), seguridad.hash_password("Clave1234"))

    def test_hash_corrupto_no_lanza(self):
        self.assertFalse(seguridad.verificar_password("x", "basura"))
        self.assertFalse(seguridad.verificar_password("x", "pbkdf2_sha256$no$zz$zz"))

    def test_politica(self):
        for mala in ["", "corta1", "sololetras", "12345678"]:
            with self.assertRaises(seguridad.ValidacionError):
                seguridad.validar_password_nueva(mala)
        seguridad.validar_password_nueva("Clave1234")


class TestValidadores(unittest.TestCase):
    def test_ciudad_valida(self):
        for c in ["Santiago", "São Paulo", "  New   York ", "Viña del Mar", "Coyhaique", "St. John's"]:
            seguridad.validar_ciudad(c)
        self.assertEqual(seguridad.validar_ciudad("  New   York "), "New York")

    def test_ciudad_invalida(self):
        for c in ["", "a", "Santiago1", "<script>", "Lima; DROP TABLE", "a" * 61, "../etc", "Lima&key=x"]:
            with self.assertRaises(seguridad.ValidacionError, msg=c):
                seguridad.validar_ciudad(c)

    def test_moneda(self):
        self.assertEqual(seguridad.validar_moneda(" clp "), "CLP")
        for m in ["", "US", "USDD", "U$D", "123"]:
            with self.assertRaises(seguridad.ValidacionError, msg=m):
                seguridad.validar_moneda(m)

    def test_monto(self):
        self.assertEqual(seguridad.validar_monto("2500,50"), Decimal("2500.50"))
        self.assertEqual(seguridad.validar_monto("1500000"), Decimal("1500000"))
        for m in ["", "abc", "-5", "0", "NaN", "Infinity", "1e30", "99999999999999"]:
            with self.assertRaises(seguridad.ValidacionError, msg=m):
                seguridad.validar_monto(m)

    def test_usuario(self):
        self.assertEqual(seguridad.validar_usuario(" ana.diaz "), "ana.diaz")
        for u in ["", "ab", "con espacio", "a;b", "x" * 31]:
            with self.assertRaises(seguridad.ValidacionError, msg=u):
                seguridad.validar_usuario(u)


class TestAuth(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repositorio(Path(self.tmp.name) / "t.db")

    def tearDown(self):
        self.tmp.cleanup()

    def test_flujo_login(self):
        self.assertFalse(self.repo.hay_usuarios())
        auth.registrar_usuario(self.repo, "admin", "Clave1234")
        self.assertTrue(self.repo.hay_usuarios())
        self.assertNotIn("Clave1234", self.repo.obtener_hash("admin"))
        self.assertTrue(auth.verificar_credenciales(self.repo, "admin", "Clave1234"))
        self.assertFalse(auth.verificar_credenciales(self.repo, "admin", "incorrecta1"))
        self.assertFalse(auth.verificar_credenciales(self.repo, "fantasma", "Clave1234"))
        self.assertFalse(auth.verificar_credenciales(self.repo, "", ""))
        self.assertFalse(auth.verificar_credenciales(self.repo, "admin", ""))

    def test_usuario_duplicado(self):
        auth.registrar_usuario(self.repo, "admin", "Clave1234")
        with self.assertRaises(UsuarioExistenteError):
            auth.registrar_usuario(self.repo, "admin", "Otra12345")

    def test_inyeccion_sql_en_login(self):
        auth.registrar_usuario(self.repo, "admin", "Clave1234")
        self.assertFalse(auth.verificar_credenciales(self.repo, "' OR '1'='1", "x"))

    def test_historial(self):
        self.repo.registrar_consulta("admin", "pago", {"total": Decimal("10.50"), "origen": "CLP"})
        self.repo.registrar_consulta("otro", "clima", {})
        h = self.repo.ultimas_consultas("admin")
        self.assertEqual(len(h), 1)
        self.assertEqual(h[0]["detalle"]["total"], "10.50")


if __name__ == "__main__":
    unittest.main()
