"""Definición de las entidades de la gestión de empleados (Oracle).

Cada entidad describe sus campos, cómo validarlos y qué funciones del repositorio usa.
La consola (gestion_empleados.py) y la interfaz Flet (vistas_gestion.py) leen esta misma
definición, así las reglas de validación no se repiten en cada pantalla.

Las funciones validar_* reciben texto (lo que escribe el usuario) y devuelven el objeto del
modelo, o lanzan ValueError con un mensaje que se puede mostrar al usuario.
"""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import seguridad
from departamento_repo import (
    actualizar_departamento, eliminar_departamento, insertar_departamento,
    listar_departamentos, obtener_departamento,
)
from empleado_repo import (
    actualizar_empleado, eliminar_empleado, insertar_empleado, listar_empleados, obtener_empleado,
)
from models.departamento import Departamento
from models.empleado import Empleado
from models.proyecto import Proyecto
from models.registro_tiempo import RegistroTiempo
from models.rol import Rol
from models.usuario import Usuario
from proyecto_repo import (
    actualizar_proyecto, eliminar_proyecto, insertar_proyecto, listar_proyectos, obtener_proyecto,
)
from registro_tiempo_repo import (
    actualizar_registro_tiempo, eliminar_registro_tiempo, insertar_registro_tiempo,
    listar_registros_tiempo, obtener_registro_tiempo,
)
from rol_repo import actualizar_rol, eliminar_rol, insertar_rol, listar_roles, obtener_rol
from usuario_repo import (
    actualizar_usuario, eliminar_usuario, insertar_usuario, listar_usuarios, obtener_usuario,
)


# ---------- Conversión de texto ----------

def texto(valor, etiqueta, obligatorio=True, maximo=100):
    limpio = " ".join(str(valor or "").split())
    if obligatorio and not limpio:
        raise ValueError(f"El campo {etiqueta} es obligatorio.")
    if len(limpio) > maximo:
        raise ValueError(f"El campo {etiqueta} admite como máximo {maximo} caracteres.")
    return limpio


def entero_positivo(valor, etiqueta):
    try:
        numero = int(str(valor).strip())
    except ValueError:
        raise ValueError(f"{etiqueta} debe ser un número entero.") from None
    if numero <= 0:
        raise ValueError(f"{etiqueta} debe ser positivo.")
    return numero


def lista_ids(valor, etiqueta):
    """Convierte '1, 2 3' en [1, 2, 3] sin repetidos."""
    ids = []
    for parte in str(valor or "").replace(",", " ").split():
        numero = entero_positivo(parte, f"Cada ID de {etiqueta}")
        if numero not in ids:
            ids.append(numero)
    return ids


def fecha_iso(valor, etiqueta):
    try:
        return date.fromisoformat(str(valor).strip()[:10]).isoformat()
    except ValueError:
        raise ValueError(f"{etiqueta} inválida: use el formato AAAA-MM-DD.") from None


def decimal_positivo(valor, etiqueta, maximo=None):
    try:
        numero = Decimal(str(valor).strip().replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"{etiqueta} inválido: ingrese un número.") from None
    if not numero.is_finite() or numero < 0 or (maximo is not None and numero > maximo):
        limite = f" y no mayor a {maximo}" if maximo is not None else ""
        raise ValueError(f"{etiqueta} debe ser un número positivo{limite}.")
    return numero


def si_no(valor):
    return str(valor).strip().lower() in ("s", "si", "sí", "1", "true")


def buscar_empleados(connection, ids):
    """Carga los empleados indicados; avisa si alguno no existe."""
    empleados = []
    for id_empleado in ids:
        empleado = obtener_empleado(connection, id_empleado)
        if empleado is None:
            raise ValueError(f"No existe un empleado con ID {id_empleado}.")
        empleados.append(empleado)
    return empleados


def ids_de(objetos, getter):
    return ", ".join(str(getter(obj)) for obj in objetos)


# ---------- Validaciones por entidad ----------

