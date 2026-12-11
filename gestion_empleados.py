"""Gestión de empleados en Oracle Database (consola): CRUD de empleados, departamentos,
proyectos, registros de tiempo, roles y usuarios.

Para ejecutar:  python gestion_empleados.py   (o la opción 6 de: python main.py --console)
"""
import getpass

import oracledb

from db import conectar_oracle
from entidades import ENTIDADES, a_texto, validar_empleado  # noqa: F401  (validar_empleado se reexporta)

VACIAR = "-"  # escribir '-' deja vacío un campo opcional al actualizar


def pedir_valores(entidad, anterior=None, id_valor=""):
    """Pide por consola cada campo (salvo el ID). Enter mantiene el valor actual."""
    actuales = entidad["formulario"](anterior) if anterior is not None else {}
    valores = {"id": a_texto(id_valor)}
    for clave, etiqueta, tipo in entidad["campos"][1:]:
        actual = a_texto(actuales.get(clave))
        if tipo == "password":
            pista = " (Enter para mantener)" if anterior is not None else ""
            valores[clave] = getpass.getpass(f"{etiqueta}{pista}: ")
            continue
        if tipo == "si_no":
            actual = actual or "s"
            etiqueta += " (s/n)"
        if tipo == "opcional" and anterior is not None:
            etiqueta += f" ('{VACIAR}' para vaciar)"
        valor = input(f"{etiqueta} [{actual}]: ").strip()
        if valor == VACIAR and tipo == "opcional":
            valor = ""
        elif valor == "":
            valor = actual
        valores[clave] = valor
    return valores


def pedir_id(entidad, accion):
    texto = input(f"ID del {entidad['singular']} a {accion}: ").strip()
    try:
        return int(texto)
    except ValueError:
        raise ValueError("El ID debe ser un número entero.") from None


def mostrar(entidad, objetos):
    if not objetos:
        print(f"No hay {entidad['titulo'].lower()} registrados.")
    for objeto in objetos:
        titulo, detalle = entidad["resumen"](objeto)
        print(f"- {titulo}\n    {detalle}")


def menu_entidad(connection, entidad):
    singular = entidad["singular"]
    while True:
        print(f"\n--- {entidad['titulo']} ---")
        print(f"1. Crear {singular}\n2. Listar\n3. Actualizar {singular}")
        print(f"4. Eliminar {singular}\n0. Volver")
        opcion = input("Opción: ").strip()

        try:
            if opcion == "1":
                id_valor = "" if entidad.get("id_automatico") else input(f"ID del {singular}: ")
                objeto = entidad["construir"](connection, pedir_valores(entidad, id_valor=id_valor), None)
                entidad["insertar"](connection, objeto)
                print(f"{singular.capitalize()} guardado en la base de datos.")
            elif opcion == "2":
                mostrar(entidad, entidad["listar"](connection))
            elif opcion == "3":
                id_objeto = pedir_id(entidad, "actualizar")
                anterior = entidad["obtener"](connection, id_objeto)
                if anterior is None:
                    print(f"No existe un {singular} con ese ID.")
                    continue
                valores = pedir_valores(entidad, anterior, id_objeto)
                objeto = entidad["construir"](connection, valores, anterior)
                entidad["actualizar"](connection, objeto)
                print(f"{singular.capitalize()} actualizado.")
            elif opcion == "4":
                id_objeto = pedir_id(entidad, "eliminar")
                if input("¿Confirmas la eliminación? (s/N): ").strip().lower() != "s":
                    print("Eliminación cancelada.")
                elif entidad["eliminar"](connection, id_objeto):
                    print(f"{singular.capitalize()} eliminado.")
                else:
                    print(f"No existe un {singular} con ese ID.")
            elif opcion == "0":
                return
            else:
                print("Opción no válida.")
        except ValueError as error:
            print(error)
        except oracledb.IntegrityError:
            print("Operación rechazada por Oracle: el ID ya existe o hay datos relacionados.")
        except oracledb.DatabaseError:
            print("Error al guardar o consultar en Oracle. Revise la conexión y los datos.")


def ejecutar_menu(connection):
    claves = list(ENTIDADES)
    while True:
        print("\n=== Gestión de empleados (Oracle) ===")
        for numero, clave in enumerate(claves, start=1):
            print(f"{numero}. {ENTIDADES[clave]['titulo']}")
        print("0. Salir")
        opcion = input("Opción: ").strip()
        if opcion == "0":
            print("Hasta luego.")
            return
        if opcion.isdigit() and 1 <= int(opcion) <= len(claves):
            menu_entidad(connection, ENTIDADES[claves[int(opcion) - 1]])
        else:
            print("Opción no válida.")


def main():
    connection = None
    try:
        connection = conectar_oracle()
        print("Conexión exitosa a Oracle Database")
        ejecutar_menu(connection)
    except ValueError as error:
        print(error)
    except oracledb.DatabaseError:
        print("No se pudo conectar a Oracle. Revise ORACLE_USER, ORACLE_PASSWORD y ORACLE_DSN en .env")
    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()
