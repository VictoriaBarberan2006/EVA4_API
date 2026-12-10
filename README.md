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
| `tests/` | Pruebas unitarias (no usan Internet) |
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
