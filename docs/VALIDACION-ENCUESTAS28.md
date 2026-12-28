# Encuestas: validación y publicación · 28/12/2026

Versión web **2026.12.28.4** desplegada en [el sitio público](https://istea.itenaccion.com.ar/#encuestas). La [revisión del plan](PLAN-MEJORAS.md) conserva las etapas 1–4 y añade encuestas como etapa 5. Las notas históricas de metodología y roles profesionales requieren hechos del titular; no se deducen de las estadísticas.

## Datos y límites

18 planillas únicas, 464 respuestas: 258 presentaciones, 102 cierres y 104 solicitudes a Red Hat. Cobertura parcial desde 2024. Se excluyó un enlace repetido, sin respuestas exactamente duplicadas. Una hoja auxiliar con 47 filas se archivó fuera de los recuentos. Las escalas de presentación se mantienen separadas; no se infieren tasas de respuesta, efectos docentes, cursos Red Hat dictados ni certificaciones.

El archivo privado conserva fuentes, preguntas, respuestas y sus 3.700 campos. El JSON público sólo incluye agregados y etiquetas controladas. No contiene enlaces privados, correos, usuarios Red Hat, textos originales ni ejemplos identificables. [Método y diccionario](ENCUESTAS.md).

## Comprobaciones

- **89 pruebas locales correctas**: 39 Python, 13 JavaScript y 37 de navegador. Incluyen conciliación, deduplicación, fechas, escalas múltiples, faltantes, cohortes y complementos, exposición de campos, errores/reintentos, filtros independientes, teclado y móvil.
- Conciliación independiente de las fuentes para los tres tipos y una distribución completa de cierre; no hay faltantes u opciones no clasificadas en las preguntas cerradas de esta captura.
- PostgreSQL real aislado: importación revertida sin dejar filas, importación correcta y segunda importación idempotente. Documento público del historial intacto.
- Cuenta de lectura: acceso al agregado público, consultas al archivo privado y escrituras rechazadas. Sin puertos públicos para el ensayo; temporales de aplicación/base/red retirados.
- Sitio público HTTPS: documentos de cursos y encuestas idénticos a los snapshots del repositorio; versión, cabeceras, filtros, detalle, escalas, ausencia de CSV, menú fijo y sección activa correctos.
- Reglas axe comprobadas en escritorio y móvil, incluidas las sugerencias desplegadas. Layouts de 320 a 1920 píxeles verificados.
- Backup externo previo restaurado y posterior restaurado: 39 cursos, 990 inscripciones y archivo privado del historial intactos. Posterior: 18 fuentes, 464 respuestas y 3.700 campos de respuesta. El digest del archivo de fuentes restaurado coincide con OCI.

Sólo se añadieron tablas propias de encuestas y se recreó la aplicación. Base, proxy y demás contenedores conservaron identidad. Imagen/fuentes/configuración anteriores retenidas para reversión; no se cambiaron credenciales, DNS, red, VM, costos o programación del backup.

![Encuestas en escritorio](encuestas28-escritorio.png)

![Encuestas en móvil](encuestas28-movil.png)
