"""Interfaz Flet de la gestión de empleados (Oracle): una pestaña con CRUD por cada entidad.

Las reglas de validación y las operaciones vienen de entidades.ENTIDADES; aquí solo se
construyen los controles visuales.
"""
import flet as ft


def vista_gestion(page, mensaje, tarjeta_resultado, colores):
    """Devuelve el control de la sección Gestión. 'mensaje(texto, correcto)' muestra un aviso."""
    try:
        import oracledb
        from db import conectar_oracle
        from entidades import ENTIDADES, a_texto
    except ImportError:
        return ft.Text("Falta instalar oracledb. Ejecute: pip install -r requirements.txt",
                       color=ft.Colors.RED_700)

    def con_oracle(operacion):
        """Abre la conexión, ejecuta la operación y la cierra. Devuelve el resultado o None si falló."""
        connection = None
        try:
            connection = conectar_oracle()
            return operacion(connection)
        except ValueError as error:
            mensaje(str(error), False)
        except oracledb.IntegrityError:
            mensaje("Oracle rechazó la operación: el ID ya existe o hay datos relacionados.", False)
        except oracledb.Error:
            mensaje("No se pudo completar la operación en Oracle. Revise la conexión y los datos.", False)
        except Exception:
            mensaje("Ocurrió un error inesperado. Intente nuevamente.", False)
        finally:
            if connection is not None:
                connection.close()
        return None

    def vista_entidad(entidad):
        singular = entidad["singular"]
        controles = {}
        for clave, etiqueta, tipo in entidad["campos"]:
            if tipo == "si_no":
                controles[clave] = ft.Checkbox(label=etiqueta, value=True)
            else:
                controles[clave] = ft.TextField(
                    label=etiqueta,
                    width=130 if clave == "id" else 250,
                    password=tipo == "password",
                    can_reveal_password=tipo == "password",
                )
        lista = ft.Column([], spacing=8)

        def leer():
            return {clave: ("s" if control.value else "n") if isinstance(control, ft.Checkbox)
                    else (control.value or "") for clave, control in controles.items()}

        def llenar(objeto):
            for clave, valor in entidad["formulario"](objeto).items():
                control = controles[clave]
                control.value = (valor == "s") if isinstance(control, ft.Checkbox) else a_texto(valor)
            page.update()

        def limpiar(e=None):
            for control in controles.values():
                control.value = True if isinstance(control, ft.Checkbox) else ""
            page.update()

        def id_formulario():
            try:
                return int((controles["id"].value or "").strip())
            except ValueError:
                mensaje(f"Ingrese el ID numérico del {singular}.", False)
                return None

        def cargar(e=None):
            objetos = con_oracle(entidad["listar"])
            lista.controls.clear()
            if objetos is not None and not objetos:
                lista.controls.append(ft.Text(f"No hay {entidad['titulo'].lower()} registrados.",
                                              color=colores["gris"]))
            for objeto in objetos or []:
                titulo, detalle = entidad["resumen"](objeto)
                lista.controls.append(
                    ft.Container(
                        ft.Row([
                            ft.Icon(getattr(ft.Icons, entidad["icono"]), color=colores["verde"]),
                            ft.Column([
                                ft.Text(titulo, weight=ft.FontWeight.BOLD),
                                ft.Text(detalle, size=12, color=colores["gris"]),
                            ], spacing=2, expand=True),
                            ft.IconButton(ft.Icons.EDIT, tooltip="Editar",
                                          on_click=lambda e, obj=objeto: llenar(obj)),
                        ]),
                        padding=12,
                        border_radius=10,
                        bgcolor=ft.Colors.WHITE,
                    )
                )
            page.update()

        def crear(e):
            def operacion(connection):
                valores = leer()
                if entidad.get("id_automatico"):
                    valores["id"] = ""
                entidad["insertar"](connection, entidad["construir"](connection, valores, None))
                return True
            if con_oracle(operacion):
                mensaje(f"{singular.capitalize()} guardado en la base de datos.")
                limpiar()
                cargar()

        def actualizar(e):
            id_objeto = id_formulario()
            if id_objeto is None:
                return

            def operacion(connection):
                anterior = entidad["obtener"](connection, id_objeto)
                if anterior is None:
                    return False
                return entidad["actualizar"](connection, entidad["construir"](connection, leer(), anterior))
            resultado = con_oracle(operacion)
            if resultado:
                mensaje(f"{singular.capitalize()} actualizado.")
                cargar()
            elif resultado is False:
                mensaje(f"No existe un {singular} con ese ID.", False)

        def eliminar_confirmado(id_objeto):
            page.pop_dialog()
            resultado = con_oracle(lambda connection: entidad["eliminar"](connection, id_objeto))
            if resultado:
                mensaje(f"{singular.capitalize()} eliminado.")
                limpiar()
                cargar()
            elif resultado is False:
                mensaje(f"No existe un {singular} con ese ID.", False)

        def eliminar(e):
            id_objeto = id_formulario()
            if id_objeto is None:
                return
            page.show_dialog(ft.AlertDialog(
                modal=True,
                title=ft.Text(f"Eliminar {singular}"),
                content=ft.Text(f"¿Confirma la eliminación del {singular} {id_objeto}?"),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda e: page.pop_dialog()),
                    ft.FilledButton("Eliminar", on_click=lambda e: eliminar_confirmado(id_objeto),
                                    style=ft.ButtonStyle(bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE)),
                ],
            ))

        cargar()
        return ft.Column(
            [
                tarjeta_resultado(
                    f"Datos del {singular}",
                    ft.Column([
                        ft.Row(list(controles.values()), wrap=True),
                        ft.Row([
                            ft.FilledButton("Crear", icon=ft.Icons.ADD, on_click=crear,
                                            style=ft.ButtonStyle(bgcolor=colores["verde"], color=ft.Colors.WHITE)),
                            ft.FilledButton("Actualizar", icon=ft.Icons.SAVE, on_click=actualizar),
                            ft.OutlinedButton("Eliminar", icon=ft.Icons.DELETE, on_click=eliminar),
                            ft.TextButton("Limpiar", on_click=limpiar),
                            ft.IconButton(ft.Icons.REFRESH, tooltip="Recargar lista", on_click=cargar),
                        ], wrap=True),
                    ]),
                ),
                ft.Text(f"{entidad['titulo']} registrados", weight=ft.FontWeight.BOLD),
                lista,
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

    entidades = list(ENTIDADES.values())
    cuerpo = ft.Container(expand=True)

    def cambiar_pestana(e):
        cuerpo.content = vista_entidad(entidades[e.control.selected_index])
        page.update()

    cuerpo.content = vista_entidad(entidades[0])
    return ft.Column(
        [
            ft.Text("Gestión de empleados (Oracle)", size=24, weight=ft.FontWeight.BOLD),
            ft.Tabs(
                length=len(entidades),
                selected_index=0,
                on_change=cambiar_pestana,
                content=ft.TabBar(
                    tabs=[ft.Tab(label=entidad["titulo"], icon=getattr(ft.Icons, entidad["icono"]))
                          for entidad in entidades],
                ),
            ),
            cuerpo,
        ],
        spacing=12,
        expand=True,
    )