def validar_empleado(id_empleado, nombre, direccion, telefono, email, fecha_ingreso, salario):
    """Construye un Empleado a partir de texto. Lanza ValueError si algo falla."""
    id_empleado = entero_positivo(id_empleado, "El ID del empleado")
    nombre = texto(nombre, "Nombre")
    direccion = texto(direccion, "Dirección", maximo=200)
    telefono = texto(telefono, "Teléfono", maximo=30)
    email = texto(email, "Email", maximo=120)
    if "@" not in email:
        raise ValueError("Email inválido.")
    fecha = fecha_iso(fecha_ingreso, "Fecha de ingreso")
    salario = decimal_positivo(salario, "Salario")
    return Empleado(nombre, direccion, telefono, email, id_empleado, fecha, salario)


def validar_departamento(connection, id_departamento, nombre, ids_empleados):
    departamento = Departamento(entero_positivo(id_departamento, "El ID del departamento"),
                                texto(nombre, "Nombre"))
    for empleado in buscar_empleados(connection, lista_ids(ids_empleados, "empleado")):
        departamento.asignar_empleado(empleado)
    return departamento


def validar_proyecto(connection, id_proyecto, nombre, descripcion, ids_empleados):
    proyecto = Proyecto(entero_positivo(id_proyecto, "El ID del proyecto"), texto(nombre, "Nombre"),
                        texto(descripcion, "Descripción", obligatorio=False, maximo=500))
    for empleado in buscar_empleados(connection, lista_ids(ids_empleados, "empleado")):
        proyecto.asignar_empleado(empleado)
    return proyecto


def validar_registro(connection, id_registro, id_empleado, fecha, horas, descripcion):
    """id_registro puede venir vacío al crear: Oracle lo genera."""
    id_registro = entero_positivo(id_registro, "El ID del registro") if str(id_registro or "").strip() else None
    id_empleado = entero_positivo(id_empleado, "El ID del empleado")
    buscar_empleados(connection, [id_empleado])
    horas = decimal_positivo(horas, "Horas", maximo=24)
    if horas == 0:
        raise ValueError("Horas debe ser mayor que 0.")
    registro = RegistroTiempo(fecha_iso(fecha, "Fecha"), float(horas),
                              texto(descripcion, "Descripción", maximo=500), id_registro, id_empleado)
    if not registro.validar():
        raise ValueError("El registro de tiempo no es válido.")
    return registro


def validar_rol(id_rol, nombre, permisos):
    rol = Rol(entero_positivo(id_rol, "El ID del rol"), texto(nombre, "Nombre", maximo=50))
    for permiso in str(permisos or "").split(","):
        permiso = texto(permiso, "Permiso", obligatorio=False)
        if permiso:
            rol.conceder_permiso(permiso.lower())
    return rol


def validar_usuario(connection, id_usuario, nombre_usuario, email, contrasena, id_empleado, ids_roles,
                    activo, anterior=None):
    """La contraseña se guarda como hash. Al actualizar, vacía = mantener la anterior."""
    nombre_usuario = seguridad.validar_usuario(nombre_usuario or "")
    email = texto(email, "Email", maximo=120)
    if "@" not in email:
        raise ValueError("Email inválido.")
    if contrasena:
        hash_contrasena = seguridad.crear_hash(seguridad.validar_password(contrasena))
    elif anterior is not None:
        hash_contrasena = anterior.get_contrasena()
    else:
        raise ValueError("La contraseña es obligatoria al crear un usuario.")

    empleado = None
    if str(id_empleado or "").strip():
        empleado = buscar_empleados(connection, [entero_positivo(id_empleado, "El ID del empleado")])[0]

    usuario = Usuario(entero_positivo(id_usuario, "El ID del usuario"), nombre_usuario, email,
                      hash_contrasena, empleado, si_no(activo))
    for id_rol in lista_ids(ids_roles, "rol"):
        rol = obtener_rol(connection, id_rol)
        if rol is None:
            raise ValueError(f"No existe un rol con ID {id_rol}.")
        usuario.agregar_rol(rol)
    return usuario


# ---------- Conversión a formulario y resumen ----------

