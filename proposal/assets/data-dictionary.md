# Diccionario del conjunto público

Contrato JSON: **esquema 3**. La web no ofrece descarga CSV.
La versión del conjunto se consulta en `dataset_version` y la captura de origen
en `captured_at`. La publicación de la web se documenta por separado en
`/assets/release.json`.

## JSON: `/api/stats`

| Campo raíz | Tipo | Significado |
|---|---|---|
| `schema_version` | entero | Versión estructural del contrato: 3. Rechazar versiones no soportadas. |
| `dataset_version` | texto `YYYY-MM-DD.revisión` | Identifica una edición publicada; aumenta también ante cambios de normalización o privacidad, aunque no se recapture el portal. |
| `captured_at` | fecha/hora ISO 8601 | Momento de captura del origen. La web muestra su fecha en Buenos Aires. |
| `owner` | texto | Titular del portafolio. |
| `source` | texto | Procedencia institucional del historial. |
| `privacy_min_cohort` | entero | Umbral de supresión por curso: 10 inscripciones. |
| `courses` | lista de objetos | Cursos administrativos; campos detallados debajo. |
| `summary` | objeto | Agregados del historial completo; sus campos no siempre son sumas de las filas visibles. |
| `warnings` | lista de textos | Inconsistencias detectadas en cancelaciones o duraciones de comisiones coincidentes. Una lista vacía no acredita ausencia de todo error de origen. |
| `methodology` | lista de textos | Reglas de interpretación y límites de la edición. |

### Campos de cada curso

| Campo | Tipo / unidad | Definición y tratamiento de faltantes |
|---|---|---|
| `id` | texto | Código del curso, único dentro del conjunto. No es un código de estudiante. |
| `subject` | texto | Materia canónica usada para filtros y estadísticas. |
| `original_subject` | texto | Denominación tal como aparece en el historial, conservada para trazabilidad. |
| `division` | texto | División administrativa. |
| `program` | texto | Carrera / plan. |
| `weekday` | texto | Día de cursada registrado. |
| `start`, `end` | fechas `YYYY-MM-DD` | Inicio y fin del registro administrativo. |
| `year` | entero | Año de inicio. |
| `semester` | entero 1 o 2 | Semestre inferido del mes de inicio: enero-junio / julio-diciembre. |
| `status` | texto | Estado administrativo del curso. |
| `group` | texto hexadecimal | Clave técnica de comisión coincidente, derivada de materia, división, fechas y Classroom. No es una identidad personal ni una garantía de anonimización. Classroom no se publica. |
| `small_cohort` | booleano | Verdadero si el curso tiene menos de 10 inscripciones. |
| `enrollments` | entero | Inscripciones exactas, también si son menos de 10. Una persona puede aparecer en varios cursos. |
| `classes` | entero / sesiones | Clases previstas en ese registro. |
| `cancelled` | entero / sesiones | Clases marcadas como canceladas. |
| `minutes` | entero / minutos | Duración efectiva conocida de clases no canceladas. Cero con `duration_missing > 0` y sin clases registradas significa ausencia de duración conocida, no cero horas de enseñanza. |
| `duration_recorded` | entero / sesiones | Clases no canceladas con duración disponible, incluso si el origen registra cero minutos. |
| `duration_missing` | entero / sesiones | Clases no canceladas sin duración disponible. No se imputan valores. |
| `attendance_sum` | número o `null` / suma de porcentajes | Numerador de la media de asistencia; `null` por protección. |
| `attendance_count` | entero o `null` / inscripciones | Inscripciones con porcentaje de asistencia disponible; `null` por protección. |
| `student_states` | mapa B/E/other a entero o `null` | Estado administrativo: B baja, E marca de egreso, other cualquier marca distinta. Se cuenta por inscripción, sin inferir fechas. Nulo por protección. |
| `failed_withdrawals` | entero o `null` | Intersección entre resultado Desaprobado y marca B. No incluye B con otros resultados. Nulo por protección. |
| `outcomes` | mapa de resultado a entero o `null` | Recuentos de resultados visibles. Una categoría ausente cuenta como cero; todo el mapa es `null` por protección. |

### Agregados `summary`

