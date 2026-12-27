# Cambios del conjunto público

## 2026-12-27.1 · esquema JSON 2

- Captura de origen: la misma del 26/12/2026. No hubo nueva recolección del portal.
- Se separan versión del conjunto, contrato JSON y publicación de la web.
- Introducción a Redes, Redes de Datos, Redes de Datos I y Teleinformática se
  agrupan como Redes de Datos I: cuatro materias canónicas, siete nombres de
  origen. Se mantienen los 39 cursos, 37 comisiones coincidentes, 990
  inscripciones y 740 estudiantes únicos.
- JSON añade `dataset_version`, `original_subject` en cada curso y
  `summary.protected`. Los consumidores del esquema 1 deben reconocer el esquema
  2 y los nulos de resultados/asistencia protegidos. La web nueva rechaza esquemas
  incompatibles.
- Los recuentos de inscriptos son enteros exactos en todos los cursos, también
  en los menores de 10, por decisión del titular. No se publican datos individuales.
- Resultados y asistencia de cohortes pequeñas siguen ocultos. Nueva regla del
  complemento para esos agregados globales; no oculta recuentos de inscriptos.
- Nueva generación reproducible del informe de calidad y diccionario público.
- Se retira la descarga CSV y su código de exportación, tanto de la aplicación
  como de la propuesta visual.

## Edición inicial · esquema JSON 1

Publicada el 26/12/2026 sin versión explícita del conjunto. Captura inicial de 39
registros. Los recuentos menores de 10, resultados y asistencia por curso estaban
suprimidos. Existía una descarga CSV. Esta edición puede permanecer en el historial
del repositorio; las nuevas reglas no borran información previamente publicada.

## Regla para próximas ediciones

Una captura nueva o un cambio en la normalización incrementa `dataset_version`
(`YYYY-MM-DD.revisión`). Una modificación estructural incompatible incrementa
`schema_version` y documenta la migración. Un cambio exclusivo de interfaz
actualiza la versión web, no la fecha de captura ni la versión de los datos.