def _empleado_formulario(e):
    d = e.mostrar_datos()
    return {"id": d["id_empleado"], "nombre": d["nombre"], "direccion": d["direccion"],
            "telefono": d["telefono"], "email": d["email"], "fecha": d["fecha_ingreso"],
            "salario": d["salario"]}


def _empleado_resumen(e):
    d = e.mostrar_datos()
    return (f'{d["id_empleado"]} · {d["nombre"]}',
            f'{d["email"]} · Ingreso: {d["fecha_ingreso"]} · Salario: {d["salario"]}')


def _registro_formulario(r):
    return {"id": r.get_id_registro(), "id_empleado": r.get_id_empleado(),
            "fecha": str(r.get_fecha())[:10], "horas": r.get_horas(), "descripcion": r.get_descripcion()}


def _usuario_formulario(u):
    empleado = u.get_empleado()
    return {"id": u.get_id_usuario(), "nombre_usuario": u.get_nombre_usuario(),
            "email": u.get_email_usuario(), "contrasena": "",
            "id_empleado": empleado.get_id_empleado() if empleado else "",
            "roles": ids_de(u.listar_roles(), Rol.get_id_rol), "activo": "s" if u.esta_activo() else "n"}


def _usuario_resumen(u):
    empleado = u.get_empleado()
    roles = ", ".join(rol.get_nombre() for rol in u.listar_roles()) or "sin roles"
    return (f'{u.get_id_usuario()} · {u.get_nombre_usuario()}' + ("" if u.esta_activo() else " (inactivo)"),
            f'{u.get_email_usuario()} · Empleado: {empleado.get_nombre() if empleado else "—"} · Roles: {roles}')


