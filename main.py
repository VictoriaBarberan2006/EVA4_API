"""EcoTech Solutions - consulta de clima y tipo de cambio (Unidad 3, ES3)."""
import getpass
import logging
import re
import sys
from decimal import Decimal

import auth
import config
import negocio
import seguridad
from api_clients import ClienteClima, ClienteMoneda, ServicioExternoError
from db import Repositorio, UsuarioExistenteError

log = logging.getLogger("ecotech")


class _OcultarClaves(logging.Filter):
    """Última barrera: si una clave llegara a un mensaje de log, se reemplaza por ***."""

    _patron = re.compile(r"(?i)(key|apikey)=[^&\s]+")

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = self._patron.sub(r"\1=***", record.getMessage())
        record.args = ()
        return True


def configurar_logging() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(config.LOG_PATH, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    handler.addFilter(_OcultarClaves())
    logging.basicConfig(level=logging.INFO, handlers=[handler])
    # urllib3 registra la URL completa (con la clave) al reintentar: se silencia.
    logging.getLogger("urllib3").setLevel(logging.ERROR)


def pedir(texto: str, validador):
    """Pide un dato hasta que sea válido; Enter vacío cancela y devuelve None."""
    while True:
        entrada = input(f"{texto} (Enter para cancelar): ")
        if not entrada.strip():
            return None
        try:
            return validador(entrada)
        except seguridad.ValidacionError as exc:
            print(f"  [X] {exc}")


# --- Autenticación ---------------------------------------------------------

def crear_cuenta(repo: Repositorio) -> str | None:
    usuario = pedir("Nuevo usuario", seguridad.validar_usuario)
    if usuario is None:
        return None
    for _ in range(3):
        password = getpass.getpass("Contraseña: ")
        try:
            seguridad.validar_password_nueva(password)
        except seguridad.ValidacionError as exc:
            print(f"  [X] {exc}")
            continue
        if getpass.getpass("Repita la contraseña: ") != password:
            print("  [X] Las contraseñas no coinciden.")
            continue
        try:
            auth.registrar_usuario(repo, usuario, password)
        except UsuarioExistenteError as exc:
            print(f"  [X] {exc}")
            return None
        print("  [OK] Usuario creado.")
        return usuario
    return None


def iniciar_sesion(repo: Repositorio) -> str | None:
    if not repo.hay_usuarios():
        print("Primer uso: cree la cuenta del administrador.")
        usuario = crear_cuenta(repo)
        if usuario is None:
            return None
        log.info("Primer usuario creado: %s", usuario)
        return usuario

    for intento in range(1, config.MAX_INTENTOS_LOGIN + 1):
        usuario = input("Usuario: ").strip()
        password = getpass.getpass("Contraseña: ")
        if auth.verificar_credenciales(repo, usuario, password):
            log.info("Inicio de sesión correcto: %s", usuario)
            return usuario
        log.warning("Inicio de sesión fallido (intento %s)", intento)
        print("  [X] Credenciales inválidas.")
    print("Demasiados intentos fallidos. Cerrando.")
    return None


# --- Funcionalidades -------------------------------------------------------

def consultar_clima(repo: Repositorio, usuario: str) -> None:
    ciudad = pedir("Ciudad del proyecto", seguridad.validar_ciudad)
    if ciudad is None:
        return
    clima = ClienteClima().clima_actual(ciudad)
    print(f"\n  {clima['ciudad']}, {clima['region']}, {clima['pais']}  ({clima['hora_local']})")
    print(f"  Estado:      {clima['estado']}")
    print(f"  Temperatura: {clima['temperatura_c']} °C (sensación {clima['sensacion_c']} °C)")
    print(f"  Humedad:     {clima['humedad']:.0f} %")
    print(f"  Viento:      {clima['viento_kph']} km/h | Precipitación: {clima['precipitacion_mm']} mm")
    alertas = negocio.evaluar_condiciones(clima)
    print("  Condiciones favorables para operar." if not alertas else "  Alertas:")
    for alerta in alertas:
        print(f"   - {alerta}")
    repo.registrar_consulta(usuario, "clima", {**clima, "alertas": alertas})


def consultar_tipo_cambio(repo: Repositorio, usuario: str) -> None:
    base = pedir("Moneda base (ej.: USD)", seguridad.validar_moneda)
    if base is None:
        return
    destino = pedir("Moneda destino (ej.: CLP)", seguridad.validar_moneda)
    if destino is None:
        return
    tasa = ClienteMoneda().tipos_de_cambio(base, [destino])[destino]
    print(f"\n  1 {base} = {tasa} {destino}")
    repo.registrar_consulta(usuario, "tipo_cambio", {"base": base, "destino": destino, "tasa": tasa})


def calcular_pago(repo: Repositorio, usuario: str) -> None:
    monto = pedir("Monto a pagar", seguridad.validar_monto)
    if monto is None:
        return
    origen = pedir("Moneda del monto (ej.: CLP)", seguridad.validar_moneda)
    if origen is None:
        return
    destino = pedir("Moneda de pago en el país del proyecto (ej.: USD)", seguridad.validar_moneda)
    if destino is None:
        return
    tasa = ClienteMoneda().tipos_de_cambio(origen, [destino])[destino]
    total = negocio.calcular_pago(monto, tasa)
    print(f"\n  {monto} {origen} x {tasa} = {total} {destino}")
    repo.registrar_consulta(
        usuario,
        "pago",
        {"monto": monto, "origen": origen, "destino": destino, "tasa": tasa, "total": total},
    )


def ver_historial(repo: Repositorio, usuario: str) -> None:
    consultas = repo.ultimas_consultas(usuario)
    if not consultas:
        print("\n  Aún no hay consultas guardadas.")
    for c in consultas:
        print(f"  {c['fecha']}  [{c['tipo']}]  {c['detalle']}")


def nuevo_usuario(repo: Repositorio, usuario: str) -> None:
    crear_cuenta(repo)


OPCIONES = {
    "1": ("Consultar clima de un proyecto", consultar_clima),
    "2": ("Consultar tipo de cambio", consultar_tipo_cambio),
    "3": ("Calcular pago internacional", calcular_pago),
    "4": ("Ver historial de consultas", ver_historial),
    "5": ("Crear usuario", nuevo_usuario),
}


def menu(repo: Repositorio, usuario: str) -> None:
    while True:
        print(f"\n=== EcoTech Solutions | sesión: {usuario} ===")
        for clave, (texto, _) in OPCIONES.items():
            print(f"{clave}. {texto}")
        print("0. Salir")
        opcion = input("Opción: ").strip()
        if opcion == "0":
            return
        if opcion not in OPCIONES:
            print("  [X] Opción inválida.")
            continue
        try:
            OPCIONES[opcion][1](repo, usuario)
        except ServicioExternoError as exc:
            print(f"  [X] {exc}")
        except config.ConfigError as exc:
            print(f"  [X] {exc}")
        except Exception as exc:  # El menú nunca debe caerse; al log va solo el tipo (sin traceback).
            log.error("Error inesperado en la opción %s: %s", opcion, type(exc).__name__)
            print("  [X] Ocurrió un error inesperado. Intente nuevamente.")


def main() -> int:
    # Consolas Windows (cp1252/cp850): nunca fallar por un carácter no imprimible.
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")
    configurar_logging()
    repo = Repositorio()
    try:
        usuario = iniciar_sesion(repo)
        if usuario is None:
            return 1
        menu(repo, usuario)
    except (KeyboardInterrupt, EOFError):
        print("\nSesión finalizada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
