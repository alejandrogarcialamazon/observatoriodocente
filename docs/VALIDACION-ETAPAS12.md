# Validación de las etapas 1 y 2

Versión web: **2026.12.27.1**. Conjunto: **2026-12-27.1**, esquema JSON **2**.
Validación local realizada el 27/12/2026 con Python 3.14 y Node 24.

## Resultados

- **20 pruebas Python aprobadas:** normalización sintética, integridad de la
  captura, materias equivalentes, inscriptos completos, protección de resultados,
  API real con conexión simulada y lista explícita de campos públicos.
- **6 pruebas JavaScript aprobadas:** filtros, agrupación de materias, recuentos
  pequeños, sesiones coincidentes, faltantes y rechazo de datos incompatibles.
- **15 comprobaciones de navegador aprobadas:** carga, timeout, errores HTTP/JSON,
  esquema incompatible, reintento, JavaScript deshabilitado, detalle, materias
  unificadas, inscriptos visibles, ausencia de CSV, texto no confiable y móvil.
- **19 controles QA aprobados** en el informe reproducible.
- El snapshot coincide exactamente con la nueva normalización de la captura
  original privada; se mantienen 39 cursos, 37 comisiones, 990 inscripciones y
  740 estudiantes únicos. Quedan 4 materias canónicas y 7 denominaciones de origen.
- Artefactos generados actualizados y sintaxis Python/JavaScript verificada.

La prueba de fallo de base provoca deliberadamente una respuesta 503; se confirma
que el mensaje público y los logs no divulgan el detalle de la excepción.

## Evidencia y reproducción

![Escritorio](etapas12-escritorio.png)

[Captura móvil](etapas12-movil.png). Los comandos están en el README.
El workflow `Checks` repite pruebas y generación de artefactos, verifica las
configuraciones de Compose y guarda capturas de navegador durante siete días.
Su resultado se consulta en [GitHub Actions](https://github.com/alejandrogarcialamazon/observatoriodocente/actions).

## Alcance de la comprobación

Las pruebas HTTP y de navegador ejecutan el código real de la aplicación con una
conexión de base simulada y el snapshot público. No acreditan una restauración o
una migración nueva de PostgreSQL ni el despliegue de esta versión en OCI.
La estación local no tiene Docker; la comprobación de Compose se ejecuta en CI.
La reconstrucción ARM64 y la verificación posterior en OCI corresponden a una
entrega desplegable con respaldo y posibilidad de volver a la versión anterior.

La edición nueva publica solo recuentos y agregados permitidos. Los originales
individuales, accesos, secretos y respaldos permanecen fuera del repositorio.