# Campo: (clave, etiqueta, tipo). Tipos: texto, password, si_no, opcional.
# El primer campo siempre es el ID.
ENTIDADES = {
    "empleados": {
        "titulo": "Empleados", "singular": "empleado", "icono": "PERSON",
        "campos": [("id", "ID", "texto"), ("nombre", "Nombre", "texto"),
                   ("direccion", "Dirección", "texto"), ("telefono", "Teléfono", "texto"),
                   ("email", "Email", "texto"), ("fecha", "Fecha ingreso (AAAA-MM-DD)", "texto"),
                   ("salario", "Salario", "texto")],
        "construir": lambda con, v, anterior: validar_empleado(
            v["id"], v["nombre"], v["direccion"], v["telefono"], v["email"], v["fecha"], v["salario"]),
        "listar": listar_empleados, "obtener": obtener_empleado, "insertar": insertar_empleado,
        "actualizar": actualizar_empleado, "eliminar": eliminar_empleado,
        "formulario": _empleado_formulario, "resumen": _empleado_resumen,
    },
    "departamentos": {
        "titulo": "Departamentos", "singular": "departamento", "icono": "APARTMENT",
        "campos": [("id", "ID", "texto"), ("nombre", "Nombre", "texto"),
                   ("empleados", "IDs de empleados (ej.: 1, 2)", "opcional")],
        "construir": lambda con, v, anterior: validar_departamento(con, v["id"], v["nombre"], v["empleados"]),
        "listar": listar_departamentos, "obtener": obtener_departamento, "insertar": insertar_departamento,
        "actualizar": actualizar_departamento, "eliminar": eliminar_departamento,
        "formulario": lambda d: {"id": d.get_id_departamento(), "nombre": d.get_nombre(),
                                 "empleados": ids_de(d.listar_empleados(), Empleado.get_id_empleado)},
        "resumen": lambda d: (f"{d.get_id_departamento()} · {d.get_nombre()}",
                              "Empleados: " + (", ".join(e.get_nombre() for e in d.listar_empleados()) or "—")),
    },
    "proyectos": {
        "titulo": "Proyectos", "singular": "proyecto", "icono": "WORK",
        "campos": [("id", "ID", "texto"), ("nombre", "Nombre", "texto"),
                   ("descripcion", "Descripción", "opcional"),
                   ("empleados", "IDs de empleados (ej.: 1, 2)", "opcional")],
        "construir": lambda con, v, anterior: validar_proyecto(
            con, v["id"], v["nombre"], v["descripcion"], v["empleados"]),
        "listar": listar_proyectos, "obtener": obtener_proyecto, "insertar": insertar_proyecto,
        "actualizar": actualizar_proyecto, "eliminar": eliminar_proyecto,
        "formulario": lambda p: {"id": p.get_id_proyecto(), "nombre": p.get_nombre(),
                                 "descripcion": p.mostrar_datos()["descripcion"] or "",
                                 "empleados": ids_de(p.listar_empleados(), Empleado.get_id_empleado)},
        "resumen": lambda p: (f"{p.get_id_proyecto()} · {p.get_nombre()}",
                              (p.mostrar_datos()["descripcion"] or "Sin descripción") + " · Empleados: "
                              + (", ".join(e.get_nombre() for e in p.listar_empleados()) or "—")),
    },
    "registros": {
        "titulo": "Registros de tiempo", "singular": "registro", "icono": "SCHEDULE",
        "id_automatico": True,
        "campos": [("id", "ID (automático al crear)", "texto"), ("id_empleado", "ID del empleado", "texto"),
                   ("fecha", "Fecha (AAAA-MM-DD)", "texto"), ("horas", "Horas", "texto"),
                   ("descripcion", "Descripción", "texto")],
        "construir": lambda con, v, anterior: validar_registro(
            con, v["id"], v["id_empleado"], v["fecha"], v["horas"], v["descripcion"]),
        "listar": listar_registros_tiempo, "obtener": obtener_registro_tiempo,
        "insertar": lambda con, r: insertar_registro_tiempo(con, r, r.get_id_empleado()),
        "actualizar": lambda con, r: actualizar_registro_tiempo(con, r, r.get_id_empleado()),
        "eliminar": eliminar_registro_tiempo,
        "formulario": _registro_formulario,
        "resumen": lambda r: (f"{r.get_id_registro()} · Empleado {r.get_id_empleado()} · {r.get_horas()} h",
                              f"{str(r.get_fecha())[:10]} · {r.get_descripcion()}"),
    },
    "roles": {
        "titulo": "Roles", "singular": "rol", "icono": "ADMIN_PANEL_SETTINGS",
        "campos": [("id", "ID", "texto"), ("nombre", "Nombre", "texto"),
                   ("permisos", "Permisos (separados por coma)", "opcional")],
        "construir": lambda con, v, anterior: validar_rol(v["id"], v["nombre"], v["permisos"]),
        "listar": listar_roles, "obtener": obtener_rol, "insertar": insertar_rol,
        "actualizar": actualizar_rol, "eliminar": eliminar_rol,
        "formulario": lambda r: {"id": r.get_id_rol(), "nombre": r.get_nombre(),
                                 "permisos": ", ".join(r.listar_permisos())},
        "resumen": lambda r: (f"{r.get_id_rol()} · {r.get_nombre()}",
                              "Permisos: " + (", ".join(r.listar_permisos()) or "—")),
    },
    "usuarios": {
        "titulo": "Usuarios", "singular": "usuario", "icono": "MANAGE_ACCOUNTS",
        "campos": [("id", "ID", "texto"), ("nombre_usuario", "Nombre de usuario", "texto"),
                   ("email", "Email", "texto"),
                   ("contrasena", "Contraseña (vacía = mantener)", "password"),
                   ("id_empleado", "ID del empleado (opcional)", "opcional"),
                   ("roles", "IDs de roles (ej.: 1, 2)", "opcional"), ("activo", "Activo", "si_no")],
        "construir": lambda con, v, anterior: validar_usuario(
            con, v["id"], v["nombre_usuario"], v["email"], v["contrasena"], v["id_empleado"],
            v["roles"], v["activo"], anterior),
        "listar": listar_usuarios, "obtener": obtener_usuario, "insertar": insertar_usuario,
        "actualizar": actualizar_usuario, "eliminar": eliminar_usuario,
        "formulario": _usuario_formulario, "resumen": _usuario_resumen,
    },
}


def a_texto(valor):
    """Convierte un valor del modelo al texto que se muestra en un formulario."""
    if valor is None:
        return ""
    if isinstance(valor, (date, datetime)):
        return valor.strftime("%Y-%m-%d")
    return str(valor)
