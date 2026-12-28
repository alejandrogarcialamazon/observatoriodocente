# observatoriodocente

Estadísticas del recorrido docente de **Alejandro García Lamazon en ISTEA**.

**Sitio operativo:** [istea.itenaccion.com.ar](https://istea.itenaccion.com.ar/).
La publicación de código en GitHub no despliega automáticamente esa instalación.

La versión **2026.12.28.5** suma la evolución metodológica declarada por el docente desde 2022: ABP y problemas reales, prácticas simuladas, microenseñanza y herramientas del oficio. Conserva las encuestas de presentación/cierre, las solicitudes Red Hat, el menú fijo y las estadísticas del historial.
Conserva la captura del 26/12/2026: **39 cursos**, **37 comisiones coincidentes**,
**990 inscripciones** y **740 estudiantes únicos**, entre 2020 y 2026.

- Introducción a Redes, Redes de Datos, Redes de Datos I y Teleinformática se
  agrupan como **Redes de Datos I**: cuatro materias estadísticas, sin fusionar
  cursos. El detalle conserva el nombre de origen.
- Los inscriptos se muestran completos, también cuando son menos de 10.
  Resultados y asistencia de esos grupos permanecen protegidos.
- Se eliminó la descarga CSV, incluido su código de exportación.
- Carga con tiempo límite, error con reintento, estados vacíos y aviso sin JS.
- Se explican denominadores, cobertura, resultados y horas sin duración conocida.
- Se identifican versión de datos, captura y publicación de la web por separado.
- Desaprobado distingue 179 registros con B y 103 sin B. Las marcas de egreso
  se presentan aparte: 288 inscripciones E y 256 personas únicas en el historial completo.
  No se infieren fechas o causas de baja ni se atribuye el egreso al curso.

![Sitio público con el rediseño](docs/estados28-publico.png)

El diseño usa cabecera horizontal, iconos SVG locales, tonos petróleo/ocre,
indicadores compactos y tabla desplazable en móvil. Incluye lectura guiada de
los gráficos, mapa editorial de áreas y tres prácticas originales de muestra.
Se comprobaron teclado, foco del diálogo, movimiento reducido y accesibilidad
mediante axe; esto no constituye una certificación formal de conformidad.

## Documentación y datos

- [Diccionario JSON](docs/DICCIONARIO-DATOS.md).
- [Metodología](docs/METODOLOGIA.md).
- [Cambios del conjunto](docs/CAMBIOS-DATOS.md).
- [Informe de calidad reproducible](data/quality-report.json).
- [Encuestas: método, diccionario y límites](docs/ENCUESTAS.md).
- [Plan y estado de las etapas](docs/PLAN-MEJORAS.md).
- [Validación de esta entrega](docs/VALIDACION-ESTADOS28.md)
- [Interpretación de bajas y egreso](docs/ESTADOS-B-E.md)
- [Prácticas y mapa editorial](docs/MUESTRAS-DOCENTES.md).
- [Procedimiento de despliegue y reversión](docs/DESPLIEGUE.md)..

`data/public-snapshot.json` es la edición 2026-12-28.1, esquema JSON 3. El sitio
consulta `/api/stats`; `/api/data-quality` comprueba el mismo documento servido.
Los originales individuales, cookies, credenciales, claves, dumps y configuración
real de infraestructura no forman parte del repositorio ni de la imagen pública.

El acceso web a PostgreSQL usa un rol que solo consulta `published.dashboard`.
Los originales pertenecen a `archive.snapshots`, accesible únicamente al proceso
privado de importación. La aplicación rechaza un conjunto incompatible o que
falla sus controles antes de servirlo. El umbral y la regla del complemento para
resultados/asistencia no constituyen anonimización formal.

## Ejecutar con Docker

Requiere Docker Engine y Compose 2.24.4 o posterior (`!override`). La imagen y
el lock de producción están preparados para **Linux ARM64 / CPython 3.14**.
En otro equipo se requiere emulación o un lock adaptado a su arquitectura.

```sh
python3 scripts/setup_local.py
docker compose build app
docker compose up -d db
docker compose -f compose.yaml -f compose.demo.yaml --profile demo run --rm publisher
docker compose up -d app edge
```

Vista local: `http://127.0.0.1:18750`. Esta inicialización carga solo el documento
público, sin inventar ni importar expedientes privados. Las contraseñas se generan
localmente y no se muestran. El script conserva secretos y `.env` preexistentes;
una instalación anterior debe actualizar su etiqueta de imagen explícitamente.

Para un servidor, configurar `SITE_DOMAIN`, DNS y TCP 80/443, y usar:

```sh
docker compose -f compose.yaml -f compose.public.yaml config --quiet
docker compose -f compose.yaml -f compose.public.yaml up -d
```

Solo Caddy publica puertos. API y PostgreSQL permanecen en redes internas. Se
mantienen HTTPS/HSTS, CSP, métodos de lectura, límite de peticiones, roles
separados, usuario sin root, raíz de solo lectura, imágenes por digest y
requisitos de producción por hash. No ejecutar `down -v` para actualizar: elimina
datos persistentes.

**Migración desde esquema 1 o 2:** antes de iniciar esta imagen, actualizar el documento
publicado al esquema 3 mediante importación legítima o el cargador del snapshot
público, según el tipo de instalación. No sustituir una base institucional por una
demo para actualizar la interfaz. Respaldar y verificar restauración antes de
cambiar los datos; conservar imagen y documento anteriores para volver atrás.

## Importación y nuevas ediciones

La captura del portal sigue siendo privada y manual. Con originales legítimos
excluidos de Git, definir `ISTEA_DATASET_VERSION` y `ISTEA_EXPECTED_COURSES` en
`.env`. El segundo debe provenir del recuento verificado del historial, no de una
suposición de que todos los relevamientos tendrán 39 cursos.

```sh
docker compose -f compose.yaml -f compose.import.yaml --profile import run --rm importer
```

Para generar una edición pública y sus artefactos en el entorno privado:

```sh
python app/normalize.py --private private --output data/public-snapshot.json \
  --dataset-version YYYY-MM-DD.1 --expected-courses N
python scripts/build_public_artifacts.py
python scripts/build_public_artifacts.py --check
```

`YYYY-MM-DD.1` y `N` son valores a sustituir. Revisar datos, nombres de materias,
privacidad y cambios de versión antes de publicar. Un cambio exclusivo de la web
no cambia la fecha de captura del portal.

## Pruebas reproducibles

Python 3.14 y Node 24; las dependencias de navegador son solo de desarrollo.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python -m unittest discover -s tests
python3 scripts/build_public_artifacts.py --check
npm ci --ignore-scripts
npm test
npx playwright install chromium
PYTHON=.venv/bin/python npm run test:browser
```

Con Chrome instalado puede usarse `BROWSER_EXECUTABLE_PATH` con su ejecutable.
Las 89 pruebas automatizadas incluyen 39 de Python, 13 de JavaScript y 37 de
navegador. Las pruebas de navegador levantan la aplicación real con un documento público
y conexión simulada a la base, exclusivamente en loopback. Comprueban carga,
fallos, reintento, filtros, recuentos pequeños, ausencia de CSV, detalle, texto
no confiable, móvil y navegación con cabecera fija. Las pruebas de normalización usan ejemplos sintéticos.
La suite automatizada no se conecta a OCI ni al portal. GitHub Actions repite
las comprobaciones y prueba autenticación TCP del lector con PostgreSQL nuevo.
`scripts/verify_public_site.mjs URL_HTTPS_AUTORIZADA` permite comprobar por separado
el sitio público desplegado y guardar capturas.

## Vista estática y respaldo

`proposal/` se genera desde la misma implementación de la aplicación, con
un snapshot público local. No hay una segunda implementación de cálculos o diseño.
Vista estática: `python3 -m http.server 3000 --bind 127.0.0.1 --directory proposal`.
Los cambios se realizan en `app/` y se propagan con el generador de artefactos.

La instalación operativa mantiene su respaldo externo cifrado, diario a las
04:15 de Buenos Aires y con restauración comprobada. Los componentes genéricos
están en [backup/](backup/README.md); sus accesos efectivos no se distribuyen.

## Derechos

Este portafolio personal no es un sitio oficial de ISTEA. El logo y la fotografía
se conservan como fueron aportados, con sus propios derechos. La publicación no
concede por sí sola una licencia abierta; no se añadió una sin decisión del titular.

## Encuestas

La API `GET /api/surveys` ofrece un conjunto independiente: 464 respuestas de 18 planillas, entre 2024 y 2026. Hay 258 presentaciones, 102 cierres y 104 solicitudes a Red Hat. El filtro es por año de respuesta y no cambia las estadísticas de cursos. Las escalas anteriores y descriptivas se muestran por separado; Red Hat representa solicitudes, sin inferir cuentas o certificaciones. Ver [método e importación](docs/ENCUESTAS.md).

La importación administrativa usa `scripts/import_surveys.py`, una captura privada y el secreto del propietario en un contenedor transitorio. Es transaccional e idempotente y conserva fuentes, preguntas, respuestas y respuestas a preguntas en `archive`; la web sólo lee el agregado validado de `published.surveys`. No subir capturas, XLSX originales, correos ni textos de estudiantes al repositorio. La demo estática usa exactamente el mismo agregado, código y estilos del sitio.
