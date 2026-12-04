# EcoTech Solutions – Integración de clima y tipo de cambio (TI3021 · ES3)

Script en Python (consola) que consume **WeatherAPI** (clima) y **FreeCurrencyAPI** (tipo de cambio),
con autenticación local, validación de entradas, manejo de errores y persistencia en SQLite.

## Puesta en marcha (Windows / PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # luego edite .env con sus claves reales
python main.py
```

> **Limitación de FreeCurrencyAPI (plan gratuito):** solo admite 33 monedas (USD, EUR, GBP, BRL, MXN,
> JPY, etc.). **CLP no está soportada**; el programa lo informa con un mensaje claro.

Claves gratuitas: <https://www.weatherapi.com/> y <https://freecurrencyapi.com/>.

Primer uso: el programa pide crear la cuenta del administrador (la contraseña se guarda solo como
hash PBKDF2 con sal). Después, cada ejecución exige iniciar sesión.

## Estructura

| Archivo | Responsabilidad |
|---|---|
| `main.py` | Menú, login interactivo, logging |
| `api_clients.py` | Clientes `requests` de WeatherAPI y FreeCurrencyAPI + manejo de errores HTTP |
| `seguridad.py` | Hash de contraseñas y validación de ciudad, moneda, monto y usuario |
| `auth.py` | Registro y verificación de credenciales |
| `db.py` | SQLite: usuarios e historial de consultas (consultas parametrizadas) |
| `negocio.py` | Alertas climáticas operativas y cálculo de pagos |
| `config.py` | Lectura de variables desde `.env` |
| `tests/` | Pruebas unitarias (sin red, con respuestas simuladas) |
| `DOCUMENTACION_IA.md` | Paso 4: revisión crítica del código asistido por IA |

## Pruebas

```powershell
python -m unittest discover -s tests -t . -v
```

## Datos sensibles

- Claves de API → solo en `.env` (ignorado por git; `.env.example` es la plantilla).
- Contraseñas → nunca en texto plano; solo hash + sal en `data/ecotech.db` (ignorado por git).
- Mensajes de error y logs → sin claves, URLs ni trazas internas.
