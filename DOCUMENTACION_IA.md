# Paso 4 – Evaluación y ajuste del código con apoyo de IA (criterio 3.1.4)

Se usó un asistente de IA para generar el código. Este documento registra qué riesgos se
identificaron en el borrador y qué se decidió. Después se **simplificó** el código (funciones
en lugar de clases, sin dependencias extra) para que sea fácil de entender y explicar.

**Antes de entregar, lea cada decisión, compruebe que la entiende y ajuste este texto con sus
propias palabras: la rúbrica evalúa que usted pueda justificarlo.**

## Hallazgos y decisiones

| # | Riesgo en el borrador típico de IA | Decisión | Dónde |
|---|---|---|---|
| 1 | Claves de API escritas en el código | **Modificado**: se leen de `.env` con `python-dotenv`; `.env` está en `.gitignore` y se entrega `.env.example` | `servicios.py` |
| 2 | Contraseñas guardadas o comparadas en texto plano | **Modificado**: PBKDF2-HMAC-SHA256 con sal aleatoria y 600 000 iteraciones; comparación con `hmac.compare_digest`. Se usa `hashlib` (librería estándar) | `seguridad.py` |
| 3 | El login indica si falló el usuario o la contraseña | **Modificado**: mensaje único «Credenciales inválidas» | `main.py` |
| 4 | Sin límite de intentos de login | **Agregado**: máximo 3 intentos | `main.py` |
| 5 | Ciudad, moneda y monto iban sin validar a la URL | **Modificado**: validaciones estrictas (solo letras, código de 3 letras, número positivo y finito) | `seguridad.py` |
| 6 | `except Exception as e: print(e)`: con `requests`, el texto del error incluye la URL, y la de WeatherAPI lleva la clave → **la clave se mostraba en pantalla** | **Descartado** ese patrón: se capturan `Timeout`, `ConnectionError` y `RequestException` por separado, y se muestra un mensaje genérico. `from None` oculta el error original. Hay una prueba que lo verifica | `servicios.py` |
| 7 | `requests.get` sin `timeout` (el programa puede quedar colgado) | **Agregado**: `timeout=10` | `servicios.py` |
| 8 | Suponer que toda respuesta es 200 con el JSON esperado | **Agregado**: se revisan los códigos 400, 401, 403, 404, 422, 429, 5xx, que el cuerpo sea JSON y que existan los campos usados | `servicios.py` |
| 9 | Clave de FreeCurrencyAPI en la URL | **Modificado**: va en el header `apikey`. (WeatherAPI solo admite la clave por parámetro; por eso importa el punto 6) | `servicios.py` |
| 10 | SQL armado con f-strings (inyección SQL) | **Modificado**: consultas parametrizadas con `?`; hay una prueba con `' OR '1'='1` | `base_datos.py` |
| 11 | Un error inesperado cierra el programa y muestra detalles | **Agregado**: el menú captura el error y muestra un mensaje genérico | `main.py` |
| 12 | Símbolos `✓`/`✗` fallan en la consola de Windows (cp1252) | **Modificado**: se usan `[OK]` y `[X]` (detectado al probar) | `main.py` |

## Fragmentos de IA descartados o simplificados

- **Descartado, `bcrypt`/`argon2`**: son válidos, pero PBKDF2 viene con Python y evita una dependencia más.
- **Descartado, cifrado reversible (Fernet) de contraseñas**: una contraseña no debe poder recuperarse; para autenticar basta un hash con sal.
- **Simplificado, clases y herencia en los clientes HTTP**: se reemplazaron por funciones, más fáciles de leer.
- **Simplificado, reintentos automáticos y `logging`**: se quitaron; no son parte del requerimiento y añadían complejidad.
- **Simplificado, `Decimal` para dinero**: se usa `float` redondeado a 2 decimales, suficiente para este alcance (un sistema contable real debería usar `Decimal`).

## Limitaciones conocidas

- Los intentos fallidos se cuentan por ejecución (no hay bloqueo persistente).
- No hay roles: cualquier usuario autenticado puede crear otros.
- FreeCurrencyAPI (plan gratuito) solo soporta 33 monedas; CLP no está incluida.
