"""Pruebas del código de gestión de empleados (no se conectan a Oracle)."""
import unittest
from datetime import date
from decimal import Decimal
from unittest import mock

import db
import empleado_repo
import entidades
import gestion_empleados
import seguridad
from models.administrador import Administrador
from models.empleado import Empleado
from models.proyecto import Proyecto
from models.rol import Rol
from models.usuario import Usuario


def crear_empleado(id_empleado=1):
    return Empleado("Ana", "Calle 1", "123", "ana@eco.cl", id_empleado, "2024-01-15", Decimal("1000"))


class TestModelos(unittest.TestCase):
    def test_empleado_suma_horas(self):
        empleado = crear_empleado()
        empleado.registrar_horas("2024-02-01", 4, "Instalación")
        empleado.registrar_horas("2024-02-02", 3.5, "Mantención")
        self.assertEqual(empleado.obtener_total_horas(), 7.5)

    def test_proyecto_calcula_horas_de_sus_empleados(self):
        proyecto = Proyecto(1, "Paneles", "Solar")
        uno, dos = crear_empleado(1), crear_empleado(2)
        uno.registrar_horas("2024-02-01", 2, "a")
        dos.registrar_horas("2024-02-01", 5, "b")
        proyecto.asignar_empleado(uno)
        proyecto.asignar_empleado(dos)
        proyecto.asignar_empleado(uno)  # no se duplica
        self.assertEqual(len(proyecto.listar_empleados()), 2)
        self.assertEqual(proyecto.calcular_horas_totales(), 7)

    def test_administrador_asigna_empleados(self):
        admin = Administrador("Jefe", "Calle 2", "456", "jefe@eco.cl", 9, "2020-01-01", 2000)
        admin.asignar_empleado(crear_empleado())
        self.assertEqual(admin.consultar_equipo([crear_empleado()]), ["Ana"])

    def test_usuario_permisos_por_rol(self):
        rol = Rol(1, "Admin")
        rol.conceder_permiso("editar")
        usuario = Usuario(1, "ana", "ana@eco.cl", seguridad.crear_hash("secreto1"))
        usuario.agregar_rol(rol)
        self.assertTrue(usuario.tiene_permiso("editar"))
        self.assertFalse(usuario.tiene_permiso("borrar"))
        self.assertFalse(usuario.autenticar("otra"))
        self.assertTrue(usuario.autenticar("secreto1"))
        self.assertFalse(Usuario(2, "b", "b@e.cl", "texto_plano").autenticar("texto_plano"))


class TestValidarEmpleado(unittest.TestCase):
    def test_datos_validos(self):
        empleado = gestion_empleados.validar_empleado(
            " 7 ", "Ana", "Calle 1", "123", "ana@eco.cl", "2024-01-15", "1500,50")
        datos = empleado.mostrar_datos()
        self.assertEqual(datos["id_empleado"], 7)
        self.assertEqual(datos["salario"], Decimal("1500.50"))
        self.assertEqual(datos["fecha_ingreso"], "2024-01-15")

    def test_datos_invalidos(self):
        base = ["1", "Ana", "Calle 1", "123", "ana@eco.cl", "2024-01-15", "1000"]
        casos = {0: "x", 1: " ", 4: "sin-arroba", 5: "15/01/2024", 6: "mucho", }
        for indice, valor in casos.items():
            datos = list(base)
            datos[indice] = valor
            with self.subTest(indice=indice), self.assertRaises(ValueError):
                gestion_empleados.validar_empleado(*datos)


class TestEmpleadoRepo(unittest.TestCase):
    def test_listar_convierte_filas_y_fechas(self):
        conexion = mock.MagicMock()
        cursor = conexion.cursor.return_value
        cursor.fetchall.return_value = [
            (1, "Ana", "Calle 1", "123", "ana@eco.cl", date(2024, 1, 15), Decimal("1000")),
        ]
        empleados = empleado_repo.listar_empleados(conexion)
        self.assertEqual(empleados[0].mostrar_datos()["fecha_ingreso"], "2024-01-15")
        cursor.close.assert_called_once()

    def test_insertar_hace_commit_con_parametros(self):
        conexion = mock.MagicMock()
        cursor = conexion.cursor.return_value
        empleado_repo.insertar_empleado(conexion, crear_empleado())
        sql, datos = cursor.execute.call_args.args
        self.assertIn(":id_empleado", sql)  # consulta parametrizada
        self.assertEqual(datos["nombre"], "Ana")
        conexion.commit.assert_called_once()

    def test_eliminar_inexistente_hace_rollback(self):
        conexion = mock.MagicMock()
        conexion.cursor.return_value.rowcount = 0
        self.assertFalse(empleado_repo.eliminar_empleado(conexion, 99))
        conexion.rollback.assert_called_once()


