# Plan de mejoras del Observatorio docente

Propuesta inicial: 26/12/2026. Alcance actualizado por el titular: 27/12/2026.
Referencia: [revisión compartida](https://share.gemini.google/5WNgOrBTk9WM).

## Decisiones vigentes

- Introducción a Redes, Redes de Datos, Redes de Datos I y Teleinformática se
  consideran Redes de Datos I para filtros y estadísticas. Se conservan los
  cursos, inscripciones y nombres originales.
- Los inscriptos son públicos incluso por debajo de 10. Resultados y asistencia
  de esos grupos continúan protegidos. No se publican registros individuales.
- Se elimina la descarga CSV. La documentación se centra en el JSON público.
- La versión 2026.12.27.2 completa las etapas 1 a 4, validación, despliegue en OCI
  y publicación de código en GitHub.

## Etapa 1 · Claridad y verificación

Implementación:

- Estados de carga con límite de espera, fallo con reintento, selección vacía y
  JavaScript deshabilitado. Controles deshabilitados mientras faltan datos válidos.
- Captura, versión del conjunto y publicación de la web diferenciadas.
- Asistencia con numerador, denominador y faltantes; ceros registrados incluidos.
  Regular se conserva separado de aprobación y desaprobación.
- Horas desconocidas no se presentan como cero horas de enseñanza.
- Agrupación de las cuatro denominaciones de redes y recuentos completos.
- Eliminación del CSV en aplicación y propuesta visual.
- Comprobación de la exposición conjunta de totales y cohortes pequeñas para
  resultados y asistencia; no se añaden desgloses del residual.

Aceptación: pruebas de carga, errores, datos incompatibles, reintento, filtros,
detalle, recuentos, ausencia de CSV y móvil; no mostrar datos ocultos como ceros.

## Etapa 2 · Datos y calidad reproducible

Implementación:

- Diccionario de todos los campos públicos y reglas de agrupación.
- Esquema JSON 2, versión del conjunto y registro de cambios con migración.
- Informe de QA generado desde el documento que sirve la API, y referencia
  reproducible para el snapshot del repositorio.
- Validación de campos permitidos, recuentos, cobertura y protecciones.
- Pruebas sintéticas de normalización, comisiones, faltantes y complementos.
- Recuento esperado del origen explícito para futuras capturas, sin fijar 39
  como límite del programa. Comprobación de truncamientos y códigos incoherentes.
- Comprobaciones automáticas en GitHub sin conexión a originales ni a OCI.

Aceptación: interpretar y verificar el conjunto sin registros privados; artefactos
actualizados; cambios incompatibles detectados y documentados.

## Etapa 3 · Integración visual (implementada y validada)

Se integró la cabecera horizontal y paleta grafito/petróleo/ocre de `proposal/`
con la API real y una única implementación de cálculos, compartida con la demo
estática generada. Se verificaron teclado, foco, contraste, gráficos y pantallas
de móvil, portátil y monitor. Lecturas guiadas descriptivas, sin atribuir calidad
docente o causalidad a las diferencias de porcentajes.

## Etapa 4 · Contexto y muestras (implementada y validada)

Mapa editorial de tres áreas, presentación basada en el historial y tres prácticas
originales de muestra con objetivo, consigna, entrega y criterios. Ver
[MUESTRAS-DOCENTES.md](MUESTRAS-DOCENTES.md). No afirmar cambios históricos de metodología ni roles profesionales
sin respaldo del titular. CI/CD puede ser una muestra separada; no se agrega al
historial como curso dictado si la captura no lo acredita.

## Publicación y operación

Cada entrega desplegable requiere revisión, pruebas y una imagen versionada.
Antes de migrar datos: respaldo reciente con restauración comprobada. Validar en
un entorno aislado y conservar imagen y documento anteriores para volver atrás.
No sustituir la base institucional por una demo para un cambio visual.

Se mantiene la VM existente, Docker y PostgreSQL, sin añadir servicios de pago.
Los informes y documentos se generan como archivos; las pruebas de navegador no
corren permanentemente en la VM. El estado verificado de esta entrega figura en
[VALIDACION-ETAPAS34.md](VALIDACION-ETAPAS34.md).
