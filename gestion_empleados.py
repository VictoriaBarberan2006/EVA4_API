"""CRUD de empleados en Oracle Database (consola).

Para ejecutar:  python gestion_empleados.py   (o la opción 6 de: python main.py --console)
"""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import oracledb

from db import conectar_oracle
from empleado_repo import (
    actualizar_empleado,
    eliminar_empleado,
    insertar_empleado,
    listar_empleados,
    obtener_empleado,
)
from models.empleado import Empleado

def pedir_dato(etiqueta, actual=None, convertir=str):
    if isinstance(actual, (date, datetime)):
        actual = actual.strftime("%Y-%m-%d")

    valor = input(f"{etiqueta} [{actual or ''}]: ").strip()
    if not valor:
        if actual is not None:
            return convertir(actual)
        raise ValueError(f"El campo {etiqueta} es obligatorio.")

    try:
        return convertir(valor)
    except (ValueError, InvalidOperation) as error:
        raise ValueError(f"Valor inválido para {etiqueta}.") from error


def pedir_empleado(id_empleado, anterior=None):
    datos = anterior.mostrar_datos() if anterior else {}
    nombre = pedir_dato("Nombre", datos.get("nombre"))
    direccion = pedir_dato("Dirección", datos.get("direccion"))
    telefono = pedir_dato("Teléfono", datos.get("telefono"))
    email = pedir_dato("Email", datos.get("email"))
    fecha = pedir_dato(
        "Fecha de ingreso (AAAA-MM-DD)",
        datos.get("fecha_ingreso"),
        date.fromisoformat,
    )
    salario = pedir_dato("Salario", datos.get("salario"), Decimal)

    return Empleado(
        nombre, direccion, telefono, email, id_empleado, fecha.isoformat(), salario
    )


def validar_empleado(id_empleado, nombre, direccion, telefono, email, fecha_ingreso, salario):
    """Construye un Empleado a partir de texto (formulario Flet). Lanza ValueError si algo falla."""
    try:
        id_empleado = int(str(id_empleado).strip())
    except ValueError:
        raise ValueError("El ID del empleado debe ser un número entero.") from None
    if id_empleado <= 0:
        raise ValueError("El ID del empleado debe ser positivo.")

    textos = {"Nombre": nombre, "Dirección": direccion, "Teléfono": telefono, "Email": email}
    for etiqueta, valor in textos.items():
        if not str(valor or "").strip():
            raise ValueError(f"El campo {etiqueta} es obligatorio.")
    if "@" not in email:
        raise ValueError("Email inválido.")

    try:
        fecha = date.fromisoformat(str(fecha_ingreso).strip())
    except ValueError:
        raise ValueError("Fecha de ingreso inválida: use el formato AAAA-MM-DD.") from None
    try:
        salario = Decimal(str(salario).strip().replace(",", "."))
    except InvalidOperation:
        raise ValueError("Salario inválido: ingrese un número.") from None
    if not salario.is_finite() or salario < 0:
        raise ValueError("El salario debe ser un número positivo.")

    return Empleado(
        nombre.strip(), direccion.strip(), telefono.strip(), email.strip(),
        id_empleado, fecha.isoformat(), salario,
    )


def mostrar_empleados(empleados):
    if not empleados:
        print("No hay empleados registrados.")
        return

    for empleado in empleados:
        datos = empleado.mostrar_datos()
        print(
            f"ID: {datos['id_empleado']} | {datos['nombre']} | {datos['email']} | "
            f"Ingreso: {datos['fecha_ingreso']} | Salario: {datos['salario']}"
        )


def ejecutar_menu(connection):
    while True:
        print("\n--- CRUD de empleados ---")
        print("1. Crear empleado\n2. Listar empleados\n3. Actualizar empleado")
        print("4. Eliminar empleado\n5. Salir")
        opcion = input("Opción: ").strip()

        try:
            if opcion == "1":
                id_empleado = int(input("ID del empleado: "))
                insertar_empleado(connection, pedir_empleado(id_empleado))
                print("Empleado guardado en la base de datos.")
            elif opcion == "2":
                mostrar_empleados(listar_empleados(connection))
            elif opcion == "3":
                id_empleado = int(input("ID del empleado a actualizar: "))
                anterior = obtener_empleado(connection, id_empleado)
                if anterior is None:
                    print("No existe un empleado con ese ID.")
                    continue
                actualizar_empleado(connection, pedir_empleado(id_empleado, anterior))
                print("Empleado actualizado.")
            elif opcion == "4":
                id_empleado = int(input("ID del empleado a eliminar: "))
                confirmado = input("¿Confirmas la eliminación? (s/N): ").lower()
                if confirmado != "s":
                    print("Eliminación cancelada.")
                elif eliminar_empleado(connection, id_empleado):
                    print("Empleado eliminado.")
                else:
                    print("No existe un empleado con ese ID.")
            elif opcion == "5":
                print("Hasta luego.")
                return
            else:
                print("Opción no válida.")
        except ValueError as error:
            print(error)
        except oracledb.DatabaseError as error:
            print(f"Error al guardar o consultar en Oracle: {error}")


def main():
    connection = None
    try:
        connection = conectar_oracle()
        print("Conexión exitosa a Oracle Database")
        ejecutar_menu(connection)
    except ValueError as error:
        print(error)
    except oracledb.DatabaseError as error:
        print(f"Error al trabajar con Oracle: {error}")
    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()

