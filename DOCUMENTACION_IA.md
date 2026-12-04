# Paso 4 – Evaluación y ajuste del código con apoyo de IA (criterio 3.1.4)

Se usó un asistente de IA para generar el borrador de cada módulo. Este documento registra qué
se analizó, qué riesgos se identificaron en el borrador y qué se decidió. **Antes de entregar,
lea cada decisión, compruebe que la entiende y ajuste este texto con sus propias palabras:
la rúbrica evalúa que usted pueda justificarlo.**

## Hallazgos y decisiones

| # | Riesgo en el borrador típico de IA | Decisión tomada | Dónde |
|---|---|---|---|
| 1 | Claves de API escritas en el código (`key = "abc123"`) | **Modificado**: se leen de `.env` con `python-dotenv`; `.env` está en `.gitignore`; se entrega `.env.example` | `config.py` |
| 2 | Contraseñas comparadas en texto plano o con `==` | **Modificado**: PBKDF2-HMAC-SHA256, 600 000 iteraciones, sal aleatoria de 16 bytes, comparación con `hmac.compare_digest`. Se eligió la librería estándar (`hashlib`) para no añadir dependencias | `seguridad.py` |
| 3 | Login que revela si falla el usuario o la clave, y cuyo tiempo de respuesta delata usuarios existentes | **Modificado**: mensaje único "Credenciales inválidas" y verificación contra un hash de relleno cuando el usuario no existe | `auth.py` |
| 4 | Sin límite de intentos de login | **Agregado**: máximo configurable (`MAX_LOGIN_ATTEMPTS`, por defecto 3) y registro en log | `main.py` |
| 5 | Entradas sin validar (la ciudad y la moneda iban directo a la URL) | **Modificado**: lista blanca con expresiones regulares (ciudad: solo letras Unicode; moneda: 3 letras ISO; monto: `Decimal` positivo y acotado, rechaza `NaN`/`Infinity`) | `seguridad.py` |
| 6 | `except Exception as e: print(e)`: con `requests`, `str(e)` incluye la URL completa, y WeatherAPI recibe la clave en la query string → **la clave se filtraba a la consola** | **Descartado** ese patrón: se capturan `Timeout`, `ConnectionError` y `RequestException` por separado, se lanza `ServicioExternoError` con mensaje genérico y `from None` (sin encadenar la excepción original). Hay una prueba que verifica que la clave no aparece en el error | `api_clients.py` |
| 7 | `requests.get` sin `timeout` (puede colgar el programa indefinidamente) | **Agregado**: timeout configurable (10 s por defecto) y reintentos acotados (2) solo ante 502/503/504 o cortes de red | `api_clients.py` |
| 8 | Asumir que toda respuesta es 200 y JSON con la estructura esperada | **Agregado**: se valida el código HTTP (400, 401, 403, 404, 422, 429, 5xx), que el cuerpo sea JSON, y que existan y sean numéricos los campos usados | `api_clients.py` |
| 9 | Clave de FreeCurrencyAPI en la URL | **Modificado**: se envía en el header `apikey`, así nunca queda en URLs, logs ni errores. (WeatherAPI solo admite la clave por parámetro, por eso se aplican las medidas 6 y 11) | `api_clients.py` |
| 10 | Tipos de cambio con `float` (errores de redondeo en pagos) | **Modificado**: `json(parse_float=Decimal)` y cálculo con `Decimal`, redondeo a 2 decimales | `api_clients.py`, `negocio.py` |
| 11 | `urllib3` registra la URL completa (con la clave) al reintentar; un log con nivel INFO la guardaría | **Agregado**: logger de `urllib3` en `ERROR` y filtro que reemplaza `key=`/`apikey=` por `***` | `main.py` |
| 12 | SQL armado con f-strings (inyección SQL) | **Modificado**: solo consultas parametrizadas (`?`); hay una prueba con `' OR '1'='1` | `db.py` |
| 13 | Un error inesperado cierra el programa y muestra la traza | **Agregado**: el menú captura la excepción, muestra un mensaje genérico y registra solo el tipo de error | `main.py` |
| 14 | Símbolos `✓`/`✗` en la salida: fallan en consolas Windows (cp1252) | **Modificado**: marcadores ASCII y `stdout.reconfigure(errors="replace")` (detectado al probar) | `main.py` |

## Fragmentos de IA descartados

- Uso de `bcrypt`/`argon2`: válido, pero se descartó para mantener solo `requests` y `python-dotenv`
  como dependencias; PBKDF2 es suficiente para el alcance y está en la librería estándar.
- Cifrado reversible (Fernet) de contraseñas: se descartó porque una contraseña no debe poder
  recuperarse; para autenticar basta un hash con sal.

## Limitaciones conocidas

- Los intentos fallidos se cuentan por ejecución (no hay bloqueo persistente).
- La base de usuarios es local; no hay roles (cualquier usuario autenticado puede crear otros).
- Las pruebas simulan las APIs; la verificación contra los servicios reales requiere claves válidas.