| Campo | Tipo / unidad | Regla |
|---|---|---|
| `protected` | booleano | Si es verdadero, los resultados, asistencia, estados administrativos y personas con E globales están suprimidos por la regla del complemento. |
| `courses` | entero | Cantidad de registros administrativos. |
| `commissions` | entero | Cantidad de claves `group` distintas. |
| `subjects` | entero | Cantidad de materias distintas. |
| `enrollments` | entero | Suma de las inscripciones exactas de todos los cursos. No se oculta por tamaño de cohorte. |
| `unique_students` | entero | Personas deduplicadas por código institucional en el entorno privado. No se puede recalcular desde el JSON público ni sumar entre filtros. |
| `outcomes` | mapa o `null` | Recuento global por resultado. Aprobado + Promocionado forman el numerador del porcentaje de aprobación. Regular se mantiene separado y no prueba un examen final posterior. |
| `attendance_sum`, `attendance_count` | número / entero o `null` | Suma de porcentajes y cantidad de inscripciones con asistencia conocida. Media = suma / cantidad; si cantidad es cero, media no disponible. Se excluyen vacíos, se incluyen ceros. |
| `student_states` | mapa B/E/other a entero o `null` | Recuentos globales por inscripción, no personas únicas ni eventos fechados. |
| `failed_withdrawals` | entero o `null` | Cantidad global de Desaprobado con B; Desaprobado sin B = outcomes.Desaprobado − failed_withdrawals. |
| `graduates_unique` | entero o `null` | Personas con al menos un registro E, deduplicadas por código en todo el historial privado. Solo disponible para el historial completo; no sumar entre cursos o filtros. |
| `exams` | objeto o `null` | Estadísticas globales de `p1`, `p2`, `re`; no se añaden desgloses por curso. |
| `scheduled_classes`, `cancelled_classes` | enteros / sesiones | Sesiones previstas/canceladas, deduplicadas por comisión coincidente y fecha. |
| `minutes` | entero / minutos | Duración efectiva conocida, con la misma deduplicación y excluyendo cancelaciones. |
| `duration_recorded`, `duration_missing` | enteros / sesiones | Cobertura disponible/faltante de clases no canceladas, deduplicadas. |

Para cada entrada de `exams`: `count` es el número de notas disponibles,
`average` es su media (nulo si no hay notas) y `bins` son once recuentos para
notas enteras de 0 a 10. Las notas decimales participan en count y average pero
no en esas barras enteras; por ello no se exige sumar bins = count en general.
Una nota cero se conserva sin inferir ausencia o abandono. `exams` es nulo si
los totales globales se suprimen.

## Agrupación de materias

Introducción a Redes, Redes de Datos, Redes de Datos I y Teleinformática se
presentan como **Redes de Datos I**. La comparación de alias ignora mayúsculas,
acentos y espacios repetidos; no agrupa Redes de Datos II. Se mantiene cada
registro administrativo y su `original_subject`. Agrupar materias no fusiona
cursos, inscripciones ni personas.

El conjunto contiene cuatro materias canónicas y siete denominaciones de origen.
Las claves `group` se calculan con la materia canónica y pueden cambiar respecto
a la edición inicial; no son identificadores estables entre versiones. Para
seguir un curso, utilizar `id`.

La deduplicación de sesiones sigue usando comisión coincidente y fecha; se
conservan 37 comisiones para los 39 registros del relevamiento.

## Protección y selecciones

- Se publican los recuentos exactos de inscripciones en todas las cohortes.
- En cursos pequeños se publican `null` en resultados y asistencia.
  `null` no equivale a cero. El CSV fue retirado a pedido del titular.
- Si un filtro incluye alguno de esos cursos, la interfaz mantiene visible el
  total de inscriptos y oculta resultados y asistencia agregados de la selección.
- Los resultados y la asistencia del historial completo solo se publican si
  el complemento reúne al menos dos cohortes pequeñas y 10 inscripciones en
  conjunto. Si no se cumple, `protected` es verdadero y también se suprimen los
  exámenes globales, estados administrativos y personas únicas con E. No se ocultan los recuentos de cursos ni de inscripciones.
- No se añaden resultados por año, plan o materia para ese residual. El umbral y
  la regla del complemento reducen inferencias simples; no garantizan
  anonimización formal ni eliminan información publicada en ediciones anteriores.

## Calidad: `/api/data-quality`

`report_version` versiona el formato del informe (1). `schema_version`,
`dataset_version` y `captured_at` identifican el conjunto comprobado. `status`
es passed/failed; `checks` relaciona cada regla con un booleano. `counts` incluye
registros, materias canónicas y denominaciones originales, comisiones coincidentes, cantidad de cohortes pequeñas y
grupos con varios registros administrativos. `duration_coverage` informa
sesiones previstas, canceladas, con/sin duración y minutos conocidos.
`limitations` lista los límites del informe. No valida causalidad, exactitud de
los registros institucionales ni identidad de las personas.

El informe se genera desde el mismo documento servido por la API. El archivo
`data/quality-report.json` es la referencia reproducible del snapshot del repo;
debe regenerarse al cambiar ese snapshot. Las comprobaciones fallidas bloquean
su carga en la aplicación.

## Interpretación de B y E

En esta edición hay 282 resultados Desaprobado: 179 con B y 103 sin B.
La marca B totaliza 345 inscripciones, pues también aparece en aprobados y
regulares. No se restan todas las B del total Desaprobado ni se modifican las
calificaciones originales. No se infiere que la baja haya causado ese resultado
ni que haya ocurrido durante el curso.

E aparece en 288 inscripciones de 256 personas únicas. La marca describe lo
visible en la captura del 26/12/2026, no un evento de egreso ocurrido en la
materia o en el año del registro. En selecciones filtradas se cuentan
inscripciones E; las personas únicas solo se informan para el historial completo.
La columna administrativa del alumno es distinta del campo `status` del curso.
