# observatoriodocente

Estadísticas del recorrido docente de **Alejandro García Lamazon en ISTEA**.

**Sitio publicado:** [istea.itenaccion.com.ar](https://istea.itenaccion.com.ar/).

El historial relevado al 26/12/2026 comprende **39 cursos**, **990 inscripciones**
y **740 estudiantes únicos** entre 2020 y 2026. La aplicación permite filtrar por
año, materia y carrera/plan, consultar resultados y asistencia, explorar cada
curso y descargar un CSV con campos públicos.

![Sitio con identidad institucional](docs/sitio-con-logo-y-foto.jpg)

## Qué versión contiene

- `app/`: sitio actualmente publicado, con logo ISTEA y fotografía del docente.
- `proposal/`: rediseño compacto **preparado para revisión, todavía no publicado**.
- `data/public-snapshot.json`: conjunto agregado ya expuesto por el sitio público.
- `backup/`: copia cifrada y verificación de restauración en otro host.
- Docker Compose: PostgreSQL, FastAPI/Uvicorn y Caddy con HTTPS automático.

Este repositorio público no contiene las capturas originales de alumnos,
credenciales, cookies de sesión, claves SSH, contraseñas, dumps ni configuración
real de la infraestructura. Los ejemplos de despliegue requieren configuración
local. Publicar el código no cambia el sitio desplegado ni activa la propuesta.

## Ver la propuesta sin instalar dependencias

Abrir `proposal/index.html` con sus archivos de `assets/`, o servirla localmente:

```sh
python3 -m http.server 3000 --bind 127.0.0.1 --directory proposal
```

La propuesta usa datos agregados estáticos y funciona sin acceso al portal.
Introduce cabecera horizontal, mayor ancho de trabajo, tonos grafito/petróleo/ocre,
iconos SVG y una disposición más compacta de indicadores y gráficos.

![Propuesta visual, pendiente de publicación](docs/propuesta-visual.jpg)

## Ejecutar la aplicación con PostgreSQL

Requiere Docker Engine y Compose reciente con soporte de `!override` (Compose
2.24.4 o posterior). La imagen de la aplicación y el lock de dependencias están
preparados para **Linux ARM64 / CPython 3.14**, el destino de OCI. En otra
arquitectura hace falta emulación ARM64 o adaptar el lock y reconstruir.

```sh
python3 scripts/setup_local.py
docker compose build app
docker compose up -d db
docker compose -f compose.yaml -f compose.demo.yaml --profile demo run --rm publisher
docker compose up -d app edge
```

Vista local: `http://127.0.0.1:18750`. El modo demo carga únicamente el documento
público; **no inventa ni importa expedientes privados**.

Para publicar en un servidor, configurar `SITE_DOMAIN` en `.env`, apuntar el DNS,
verificar los puertos disponibles y permitir únicamente TCP 80/443 para Caddy:

```sh
docker compose -f compose.yaml -f compose.public.yaml config --quiet
docker compose -f compose.yaml -f compose.public.yaml up -d
```

PostgreSQL y la API permanecen sin puertos publicados. No ejecutar `down -v`
para actualizar: eliminaría los datos persistentes. El código no incluye un
despliegue automático desde GitHub.

## Datos originales y privacidad

La captura autenticada del portal y la importación institucional se realizan en
un entorno privado. `scripts/import_data.py` espera `private/historial.json` y
`private/detalles.json`; esos archivos están excluidos de Git y no se distribuyen.
El comando de importación, cuando se dispone legítimamente de los originales, es:

```sh
docker compose -f compose.yaml -f compose.import.yaml --profile import run --rm importer
```

`archive.snapshots` conserva las capturas originales. La identidad de la web solo
puede consultar `published.dashboard`, construido mediante una lista explícita
de campos. No se publican nombres, correos, códigos de estudiante, notas
individuales ni enlaces o claves de Classroom. En cohortes menores que 10 se
ocultan resultados y asistencia por curso. Véase [metodología](docs/METODOLOGIA.md).

Controles implementados: HTTPS/HSTS, CSP sin scripts inline, rutas de escritura
deshabilitadas, límite de solicitudes, raíz de la API de solo lectura, usuario sin
root, capacidades limitadas, redes internas, roles PostgreSQL separados, imágenes
base por digest y dependencias por hash. Son controles de reducción de riesgo;
no una garantía de seguridad absoluta ni de anonimización formal.

Las contraseñas se generan localmente sin mostrarse. `secrets/` tiene modo 0700;
sus archivos se montan solo en los servicios que los necesitan. La identidad
administrativa no se monta en la web. Nunca incluir originales o secretos en un PR.

## Copia de seguridad

En la instalación operativa hay una copia diaria cifrada fuera de la VM de OCI,
programada a las **04:15 de Buenos Aires**. Cada generación se descifra y restaura
en PostgreSQL temporal, sin red ni puertos, antes de aceptarse. La prueba inicial
recuperó 39 cursos, 990 inscripciones y el archivo privado completo.

Los archivos del repositorio son componentes y ejemplos; no contienen los accesos
ni la configuración efectiva del laboratorio. Ver [configuración del respaldo](backup/README.md).

## Comprobaciones

```sh
python3 -m unittest discover -s tests
python3 -m compileall -q app scripts backup
node --check app/static/app.js
node --check proposal/assets/app.js
```

El conjunto original permanece privado; las comprobaciones públicas no necesitan
datos personales. Los assets de identidad se conservan tal como fueron aportados.
Este es un portafolio personal, no un sitio oficial de ISTEA.

## Derechos

La publicación del repositorio no concede por sí sola una licencia abierta.
El logo de ISTEA y la fotografía tienen sus propios derechos; no se concede su
reutilización como identidad de terceros. No se añadió una licencia de código
sin una decisión expresa del titular.
