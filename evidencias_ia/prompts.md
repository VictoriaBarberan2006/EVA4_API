# Evidencia de uso crítico de inteligencia artificial

## Herramienta

Asistente de IA utilizado para diseñar y revisar la integración Flet. La decisión final,
la ejecución y las correcciones corresponden al equipo.

## Prompt 1

“Diseña una interfaz Flet para integrar pantallas de login, clima, tipo de cambio y pago,
sin crear funcionalidades nuevas ni duplicar la lógica de negocio.”

### Resultado

Se recibió una estructura con navegación, formularios y tarjetas de resultado.

### Evaluación

- **Aceptado:** separación por funciones de vista y navegación.
- **Modificado:** se conectó con `seguridad`, `base_datos` y `servicios` existentes.
- **Descartado:** cualquier sugerencia de almacenar reglas o datos solo en controles Flet.

## Prompt 2

“Revisa la interfaz y el manejo de excepciones para evitar cierres inesperados y exposición
de credenciales o detalles internos.”

### Resultado

Se proponieron bloques de captura general y mensajes por tipo de error.

### Evaluación

- **Aceptado:** separar errores de validación/servicio y errores inesperados.
- **Modificado:** Flet usa ahora mensajes genéricos para `Exception`, sin imprimir detalles.
- **Descartado:** mensajes que mostraban excepciones completas o URLs con claves.

## Prompt 3

“Indica cómo verificar compatibilidad de la API Flet usada en el proyecto.”

### Resultado

Se recibió una recomendación de ejecutar el programa y fijar la versión instalada.

### Evaluación

- **Verificado:** Flet se fijó como `flet>=1.1` en `requirements.txt`.
- **Ejecutado:** se verificó la importación y las pruebas con el entorno `.venv`.
