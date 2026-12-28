# Actualización de la aplicación y del documento público

La web y PostgreSQL se mantienen en la VM existente. El proyecto temporal de
validación usa redes, volúmenes, contraseñas y nombres propios, con acceso HTTP
solo por loopback. Ninguna configuración SSH ni credencial real se distribuye.

## Secuencia de validación y actualización

1. Crear un respaldo externo mediante el servicio existente. Exigir finalización
   correcta y restauración aislada, no solo la presencia de un archivo de dump.
2. Guardar de forma privada el documento público anterior, fuentes/configuración
   anterior y una referencia de imagen que preserve exactamente la imagen activa.
3. Construir la imagen ARM64 con los digests y hashes del repositorio. Comparar
   las fuentes de la imagen probada con las que se van a desplegar.
4. En una base temporal, cargar el documento anterior, migrarlo al nuevo, ensayar
   su restitución y volver a migrar. Arrancar la aplicación y verificar permisos,
   raíz de solo lectura y aislamiento del rol lector.
5. Conciliar la captura original: la normalización local debe corresponder al
   archivo privado guardado en OCI. No volver a capturar ni reemplazar el archivo.
6. Aplicar exclusivamente el documento público mediante transacción, con bloqueo
   de fila y comprobación del digest esperado. Conservar una copia anterior 0600
   antes del UPDATE. Verificar que `archive.snapshots` permanezca intacto.
7. Recrear únicamente el servicio `app` con la imagen probada. Mantener PostgreSQL,
   proxy, volúmenes y otros servicios. Si falla, restituir documento/configuración
   e imagen anterior; no restaurar toda la VM ni otras aplicaciones.
8. Comprobar HTTPS desde Internet, estadísticas, filtros, prácticas, accesibilidad,
   ausencia de CSV y controles del contenedor. Generar y restaurar un respaldo
   externo nuevo. Retirar solo los recursos temporales de validación.

## Migrador administrativo

`compose.migration.yaml` monta el secreto del propietario exclusivamente en un
contenedor de una sola ejecución, sin puertos publicados. El sitio web conserva
únicamente su rol lector. El script no modifica tablas del archivo privado.

Preparar `private/rollback` con modo 0700, propiedad del UID/GID de importación.
Calcular el digest canónico del documento actualmente publicado usando `digest()`
de `scripts/migrate_public_snapshot.py`. Un digest distinto detiene la operación
para conciliar cambios concurrentes.

```sh
docker compose -f compose.yaml -f compose.public.yaml -f compose.migration.yaml \
  --profile migration run --rm --no-deps migrator \
  --expected-sha256 "$PREVIOUS_DIGEST" \
  --rollback-file /rollback/published-before.json
```

`PREVIOUS_DIGEST` debe provenir de la lectura verificada del documento anterior;
no sustituirlo por un hash supuesto. La base debe estar activa. El migrador rechaza
un documento nuevo inválido y nunca sobrescribe una copia de reversión existente.
Una repetición incierta exige conciliar estado, no ejecutar a ciegas.

Para revertir, validar el digest del documento guardado y el estado actual antes
de restituirlo con acceso administrativo. Luego iniciar la imagen anterior
conservada. La restauración del documento no modifica `archive.snapshots` ni
requiere eliminar volúmenes. Conservar el respaldo completo externo como
recuperación independiente.
