# EcoTech Solutions – Integración de clima y tipo de cambio (TI3021 · ES3)

Script en Python (consola) que consume **WeatherAPI** (clima) y **FreeCurrencyAPI** (tipo de cambio),
con autenticación local, validación de entradas, manejo de errores y persistencia en SQLite.

Para la Unidad 4, la aplicación existente se integra en una interfaz gráfica Flet sin
añadir funciones fuera del alcance previo.

## Puesta en marcha (Windows / PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # luego edite .env con sus claves reales
python main.py
```

La aplicación inicia una interfaz gráfica con Flet. Para usar el menú de consola:

```powershell
python main.py --console
```

> **Limitación de FreeCurrencyAPI (plan gratuito):** solo admite 33 monedas (USD, EUR, GBP, BRL, MXN,
> JPY, etc.). **CLP no está soportada**; el programa lo informa con un mensaje claro.

## Gestión de empleados (Oracle)

CRUD completo (crear, listar, actualizar y eliminar) con Oracle Database para **empleados,
departamentos, proyectos, registros de tiempo, roles y usuarios**. Configure en `.env` las variables
`ORACLE_USER`, `ORACLE_PASSWORD` y `ORACLE_DSN` (ver `.env.example`). Se usa desde la sección
**Gestión** de la interfaz Flet (una pestaña por entidad), desde la opción 6 de
`python main.py --console`, o directamente:

```powershell
python gestion_empleados.py
```

Antes del primer uso cree las tablas (`EMPLEADOS`, `DEPARTAMENTOS`, `PROYECTOS`, `REGISTROS_TIEMPO`,
`ROLES`, `USUARIOS` y sus tablas intermedias) definidas en `sql/esquema_oracle.sql`.
Las que ya existen se omiten:

```powershell
python db.py --crear-tablas
```

Notas de uso:

- Los empleados de un departamento o proyecto y los roles de un usuario se indican por ID,
  separados por coma (ej.: `1, 2`). Se verifica que existan antes de guardar.
- El ID de los registros de tiempo lo genera Oracle al crearlos.
- Las contraseñas de los usuarios se guardan como hash PBKDF2 con sal (igual que el inicio de
  sesión). Al actualizar un usuario, dejar la contraseña vacía mantiene la anterior.
- Al eliminar un empleado se eliminan también sus registros de tiempo y asignaciones; sus
  usuarios quedan sin empleado asociado.
- `Administrador` y `Persona` no tienen tabla propia: se guardan como empleados.

Claves gratuitas: <https://www.weatherapi.com/> y <https://freecurrencyapi.com/>.

Primer uso: el programa pide crear la cuenta del administrador (la contraseña se guarda solo como
hash PBKDF2 con sal). Después, cada ejecución exige iniciar sesión.

## Estructura

| Archivo | Qué hace |
|---|---|
| `main.py` | Menú, inicio de sesión y las 4 funcionalidades |
| `servicios.py` | Consulta WeatherAPI y FreeCurrencyAPI con `requests` y controla los errores |
| `seguridad.py` | Hash de contraseñas y validación de lo que escribe el usuario |
| `base_datos.py` | SQLite: usuarios e historial de consultas |
| `gestion_empleados.py` | Menú de consola con el CRUD de todas las entidades Oracle |
| `entidades.py` | Campos, validaciones y operaciones de cada entidad (lo usan la consola y Flet) |
| `vistas_gestion.py` | Sección Gestión de la interfaz Flet (una pestaña con CRUD por entidad) |
| `db.py` | Conexión a Oracle Database (lee `ORACLE_*` desde `.env`) y creación de tablas |
| `sql/esquema_oracle.sql` | Tablas Oracle de la gestión de empleados |
| `*_repo.py` | Repositorios Oracle: empleados, administradores, departamentos, proyectos, registros de tiempo, roles y usuarios |
| `models/` | Clases del dominio: Persona, Empleado, Administrador, Departamento, Proyecto, RegistroTiempo, Rol, Usuario |
| `tests/` | Pruebas unitarias (no usan Internet ni Oracle) |
| `DOCUMENTACION_IA.md` | Paso 4: revisión crítica del código asistido por IA |
| `INFORME_TECNICO.md` | Consolidación técnica, trazabilidad y modelos |
| `evidencias_ia/` | Prompts, respuestas y decisiones técnicas de IA |

## Pruebas

```powershell
python -m unittest discover -s tests -t . -v
```

## Datos sensibles

- Claves de API: solo en `.env` (ignorado por git; `.env.example` es la plantilla).
- Contraseñas: nunca en texto plano; solo hash con sal en `data/ecotech.db` (ignorado por git).
- Mensajes de error: no muestran claves, URLs ni detalles internos.
