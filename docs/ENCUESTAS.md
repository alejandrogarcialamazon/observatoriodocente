# Encuestas: alcance, datos y lectura

Primera consolidación: 28/12/2026. Versión del conjunto de encuestas: `2026-12-28.1`, esquema propio `1`. El historial de cursos conserva su esquema `3` y conjunto anterior: son fuentes independientes.

## Qué se incorporó

18 planillas únicas proporcionadas por el titular, con 18 hojas de respuestas y una hoja auxiliar. Un enlace repetido se consultó una sola vez. Se conservaron 464 respuestas: 258 de presentación, 102 de cierre y 104 solicitudes a Red Hat. No se encontraron respuestas exactamente duplicadas. Los registros van del 14/08/2024 al 17/12/2026; no representan toda la trayectoria docente.

La hoja auxiliar contiene 47 filas bajo el encabezado «Alumnos», sin las preguntas ni marcas temporales de una encuesta. Se conserva en el archivo privado de fuentes; no incrementa respuestas, alumnos ni egresados en las estadísticas.

## Organización privada en PostgreSQL

El esquema `archive` contiene lotes, fuentes, preguntas, respuestas, respuestas a cada pregunta y la referencia al lote publicado. Las fuentes conservan las hojas originales, incluso columnas sin encabezado y la hoja auxiliar. Los registros normalizados conservan fuente, hoja, fila y fecha de respuesta. El original XLSX y su SHA-256 también se retienen en custodia privada de la captura.

La importación es transaccional, validada antes de abrir la base e idempotente por hash del lote. Reimportar un lote no crea copias de sus filas. Los lotes anteriores se conservan; el documento público se reemplaza atómicamente. Una respuesta exactamente igual en todas las columnas con encabezado, incluida su marca temporal, se cuenta una vez; su procedencia se conserva. Una misma persona puede responder en distintos formularios: no se deduplica por correo ni se publica un recuento de personas únicas.

`published.surveys` contiene exclusivamente la proyección pública agregada. El lector de la aplicación puede consultar esa tabla y el tablero de cursos, sin acceso al archivo privado ni permisos de escritura. La importación requiere un contenedor administrativo transitorio; no hay carga de archivos ni rutas de escritura en el sitio público.

## Diccionario del JSON público

`GET /api/surveys` devuelve:

| Campo | Significado |
|---|---|
| `schema_version` | Versión independiente del formato de encuestas: 1 |
| `dataset_version` | Identificador de consolidación, no fecha de respuesta |
| `captured_on` | Fecha de exportación de las fuentes |
| `coverage` | Planillas, hojas, filas auxiliares, respuestas originales, duplicadas, publicadas y fechas extremas |
| `groups` | Agregados por tipo, año de respuesta, materia acreditada y versión de cuestionario |
| `kind` | `presentation`, `closing` o `redhat` |
| `year` | Año de la marca temporal, sin inferir cuatrimestre |
| `subject` | Materia expresamente indicada por la fuente o «Sin materia acreditada» |
| `instrument` | `levels-v1`, `levels-v2`, `closing-v1` o `requests-v1` |
| `responses`, `forms` | Respuestas y número de formularios que aportan al grupo |
| `questions` | Preguntas cerradas con etiquetas controladas, modalidad, base, faltantes, no clasificados y opciones con recuentos |
| `topics` | Menciones a temas definidos por reglas, sólo para preguntas abiertas de sugerencias al cierre |

Los filtros del historial no afectan las encuestas. Su selector propio filtra el año de respuesta. No se unen ambas fuentes por nombre o correo, no se empareja presentación/cierre y no se relacionan opiniones con notas, bajas o egreso.

## Escalas y denominadores

- Presentación inicial: Ninguno / Bajo / Medio / Alto para Networking, Linux, Windows y Docker. Es autopercepción, sin convertirla en una nota ni un índice.
- La versión descriptiva observada en formularios de 2026 permite selecciones múltiples de Ninguno / Inicial / Intermedio / Avanzado para Networking y Linux, además del entorno para cursar. Se conservan todas las opciones marcadas; no se elige «el nivel más alto». Las comas dentro de las descripciones no son separadores de opciones. No se equipara esta escala a la anterior.
- Cierre: distribución completa de las opciones observadas de acompañamiento, contenidos, práctica, aplicación IT y comunicación. Los cierres no acreditan una materia, por lo que no se les asigna una a partir del correo o de fechas.
- La base porcentual es el total de respuestas del grupo a ese formulario. Se indican faltantes y opciones sin clasificación; no se muestran como ceros de una opción conocida. En selección múltiple, los porcentajes pueden sumar más de 100%.
- No se calcula tasa de respuesta: falta el universo de destinatarios invitados. No se extienden las opiniones de quienes respondieron al conjunto del alumnado.
- En grupos de menos de 10 respuestas se suprimen desgloses. Para impedir recuperar un grupo pequeño por resta, se protegen todos los desgloses del mismo instrumento. Los recuentos de respuestas siguen visibles. El JSON aplica la protección antes de llegar al navegador.

## Temas en sugerencias

Sólo se analizan cuatro campos abiertos: qué más ver, en qué mejorar como docente, qué cambiar y consejo/crítica/sugerencia final. Cada respuesta puede mencionar varios temas y cuenta una vez por tema, sin importar cuántas veces repita las palabras.

| Tema | Fragmentos buscados, sin distinguir mayúsculas o tildes |
|---|---|
| Práctica y laboratorios | `practic`, `laboratorio` |
| Tiempo y ritmo | `tiempo`, `ritmo`, `lento`, `rapid`, `velocidad` |
| Ejemplos y casos | `ejemplo`, `caso` |
| Materiales y recursos | `material`, `recurso`, `video`, `documentacion` |
| Evaluación | `evaluacion`, `examen`, `parcial`, `final` |
| Herramientas | `herramienta`, `simulador`, `packet tracer`, `gns3` |

Es una búsqueda léxica reproducible, con posibles falsos positivos y omisiones; no distingue elogios, críticas, negaciones o ironía. No es análisis de sentimiento ni priorización automática de cambios. Los textos, nombres, correos e identificadores quedan privados: no se publican citas, nubes de palabras ni respuestas de ejemplo reales.

## Red Hat

La actividad acreditada por el titular es gestionar la creación en la plataforma Red Hat y las invitaciones, en el marco del acuerdo ISTEA/Red Hat. Los formularios acreditan solicitudes recibidas, no el resultado de esa gestión. No se derivan cuentas creadas, invitaciones enviadas, asistencias, finalizaciones ni certificaciones. No se agrega esta actividad a los cursos dictados ni a sus 990 inscripciones.

## Actualización y respaldo

Captura manual y autorizada; no se guarda una sesión de Google en OCI. Validar fuentes, preguntas y nuevas opciones antes de cada lote. Una estructura o fecha incompatible detiene la importación. Conservar respaldos externos restaurados antes de cambios y repetir la restauración después. El verificador del respaldo comprueba las encuestas públicas y privadas, sus recuentos y el digest del archivo de fuentes, además del historial.

El [informe de calidad de encuestas](../data/survey-quality-report.json) se genera con `scripts/build_public_artifacts.py`, igual que la demo. Valida campos, etiquetas, recuentos, denominadores, protección de cohortes y cobertura.
