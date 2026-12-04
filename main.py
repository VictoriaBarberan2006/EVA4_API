"""EcoTech Solutions: consulta de clima y tipo de cambio (Unidad 3, ES3).

Para ejecutar:  python main.py
"""
import getpass

import base_datos
import seguridad
import servicios

MAX_INTENTOS = 3  # intentos de login permitidos


def pedir_dato(mensaje, validar):
    """Pregunta hasta que el dato sea válido. Si el usuario solo presiona Enter, cancela (None)."""
    while True:
        texto = input(mensaje + " (Enter para cancelar): ")
        if texto.strip() == "":
            return None
        try:
            return validar(texto)
        except ValueError as error:
            print("  [X]", error)


# ---------- Cuentas e inicio de sesión ----------

def crear_cuenta():
    """Crea un usuario nuevo. Devuelve su nombre, o None si se canceló."""
    usuario = pedir_dato("Nuevo usuario", seguridad.validar_usuario)
    if usuario is None:
        return None
    if base_datos.obtener_hash(usuario) is not None:
        print("  [X] Ese usuario ya existe.")
        return None

    while True:
        password = getpass.getpass("Contraseña (Enter para cancelar): ")  # getpass no muestra lo escrito
        if password == "":
            return None
        try:
            seguridad.validar_password(password)
        except ValueError as error:
            print("  [X]", error)
            continue
        if getpass.getpass("Repita la contraseña: ") != password:
            print("  [X] Las contraseñas no coinciden.")
            continue
        break

    base_datos.guardar_usuario(usuario, seguridad.crear_hash(password))  # se guarda el hash, no la contraseña
    print("  [OK] Usuario creado.")
    return usuario


def iniciar_sesion():
    """Devuelve el nombre del usuario autenticado, o None si no logró entrar."""
    if not base_datos.hay_usuarios():
        print("Primer uso: cree la cuenta del administrador.")
        return crear_cuenta()

    for _ in range(MAX_INTENTOS):
        usuario = input("Usuario: ").strip()
        password = getpass.getpass("Contraseña: ")
        hash_guardado = base_datos.obtener_hash(usuario)
        if hash_guardado is not None and seguridad.verificar_password(password, hash_guardado):
            return usuario
        # El mensaje es el mismo si falla el usuario o la contraseña (no da pistas)
        print("  [X] Credenciales inválidas.")

    print("Demasiados intentos fallidos. Cerrando.")
    return None


# ---------- Funcionalidades ----------

def obtener_alertas(clima):
    """Devuelve una lista de advertencias para trabajar al aire libre."""
    alertas = []
    if clima["lluvia"] >= 2.5:
        alertas.append("Lluvia: considere reprogramar trabajos al aire libre.")
    if clima["temperatura"] >= 35:
        alertas.append("Calor extremo: pausas e hidratación obligatorias.")
    if clima["temperatura"] <= 3:
        alertas.append("Frío intenso: riesgo de heladas.")
    if clima["viento"] >= 40:
        alertas.append("Viento fuerte: evite trabajos en altura.")
    if clima["humedad"] >= 90:
        alertas.append("Humedad muy alta: proteja los equipos.")
    return alertas


def mostrar_clima(usuario):
    ciudad = pedir_dato("Ciudad del proyecto", seguridad.validar_ciudad)
    if ciudad is None:
        return
    clima = servicios.obtener_clima(ciudad)
    alertas = obtener_alertas(clima)

    print(f"\n  {clima['ciudad']}, {clima['pais']} ({clima['hora_local']})")
    print(f"  Estado:      {clima['estado']}")
    print(f"  Temperatura: {clima['temperatura']} °C")
    print(f"  Humedad:     {clima['humedad']} %")
    print(f"  Viento:      {clima['viento']} km/h")
    print(f"  Lluvia:      {clima['lluvia']} mm")
    if alertas:
        print("  Alertas:")
        for alerta in alertas:
            print("   -", alerta)
    else:
        print("  Condiciones favorables para operar.")

    clima["alertas"] = alertas
    base_datos.guardar_consulta(usuario, "clima", clima)


def mostrar_tipo_cambio(usuario):
    base = pedir_dato("Moneda base (ej.: USD)", seguridad.validar_moneda)
    if base is None:
        return
    destino = pedir_dato("Moneda destino (ej.: EUR)", seguridad.validar_moneda)
    if destino is None:
        return
    tasa = servicios.obtener_tipo_cambio(base, destino)

    print(f"\n  1 {base} = {tasa} {destino}")
    base_datos.guardar_consulta(usuario, "tipo_cambio", {"base": base, "destino": destino, "tasa": tasa})


def calcular_pago(usuario):
    monto = pedir_dato("Monto a pagar", seguridad.validar_monto)
    if monto is None:
        return
    origen = pedir_dato("Moneda del monto (ej.: EUR)", seguridad.validar_moneda)
    if origen is None:
        return
    destino = pedir_dato("Moneda de pago en el país del proyecto (ej.: USD)", seguridad.validar_moneda)
    if destino is None:
        return
    tasa = servicios.obtener_tipo_cambio(origen, destino)
    total = round(monto * tasa, 2)

    print(f"\n  {monto} {origen} x {tasa} = {total} {destino}")
    base_datos.guardar_consulta(
        usuario, "pago",
        {"monto": monto, "origen": origen, "destino": destino, "tasa": tasa, "total": total},
    )


def ver_historial(usuario):
    consultas = base_datos.ultimas_consultas(usuario)
    if not consultas:
        print("\n  Aún no hay consultas guardadas.")
    for fecha, tipo, detalle in consultas:
        print(f"  {fecha}  [{tipo}]  {detalle}")


# ---------- Programa principal ----------

def mostrar_menu(usuario):
    print(f"\n=== EcoTech Solutions | sesión: {usuario} ===")
    print("1. Consultar clima de un proyecto")
    print("2. Consultar tipo de cambio")
    print("3. Calcular pago internacional")
    print("4. Ver historial de consultas")
    print("5. Crear otro usuario")
    print("0. Salir")


def main():
    base_datos.crear_tablas()
    try:
        usuario = iniciar_sesion()
        if usuario is None:
            return

        while True:
            mostrar_menu(usuario)
            opcion = input("Opción: ").strip()
            if opcion == "0":
                break
            try:
                if opcion == "1":
                    mostrar_clima(usuario)
                elif opcion == "2":
                    mostrar_tipo_cambio(usuario)
                elif opcion == "3":
                    calcular_pago(usuario)
                elif opcion == "4":
                    ver_historial(usuario)
                elif opcion == "5":
                    crear_cuenta()
                else:
                    print("  [X] Opción inválida.")
            except servicios.ErrorServicio as error:
                print("  [X]", error)  # el mensaje ya es seguro para el usuario
            except Exception:
                # Última red de seguridad: el programa no se cae ni muestra detalles internos
                print("  [X] Ocurrió un error inesperado. Intente nuevamente.")
    except (KeyboardInterrupt, EOFError):
        print("\nSesión finalizada.")


if __name__ == "__main__":
    main()
