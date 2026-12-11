"""EcoTech Solutions: consulta de clima y tipo de cambio (Unidad 3, ES3).

Para ejecutar:  python main.py
"""
import getpass
import sys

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
    print("6. Gestionar empleados (Oracle)")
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
                elif opcion == "6":
                    import gestion_empleados  # se importa aquí: solo esta opción necesita Oracle
                    gestion_empleados.main()
                else:
                    print("  [X] Opción inválida.")
            except servicios.ErrorServicio as error:
                print("  [X]", error)  # el mensaje ya es seguro para el usuario
            except Exception:
                # Última red de seguridad: el programa no se cae ni muestra detalles internos
                print("  [X] Ocurrió un error inesperado. Intente nuevamente.")
    except (KeyboardInterrupt, EOFError):
        print("\nSesión finalizada.")


def main_gui(page):
    """Interfaz gráfica de escritorio basada en Flet."""
    import flet as ft

    page.title = "EcoTech Solutions"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.window.width = 1100
    page.window.height = 760
    page.window.min_width = 760
    page.window.min_height = 600

    base_datos.crear_tablas()
    sesion = {"usuario": None}

    colores = {
        "verde": ft.Colors.GREEN_700,
        "verde_claro": ft.Colors.GREEN_50,
        "azul": ft.Colors.BLUE_700,
        "gris": ft.Colors.BLUE_GREY_700,
        "fondo": ft.Colors.GREY_100,
    }

    def mensaje(texto, correcto=True):
        snack = ft.SnackBar(
            content=ft.Text(texto),
            bgcolor=ft.Colors.GREEN_700 if correcto else ft.Colors.RED_700,
        )
        page.overlay.append(snack)
        snack.open = True
        page.update()

    def mensaje_operacion(error=None):
        if error is None:
            return "Ocurrió un error inesperado. Intente nuevamente."
        if isinstance(error, (ValueError, servicios.ErrorServicio)):
            return str(error)
        return "Ocurrió un error inesperado. Intente nuevamente."

    def mostrar_login():
        usuario = ft.TextField(label="Usuario", prefix_icon=ft.Icons.PERSON, autofocus=True)
        password = ft.TextField(
            label="Contraseña",
            password=True,
            can_reveal_password=True,
            prefix_icon=ft.Icons.LOCK,
        )
        estado = ft.Text("", color=ft.Colors.RED_700)
        primer_uso = not base_datos.hay_usuarios()
        intentos = {"cantidad": 0}

        def iniciar(e):
            estado.value = ""
            if intentos["cantidad"] >= MAX_INTENTOS:
                estado.value = "Demasiados intentos fallidos."
                page.update()
                return
            nombre = usuario.value.strip()
            hash_guardado = base_datos.obtener_hash(nombre)
            if hash_guardado is None or not seguridad.verificar_password(password.value, hash_guardado):
                intentos["cantidad"] += 1
                estado.value = "Usuario o contraseña incorrectos."
                if intentos["cantidad"] >= MAX_INTENTOS:
                    estado.value = "Demasiados intentos fallidos."
                page.update()
                return
            sesion["usuario"] = nombre
            mostrar_aplicacion()

        def crear(e):
            mostrar_crear_usuario()

        accion_principal = ft.FilledButton(
            "Iniciar sesión",
            icon=ft.Icons.LOGIN,
            on_click=iniciar,
            style=ft.ButtonStyle(
                bgcolor=colores["verde"],
                color=ft.Colors.WHITE,
                padding=18,
            ),
        )
        if primer_uso:
            accion_principal = ft.FilledButton(
                "Crear cuenta administradora",
                icon=ft.Icons.PERSON_ADD,
                on_click=lambda e: mostrar_crear_usuario(es_primer_uso=True),
                style=ft.ButtonStyle(
                    bgcolor=colores["verde"],
                    color=ft.Colors.WHITE,
                    padding=18,
                ),
            )

        password.on_submit = iniciar
        tarjeta = ft.Container(
            width=430,
            padding=32,
            border_radius=20,
            bgcolor=ft.Colors.WHITE,
            shadow=ft.BoxShadow(
                blur_radius=24,
                color=ft.Colors.with_opacity(0.12, ft.Colors.BLACK),
            ),
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.ECO, size=52, color=colores["verde"]),
                    ft.Text("EcoTech Solutions", size=28, weight=ft.FontWeight.BOLD),
                    ft.Text("Acceso seguro", size=15, color=colores["gris"]),
                    ft.Container(height=12),
                    usuario,
                    password,
                    estado,
                    ft.Container(height=8),
                    accion_principal,
                    ft.TextButton(
                        "Crear un usuario",
                        on_click=crear,
                        visible=not primer_uso,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
            ),
        )
        page.clean()
        page.add(
            ft.Container(
                expand=True,
                bgcolor=colores["verde_claro"],
                alignment=ft.Alignment.CENTER,
                content=tarjeta,
            )
        )
        page.update()

    def mostrar_crear_usuario(es_primer_uso=False):
        nuevo = ft.TextField(label="Usuario", prefix_icon=ft.Icons.PERSON)
        password = ft.TextField(
            label="Contraseña",
            password=True,
            can_reveal_password=True,
            prefix_icon=ft.Icons.LOCK,
        )
        repetir = ft.TextField(
            label="Repetir contraseña",
            password=True,
            can_reveal_password=True,
            prefix_icon=ft.Icons.LOCK_OUTLINE,
        )
        estado = ft.Text("", color=ft.Colors.RED_700)

        def crear(e):
            try:
                nombre = seguridad.validar_usuario(nuevo.value)
                seguridad.validar_password(password.value)
                if password.value != repetir.value:
                    raise ValueError("Las contraseñas no coinciden.")
                if base_datos.obtener_hash(nombre) is not None:
                    raise ValueError("Ese usuario ya existe.")
                base_datos.guardar_usuario(nombre, seguridad.crear_hash(password.value))
                mensaje("Usuario creado correctamente.")
                if es_primer_uso:
                    sesion["usuario"] = nombre
                    mostrar_aplicacion()
                else:
                    mostrar_login()
            except ValueError as error:
                estado.value = str(error)
                page.update()

        tarjeta = ft.Container(
            width=430,
            padding=32,
            border_radius=20,
            bgcolor=ft.Colors.WHITE,
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.PERSON_ADD, size=52, color=colores["verde"]),
                    ft.Text("Crear usuario", size=26, weight=ft.FontWeight.BOLD),
                    nuevo,
                    password,
                    repetir,
                    estado,
                    ft.FilledButton(
                        "Crear cuenta",
                        icon=ft.Icons.CHECK,
                        on_click=crear,
                        style=ft.ButtonStyle(bgcolor=colores["verde"], color=ft.Colors.WHITE),
                    ),
                    ft.TextButton("Volver", on_click=lambda e: mostrar_login()),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
            ),
        )
        page.clean()
        page.add(
            ft.Container(
                expand=True,
                bgcolor=colores["verde_claro"],
                alignment=ft.Alignment.CENTER,
                content=tarjeta,
            )
        )
        page.update()

    def tarjeta_resultado(titulo, contenido):
        return ft.Card(
            elevation=2,
            content=ft.Container(
                padding=20,
                border_radius=12,
                bgcolor=ft.Colors.WHITE,
                content=ft.Column(
                    [
                        ft.Text(titulo, size=18, weight=ft.FontWeight.BOLD),
                        contenido,
                    ],
                    spacing=12,
                ),
            ),
        )

    def vista_clima():
        ciudad = ft.TextField(label="Ciudad del proyecto", value="", prefix_icon=ft.Icons.LOCATION_CITY)
        resultado = ft.Column([])
        progreso = ft.ProgressRing(visible=False)

        def consultar(e):
            resultado.controls.clear()
            progreso.visible = True
            page.update()
            try:
                ciudad_limpia = seguridad.validar_ciudad(ciudad.value)
                clima = servicios.obtener_clima(ciudad_limpia)
                alertas = obtener_alertas(clima)
                clima["alertas"] = alertas
                base_datos.guardar_consulta(sesion["usuario"], "clima", clima)

                metricas = ft.Row(
                    [
                        ft.Container(ft.Column([ft.Icon(ft.Icons.THERMOSTAT, color=ft.Colors.ORANGE_700),
                                                ft.Text(str(clima["temperatura"]) + " °C", weight=ft.FontWeight.BOLD),
                                                ft.Text("Temperatura")]), padding=12),
                        ft.Container(ft.Column([ft.Icon(ft.Icons.WATER_DROP, color=ft.Colors.BLUE_700),
                                                ft.Text(str(clima["humedad"]) + " %", weight=ft.FontWeight.BOLD),
                                                ft.Text("Humedad")]), padding=12),
                        ft.Container(ft.Column([ft.Icon(ft.Icons.AIR, color=ft.Colors.TEAL_700),
                                                ft.Text(str(clima["viento"]) + " km/h", weight=ft.FontWeight.BOLD),
                                                ft.Text("Viento")]), padding=12),
                        ft.Container(ft.Column([ft.Icon(ft.Icons.WATER, color=ft.Colors.CYAN_700),
                                                ft.Text(str(clima["lluvia"]) + " mm", weight=ft.FontWeight.BOLD),
                                                ft.Text("Lluvia")]), padding=12),
                    ],
                    wrap=True,
                    spacing=12,
                )
                alertas_ui = [ft.Text("✓ Condiciones favorables para operar.", color=ft.Colors.GREEN_700)]
                if alertas:
                    alertas_ui = [
                        ft.Container(
                            ft.Text(alerta),
                            bgcolor=ft.Colors.ORANGE_50,
                            padding=10,
                            border_radius=8,
                        )
                        for alerta in alertas
                    ]
                resultado.controls.append(
                    tarjeta_resultado(
                        f'{clima["ciudad"]}, {clima["pais"]} · {clima["hora_local"]}',
                        ft.Column(
                            [
                                ft.Text(clima["estado"], size=16),
                                metricas,
                                ft.Text("Alertas", weight=ft.FontWeight.BOLD),
                                ft.Column(alertas_ui),
                            ],
                            spacing=10,
                        ),
                    )
                )
            except (ValueError, servicios.ErrorServicio) as error:
                resultado.controls.append(
                    tarjeta_resultado("No se pudo obtener el clima",
                                      ft.Text(mensaje_operacion(error), color=ft.Colors.RED_700))
                )
            except Exception:
                resultado.controls.append(
                    tarjeta_resultado(
                        "No se pudo obtener el clima",
                        ft.Text(mensaje_operacion(), color=ft.Colors.RED_700),
                    )
                )
            finally:
                progreso.visible = False
                page.update()

        ciudad.on_submit = consultar
        return ft.Column(
            [
                ft.Text("Consultar clima", size=24, weight=ft.FontWeight.BOLD),
                ft.Row([ciudad, ft.FilledButton("Consultar", icon=ft.Icons.SEARCH, on_click=consultar)],
                       wrap=True),
                progreso,
                resultado,
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
        )

    def vista_cambio():
        base = ft.TextField(label="Moneda base", value="USD", prefix_icon=ft.Icons.PAYMENTS)
        destino = ft.TextField(label="Moneda destino", value="EUR", prefix_icon=ft.Icons.CURRENCY_EXCHANGE)
        resultado = ft.Column([])

        def consultar(e):
            resultado.controls.clear()
            try:
                moneda_base = seguridad.validar_moneda(base.value)
                moneda_destino = seguridad.validar_moneda(destino.value)
                tasa = servicios.obtener_tipo_cambio(moneda_base, moneda_destino)
                base_datos.guardar_consulta(
                    sesion["usuario"],
                    "tipo_cambio",
                    {"base": moneda_base, "destino": moneda_destino, "tasa": tasa},
                )
                resultado.controls.append(
                    tarjeta_resultado(
                        "Tipo de cambio",
                        ft.Text(f"1 {moneda_base} = {tasa} {moneda_destino}", size=22,
                                weight=ft.FontWeight.BOLD, color=colores["verde"]),
                    )
                )
            except (ValueError, servicios.ErrorServicio) as error:
                resultado.controls.append(
                    tarjeta_resultado(
                        "No se pudo consultar",
                        ft.Text(mensaje_operacion(error), color=ft.Colors.RED_700),
                    )
                )
            except Exception:
                resultado.controls.append(
                    tarjeta_resultado(
                        "No se pudo consultar",
                        ft.Text(mensaje_operacion(), color=ft.Colors.RED_700),
                    )
                )
            page.update()

        base.on_submit = consultar
        destino.on_submit = consultar
        return ft.Column(
            [
                ft.Text("Tipo de cambio", size=24, weight=ft.FontWeight.BOLD),
                ft.Row([base, destino, ft.FilledButton("Consultar", icon=ft.Icons.SEARCH, on_click=consultar)],
                       wrap=True),
                resultado,
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
        )

    def vista_pago():
        monto = ft.TextField(label="Monto", value="100", prefix_icon=ft.Icons.ATTACH_MONEY)
        origen = ft.TextField(label="Moneda del monto", value="EUR", prefix_icon=ft.Icons.PAYMENTS)
        destino = ft.TextField(label="Moneda de pago", value="USD", prefix_icon=ft.Icons.PAYMENTS)
        resultado = ft.Column([])

        def calcular(e):
            resultado.controls.clear()
            try:
                valor = seguridad.validar_monto(monto.value)
                moneda_origen = seguridad.validar_moneda(origen.value)
                moneda_destino = seguridad.validar_moneda(destino.value)
                tasa = servicios.obtener_tipo_cambio(moneda_origen, moneda_destino)
                total = round(valor * tasa, 2)
                base_datos.guardar_consulta(
                    sesion["usuario"],
                    "pago",
                    {"monto": valor, "origen": moneda_origen, "destino": moneda_destino,
                     "tasa": tasa, "total": total},
                )
                resultado.controls.append(
                    tarjeta_resultado(
                        "Pago internacional",
                        ft.Column([
                            ft.Text(f"{valor} {moneda_origen} × {tasa}", size=16),
                            ft.Text(f"Total: {total} {moneda_destino}", size=22,
                                    weight=ft.FontWeight.BOLD, color=colores["verde"]),
                        ]),
                    )
                )
            except (ValueError, servicios.ErrorServicio) as error:
                resultado.controls.append(
                    tarjeta_resultado(
                        "No se pudo calcular",
                        ft.Text(mensaje_operacion(error), color=ft.Colors.RED_700),
                    )
                )
            except Exception:
                resultado.controls.append(
                    tarjeta_resultado(
                        "No se pudo calcular",
                        ft.Text(mensaje_operacion(), color=ft.Colors.RED_700),
                    )
                )
            page.update()

        return ft.Column(
            [
                ft.Text("Calcular pago internacional", size=24, weight=ft.FontWeight.BOLD),
                ft.Row([monto, origen, destino,
                        ft.FilledButton("Calcular", icon=ft.Icons.CALCULATE, on_click=calcular)],
                       wrap=True),
                resultado,
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
        )

    def vista_historial():
        contenido = ft.Column([], spacing=8)

        def cargar(e=None):
            contenido.controls.clear()
            consultas = base_datos.ultimas_consultas(sesion["usuario"])
            if not consultas:
                contenido.controls.append(ft.Text("Aún no hay consultas guardadas.",
                                                  color=colores["gris"]))
            for fecha, tipo, detalle in consultas:
                etiqueta = {
                    "clima": "Clima",
                    "tipo_cambio": "Tipo de cambio",
                    "pago": "Pago",
                }.get(tipo, tipo)
                contenido.controls.append(
                    ft.Container(
                        ft.Column([
                            ft.Row([
                                ft.Icon(ft.Icons.HISTORY, size=20, color=colores["verde"]),
                                ft.Text(etiqueta, weight=ft.FontWeight.BOLD),
                            ]),
                            ft.Text(detalle, selectable=True),
                            ft.Text(fecha, size=12, color=colores["gris"]),
                        ]),
                        padding=14,
                        border_radius=10,
                        bgcolor=ft.Colors.WHITE,
                    )
                )
            page.update()

        cargar()
        return ft.Column(
            [
                ft.Row([
                    ft.Text("Historial de consultas", size=24, weight=ft.FontWeight.BOLD),
                    ft.IconButton(ft.Icons.REFRESH, tooltip="Actualizar", on_click=cargar),
                ]),
                contenido,
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
        )

    def vista_empleados():
        """CRUD de empleados en Oracle (código incorporado desde la carpeta 'prueba')."""
        campos = {
            "id": ft.TextField(label="ID", width=110, prefix_icon=ft.Icons.BADGE),
            "nombre": ft.TextField(label="Nombre", width=240),
            "direccion": ft.TextField(label="Dirección", width=240),
            "telefono": ft.TextField(label="Teléfono", width=180),
            "email": ft.TextField(label="Email", width=240),
            "fecha": ft.TextField(label="Fecha ingreso (AAAA-MM-DD)", width=230),
            "salario": ft.TextField(label="Salario", width=160),
        }
        lista = ft.Column([], spacing=8)

        def con_oracle(operacion):
            """Abre la conexión, ejecuta la operación y la cierra. Devuelve el resultado o None si falló."""
            try:
                import oracledb
                import gestion_empleados
            except ImportError:
                mensaje("Falta instalar oracledb. Ejecute: pip install -r requirements.txt", False)
                return None
            connection = None
            try:
                connection = gestion_empleados.conectar_oracle()
                return operacion(gestion_empleados, connection)
            except ValueError as error:
                mensaje(str(error), False)
            except oracledb.Error:
                mensaje("No se pudo completar la operación en Oracle. Revise la conexión y los datos.", False)
            except Exception:
                mensaje(mensaje_operacion(), False)
            finally:
                if connection is not None:
                    connection.close()
            return None

        def leer_formulario(ge):
            return ge.validar_empleado(*(campos[c].value or "" for c in
                                         ("id", "nombre", "direccion", "telefono", "email", "fecha", "salario")))

        def llenar_formulario(empleado):
            datos = empleado.mostrar_datos()
            campos["id"].value = str(datos["id_empleado"])
            campos["nombre"].value = datos["nombre"]
            campos["direccion"].value = datos["direccion"]
            campos["telefono"].value = datos["telefono"]
            campos["email"].value = datos["email"]
            campos["fecha"].value = str(datos["fecha_ingreso"])
            campos["salario"].value = str(datos["salario"])
            page.update()

        def limpiar(e=None):
            for campo in campos.values():
                campo.value = ""
            page.update()

        def cargar(e=None):
            empleados = con_oracle(lambda ge, con: ge.listar_empleados(con))
            lista.controls.clear()
            if empleados is not None and not empleados:
                lista.controls.append(ft.Text("No hay empleados registrados.", color=colores["gris"]))
            for empleado in empleados or []:
                datos = empleado.mostrar_datos()
                lista.controls.append(
                    ft.Container(
                        ft.Row([
                            ft.Icon(ft.Icons.PERSON, color=colores["verde"]),
                            ft.Column([
                                ft.Text(f'{datos["id_empleado"]} · {datos["nombre"]}', weight=ft.FontWeight.BOLD),
                                ft.Text(f'{datos["email"]} · Ingreso: {datos["fecha_ingreso"]} · '
                                        f'Salario: {datos["salario"]}', size=12, color=colores["gris"]),
                            ], spacing=2, expand=True),
                            ft.IconButton(ft.Icons.EDIT, tooltip="Editar",
                                          on_click=lambda e, emp=empleado: llenar_formulario(emp)),
                        ]),
                        padding=12,
                        border_radius=10,
                        bgcolor=ft.Colors.WHITE,
                    )
                )
            page.update()

        def crear(e):
            def operacion(ge, con):
                ge.insertar_empleado(con, leer_formulario(ge))
                return True
            if con_oracle(operacion):
                mensaje("Empleado guardado en la base de datos.")
                limpiar()
                cargar()

        def actualizar(e):
            def operacion(ge, con):
                return ge.actualizar_empleado(con, leer_formulario(ge))
            resultado = con_oracle(operacion)
            if resultado:
                mensaje("Empleado actualizado.")
                cargar()
            elif resultado is False:
                mensaje("No existe un empleado con ese ID.", False)

        def eliminar_confirmado(id_empleado):
            page.pop_dialog()
            resultado = con_oracle(lambda ge, con: ge.eliminar_empleado(con, id_empleado))
            if resultado:
                mensaje("Empleado eliminado.")
                limpiar()
                cargar()
            elif resultado is False:
                mensaje("No existe un empleado con ese ID.", False)

        def eliminar(e):
            try:
                id_empleado = int((campos["id"].value or "").strip())
            except ValueError:
                mensaje("Ingrese el ID numérico del empleado a eliminar.", False)
                return
            page.show_dialog(ft.AlertDialog(
                modal=True,
                title=ft.Text("Eliminar empleado"),
                content=ft.Text(f"¿Confirma la eliminación del empleado {id_empleado}?"),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog()),
                    ft.FilledButton("Eliminar", on_click=lambda e: eliminar_confirmado(id_empleado),
                                    style=ft.ButtonStyle(bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE)),
                ],
            ))

        return ft.Column(
            [
                ft.Row([
                    ft.Text("Empleados (Oracle)", size=24, weight=ft.FontWeight.BOLD),
                    ft.IconButton(ft.Icons.REFRESH, tooltip="Listar empleados", on_click=cargar),
                ]),
                tarjeta_resultado(
                    "Datos del empleado",
                    ft.Column([
                        ft.Row(list(campos.values()), wrap=True),
                        ft.Row([
                            ft.FilledButton("Crear", icon=ft.Icons.PERSON_ADD, on_click=crear,
                                            style=ft.ButtonStyle(bgcolor=colores["verde"], color=ft.Colors.WHITE)),
                            ft.FilledButton("Actualizar", icon=ft.Icons.SAVE, on_click=actualizar),
                            ft.OutlinedButton("Eliminar", icon=ft.Icons.DELETE, on_click=eliminar),
                            ft.TextButton("Limpiar", on_click=limpiar),
                        ], wrap=True),
                    ]),
                ),
                ft.Text("Empleados registrados", weight=ft.FontWeight.BOLD),
                lista,
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
        )

    def mostrar_aplicacion():
        contenido = ft.Container(expand=True, padding=24, bgcolor=colores["fondo"])

        vistas = {
            "clima": vista_clima,
            "cambio": vista_cambio,
            "pago": vista_pago,
            "historial": vista_historial,
            "empleados": vista_empleados,
        }

        def cambiar_vista(e):
            indice = e.control.selected_index
            claves = ["clima", "cambio", "pago", "historial", "empleados"]
            contenido.content = vistas[claves[indice]]()
            page.update()

        def cerrar_sesion(e):
            sesion["usuario"] = None
            mostrar_login()

        rail = ft.NavigationRail(
            selected_index=0,
            label_type=ft.NavigationRailLabelType.ALL,
            bgcolor=ft.Colors.WHITE,
            leading=ft.Container(
                padding=12,
                content=ft.Column([
                    ft.Icon(ft.Icons.ECO, color=colores["verde"], size=36),
                    ft.Text(sesion["usuario"], size=12, weight=ft.FontWeight.BOLD),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            ),
            destinations=[
                ft.NavigationRailDestination(icon=ft.Icons.WB_SUNNY_OUTLINED,
                                             selected_icon=ft.Icons.WB_SUNNY,
                                             label="Clima"),
                ft.NavigationRailDestination(icon=ft.Icons.CURRENCY_EXCHANGE_OUTLINED,
                                             selected_icon=ft.Icons.CURRENCY_EXCHANGE,
                                             label="Cambio"),
                ft.NavigationRailDestination(icon=ft.Icons.CALCULATE_OUTLINED,
                                             selected_icon=ft.Icons.CALCULATE,
                                             label="Pago"),
                ft.NavigationRailDestination(icon=ft.Icons.HISTORY_OUTLINED,
                                             selected_icon=ft.Icons.HISTORY,
                                             label="Historial"),
                ft.NavigationRailDestination(icon=ft.Icons.GROUPS_OUTLINED,
                                             selected_icon=ft.Icons.GROUPS,
                                             label="Empleados"),
            ],
            trailing=ft.Container(
                ft.IconButton(ft.Icons.LOGOUT, tooltip="Cerrar sesión", on_click=cerrar_sesion),
                padding=12,
            ),
            on_change=cambiar_vista,
            expand=True,
        )

        contenido.content = vista_clima()
        page.clean()
        page.add(ft.Row([rail, contenido], expand=True, spacing=0))
        page.update()

    mostrar_login()


def launch_gui():
    import flet as ft
    ft.run(main_gui)


if __name__ == "__main__":
    if "--console" in sys.argv:
        main()
    else:
        try:
            launch_gui()
        except ImportError:
            print("Flet no está instalado. Ejecute: pip install -r requirements.txt")
