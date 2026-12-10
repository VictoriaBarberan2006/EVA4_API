# Informe Técnico - EcoTech Solutions

## 1. Alcance y continuidad

EcoTech Solutions integra las funcionalidades desarrolladas en las unidades anteriores:
inicio de sesión, creación de usuarios, consulta de clima, consulta de tipo de cambio,
cálculo de pagos internacionales y historial persistente. Esta entrega no incorpora
funcionalidades nuevas; corrige integración, interfaz y manejo seguro de errores.

## 2. Requerimientos consolidados

| ID | Tipo | Origen | Prioridad | Estado | Evidencia |
|---|---|---|---|---|---|
| RF-01 | Funcional | Unidad 2 | Alta | Implementado | Autenticación por usuario y contraseña |
| RF-02 | Funcional | Unidad 2 | Alta | Implementado | Creación de usuarios |
| RF-03 | Funcional | Unidad 3 | Alta | Implementado | Consulta de clima |
| RF-04 | Funcional | Unidad 3 | Alta | Implementado | Consulta de tipo de cambio |
| RF-05 | Funcional | Unidad 3 | Alta | Implementado | Cálculo de pago internacional |
| RF-06 | Funcional | Unidad 2 | Media | Implementado | Historial persistente por usuario |
| RNF-01 | Seguridad | Unidad 3 | Alta | Implementado | PBKDF2 con sal y comparación segura |
| RNF-02 | Seguridad | Unidad 3 | Alta | Implementado | Secretos fuera del repositorio |
| RNF-03 | Seguridad | Unidad 3 | Alta | Implementado | Consultas SQL parametrizadas |
| RNF-04 | Seguridad | Unidad 3 | Alta | Implementado | Mensajes seguros sin detalles internos |
| RNF-05 | Usabilidad | Unidad 4 | Alta | Implementado | Interfaz Flet y navegación coherente |
| RNF-06 | Estabilidad | Unidad 4 | Alta | Implementado | Timeout y control de errores de servicio |

## 3. Matriz de trazabilidad

| Requerimiento | Caso de uso | BPMN | Clase/módulo | Pantalla Flet | Prueba/evidencia |
|---|---|---|---|---|---|
| RF-01, RNF-01 | CU-01 | Acceso autenticado | seguridad.py, base_datos.py | Inicio de sesión | test_seguridad.py |
| RF-02 | CU-02 | Gestión de usuario | seguridad.py, base_datos.py | Crear usuario | test_seguridad.py |
| RF-03 | CU-03 | Consulta de clima | servicios.py, main.py | Clima | test_servicios.py |
| RF-04 | CU-04 | Consulta de cambio | servicios.py, main.py | Tipo de cambio | test_servicios.py |
| RF-05 | CU-05 | Cálculo de pago | seguridad.py, servicios.py | Pago internacional | test_servicios.py |
| RF-06 | CU-06 | Lectura de historial | base_datos.py | Historial | test_base_datos.py |
| RNF-02/03/04/06 | CU-01/CU-03/CU-04 | Acceso y servicios | servicios.py, base_datos.py | Todas las vistas | Pruebas unitarias |

## 4. Casos de uso

### CU-01 - Iniciar sesión

- **Actor:** Usuario registrado.
- **Precondiciones:** Existe una base SQLite y cuenta registrada.
- **Flujo principal:** Abrir la aplicación; ingresar usuario y contraseña; validar el hash;
  abrir el módulo principal.
- **Flujo alternativo:** Primer uso: crear la cuenta administradora.
- **Excepciones:** Credenciales inválidas o máximo de intentos alcanzado; mostrar un
  mensaje seguro y mantener la interfaz operativa.
- **Postcondición:** La sesión contiene el usuario autenticado.
- **Trazabilidad:** RF-01, RNF-01, RNF-04.

### CU-03 - Consultar clima

- **Actor:** Usuario autenticado.
- **Precondiciones:** Sesión activa y clave válida de WeatherAPI.
- **Flujo principal:** Ingresar ciudad; validar; consultar el servicio; mostrar métricas y
  alertas; guardar el resultado en SQLite.
- **Excepciones:** Entrada inválida, sin conexión, timeout, clave rechazada o respuesta
  inesperada.
- **Postcondición:** Existe una consulta persistida para el usuario.
- **Trazabilidad:** RF-03, RNF-02, RNF-04, RNF-06.

### CU-04 - Consultar tipo de cambio

- **Actor:** Usuario autenticado.
- **Precondiciones:** Sesión activa y clave válida de FreeCurrencyAPI.
- **Flujo principal:** Ingresar monedas; validar códigos; consultar; mostrar la tasa y
  persistir la consulta.
- **Excepciones:** Moneda no soportada, credenciales inválidas o problema de red.
- **Trazabilidad:** RF-04, RNF-02, RNF-04, RNF-06.