class TestEsquemaOracle(unittest.TestCase):
    def test_script_define_todas_las_tablas(self):
        tablas = [sentencia.split()[2] for sentencia in db.leer_sentencias()]
        self.assertEqual(len(tablas), 10)
        for tabla in ("EMPLEADOS", "REGISTROS_TIEMPO", "USUARIO_ROLES"):
            self.assertIn(tabla, tablas)

    def test_crear_tablas_omite_las_existentes(self):
        conexion = mock.MagicMock()
        error = db.oracledb.DatabaseError(mock.Mock(code=db.TABLA_YA_EXISTE))
        conexion.cursor.return_value.execute.side_effect = [None, error] + [None] * 8
        creadas, omitidas = db.crear_tablas(conexion)
        self.assertEqual(omitidas, ["DEPARTAMENTOS"])
        self.assertEqual(len(creadas), 9)


def conexion_con_empleados(*ids):
    """Simula obtener_empleado: solo existen los empleados con los IDs indicados."""
    return mock.patch.object(entidades, "obtener_empleado",
                             side_effect=lambda con, i: crear_empleado(i) if i in ids else None)


class TestValidarEntidades(unittest.TestCase):
    def test_departamento_con_empleados(self):
        with conexion_con_empleados(1, 2):
            depto = entidades.validar_departamento(None, "5", " Ventas ", "1, 2 1")
        self.assertEqual(depto.mostrar_datos(), {"id_departamento": 5, "nombre": "Ventas"})
        self.assertEqual([e.get_id_empleado() for e in depto.listar_empleados()], [1, 2])

    def test_departamento_con_empleado_inexistente(self):
        with conexion_con_empleados(1), self.assertRaises(ValueError):
            entidades.validar_departamento(None, "5", "Ventas", "1, 3")

    def test_proyecto_descripcion_opcional(self):
        with conexion_con_empleados():
            proyecto = entidades.validar_proyecto(None, "1", "Solar", "", "")
        self.assertEqual(proyecto.mostrar_datos()["descripcion"], "")

    def test_registro_valido_y_sin_id(self):
        with conexion_con_empleados(3):
            registro = entidades.validar_registro(None, "", "3", "2024-03-01", "4,5", "Obra")
        self.assertIsNone(registro.get_id_registro())
        self.assertEqual(registro.get_horas(), 4.5)

    def test_registro_horas_invalidas(self):
        for horas in ("0", "25", "-1", "abc"):
            with self.subTest(horas=horas), conexion_con_empleados(3), self.assertRaises(ValueError):
                entidades.validar_registro(None, "", "3", "2024-03-01", horas, "Obra")

    def test_rol_normaliza_permisos(self):
        rol = entidades.validar_rol("1", "Admin", "Editar, ver, , editar")
        self.assertEqual(rol.listar_permisos(), ["editar", "ver"])

    def test_usuario_guarda_hash_y_mantiene_el_anterior(self):
        con = mock.MagicMock()
        with conexion_con_empleados():
            nuevo = entidades.validar_usuario(con, "1", "ana.p", "a@e.cl", "Clave1234", "", "", "s")
            self.assertNotEqual(nuevo.get_contrasena(), "Clave1234")
            self.assertTrue(nuevo.autenticar("Clave1234"))
            editado = entidades.validar_usuario(con, "1", "ana.p", "a@e.cl", "", "", "", "n", anterior=nuevo)
        self.assertEqual(editado.get_contrasena(), nuevo.get_contrasena())
        self.assertFalse(editado.esta_activo())

    def test_usuario_sin_contrasena_al_crear(self):
        with self.assertRaises(ValueError):
            entidades.validar_usuario(None, "1", "ana.p", "a@e.cl", "", "", "", "s")

    def test_usuario_con_rol_inexistente(self):
        with conexion_con_empleados(), mock.patch.object(entidades, "obtener_rol", return_value=None), \
                self.assertRaises(ValueError):
            entidades.validar_usuario(None, "1", "ana.p", "a@e.cl", "Clave1234", "", "7", "s")

    def test_todas_las_entidades_tienen_lo_necesario(self):
        claves = {"titulo", "singular", "icono", "campos", "construir", "listar", "obtener",
                  "insertar", "actualizar", "eliminar", "formulario", "resumen"}
        for nombre, entidad in entidades.ENTIDADES.items():
            with self.subTest(entidad=nombre):
                self.assertLessEqual(claves, set(entidad))
                self.assertEqual(entidad["campos"][0][0], "id")


class TestConsola(unittest.TestCase):
    def test_pedir_valores_mantiene_y_vacia(self):
        entidad = entidades.ENTIDADES["proyectos"]
        anterior = Proyecto(1, "Solar", "Paneles")
        with mock.patch("builtins.input", side_effect=["", "-", ""]):
            valores = gestion_empleados.pedir_valores(entidad, anterior, 1)
        self.assertEqual(valores, {"id": "1", "nombre": "Solar", "descripcion": "", "empleados": ""})

    def test_menu_crea_un_rol(self):
        con = mock.MagicMock()
        entidad = dict(entidades.ENTIDADES["roles"], insertar=mock.Mock())
        respuestas = ["1", "4", "Soporte", "ver", "0"]
        with mock.patch("builtins.input", side_effect=respuestas), mock.patch("builtins.print"):
            gestion_empleados.menu_entidad(con, entidad)
        rol = entidad["insertar"].call_args.args[1]
        self.assertEqual((rol.get_id_rol(), rol.get_nombre(), rol.listar_permisos()), (4, "Soporte", ["ver"]))


if __name__ == "__main__":
    unittest.main()