## 5. BPMN representativo

Los procesos se encuentran representados en texto y pueden migrarse a un editor BPMN:

1. **Acceso:** Inicio -> Mostrar login -> ¿Primer uso? -> Crear cuenta / Validar credenciales
   -> ¿Credenciales válidas y intentos disponibles? -> Abrir aplicación -> Fin.
   Camino alternativo: Credenciales inválidas -> incrementar intentos -> volver o bloquear.
2. **Consulta CRUD de historial:** Inicio -> Usuario autenticado -> ¿Nueva consulta? ->
   Validar datos -> Ejecutar operación -> Guardar en SQLite -> Mostrar resultado ->
   ¿Ver historial? -> Leer últimas consultas -> Fin.
   No se implementaron operaciones CRUD completas porque no eran parte del alcance previo.
3. **Servicio externo:** Inicio -> Validar entrada -> Obtener clave desde entorno ->
   HTTP con timeout -> ¿Respuesta 200 válida? -> Transformar datos -> Mostrar y guardar;
   si no: interpretar error seguro -> Mostrar mensaje -> Fin.

## 6. UML final

```mermaid
classDiagram
    class main {
        +main() void
        +main_gui(page) void
        +obtener_alertas(clima) list
    }
    class seguridad {
        +crear_hash(password) str
        +verificar_password(password, guardado) bool
        +validar_usuario(texto) str
        +validar_password(password) str
        +validar_ciudad(texto) str
        +validar_moneda(texto) str
        +validar_monto(texto) float
    }
    class base_datos {
        +conectar() sqlite3.Connection
        +crear_tablas() void
        +guardar_usuario(nombre, password_hash) void
        +obtener_hash(nombre) str
        +guardar_consulta(usuario, tipo, detalle) void
        +ultimas_consultas(usuario, cantidad) list
    }
    class servicios {
        +obtener_clima(ciudad) dict
        +obtener_tipo_cambio(base, destino) float
        +hacer_consulta(url, parametros, cabeceras) dict
    }
    class Usuario {
        -nombre : str
        -password_hash : str
    }
    class Consulta {
        -id : int
        -usuario : str
        -tipo : str
        -detalle : dict
        -fecha : str
    }
    main --> seguridad : valida
    main --> base_datos : persiste
    main --> servicios : consulta
    base_datos "1" --> "0..*" Usuario
    base_datos "1" --> "0..*" Consulta
```

## 7. Product Backlog y Sprint Backlog

| ID | Historia/tarea | Requisito | Prioridad | Estimación | Estado |
|---|---|---|---|---|---|
| PB-01 | Integrar login existente en Flet | RF-01/RNF-01 | Alta | 6 h | Finalizado |
| PB-02 | Integrar vistas de clima, cambio y pago | RF-03/RF-04/RF-05 | Alta | 10 h | Finalizado |
| PB-03 | Integrar historial persistente | RF-06 | Media | 4 h | Finalizado |
| PB-04 | Corregir manejo seguro de errores Flet | RNF-04/RNF-06 | Alta | 3 h | Finalizado |
| PB-05 | Actualizar UML y trazabilidad | 4.1.1/4.1.2 | Alta | 4 h | Finalizado |
| PB-06 | Ejecutar pruebas de regresión | 4.1.4/4.1.5 | Alta | 3 h | Finalizado |

Sprint 1 cubrió alcance y trazabilidad; Sprint 2 construyó la interfaz; Sprint 3 ejecutó
pruebas, documentación y correcciones.

## 8. Interfaz Flet

La interfaz mantiene la separación entre presentación y lógica: `main.py` controla Flet,
`seguridad.py` valida y procesa contraseñas, `base_datos.py` persiste y `servicios.py`
consume APIs. No se duplican reglas de negocio en los controles visuales.

## 9. Uso crítico de inteligencia artificial

Se utilizó un asistente de IA para proponer estructura Flet y revisión de seguridad.
Las propuestas fueron ejecutadas y probadas contra Flet 1.1.4. Se rechazaron claves
incluidas en el código, SQL con concatenación, manejo que exponía errores internos y
dependencias innecesarias.

Los prompts y decisiones verificables están en `evidencias_ia/`.

## 10. Seguridad y pruebas

- Las contraseñas se almacenan con PBKDF2-HMAC-SHA256 y sal aleatoria.
- Las claves quedan en `.env`, sin incluirse en el repositorio.
- SQLite usa parámetros `?`.
- Las consultas externas tienen timeout de 10 segundos.
- Los errores HTTP y de red generan mensajes seguros.
- La interfaz limita los intentos de inicio de sesión a tres.

Las pruebas se ejecutan con:

```powershell
.\\.venv\\Scripts\\python.exe -m unittest discover -s tests -t . -v
```
