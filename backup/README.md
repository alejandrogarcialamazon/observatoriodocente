# Respaldo cifrado y restauración aislada

Componentes del respaldo utilizado por Observatorio Docente. Los accesos, claves,
configuración efectiva y recibos del laboratorio se conservan fuera del repositorio.

## Funcionamiento

`worker.py` se ejecuta en el host de backup, fuera de OCI. Verifica el punto de
montaje y UUID del disco ext4, obtiene `pg_dump -Fc` por SSH, cifra la copia con
GnuPG AES-256 y prueba su restauración en PostgreSQL temporal. Solo acepta la
generación cuando coinciden el hash del dump descifrado y los recuentos público
y privado. Conserva todas las generaciones; no aplica borrado automático.

Los archivos descifrados residen temporalmente en `/run/istea-backup` (tmpfs), con
permisos privados. La instancia de prueba usa `--network none`, ningún puerto ni
volumen productivo, recursos limitados y almacenamiento de PostgreSQL en memoria.
`cleanup.py` retira únicamente contenedores de prueba con nombre y etiqueta propios.

La instalación institucional verificada restauró **39 cursos, 990 inscripciones y
el archivo privado completo** desde una copia cifrada en otro host y arquitectura.
Esto no equivale a recuperar el sistema operativo o toda la infraestructura.

## Configuración de una instalación

Se necesita Linux con systemd, Python 3, Docker, OpenSSH, GnuPG y un disco de
respaldo ext4 montado. No ejecutar los ejemplos sin adaptar y verificar los destinos.

1. Instalar `worker.py` y `cleanup.py` en `/opt/istea-backup`, propiedad de root.
2. Crear `/etc/istea-backup` con modo 0700 y copiar `config.example.json` a
   `config.json`, modo 0600. Reemplazar UUID, rutas y destino SSH.
3. Generar la clave SSH dedicada **en el host de backup**. Mantener la privada
   en ese host (0600); registrar solo la pública en el servidor de origen.
4. Fijar `known_hosts` tras verificar la huella del servidor por un canal confiable.
   `ssh_host_alias` debe coincidir con el nombre de esa entrada verificada.
5. Registrar la pública con restricciones: origen de red autorizado, `restrict`
   y comando forzado que ejecute `export-oci.sh`. No conceder consola, forwarding,
   PTY ni elección de otra base. El único comando aceptado es `istea-backup-v1`.
6. Crear una clave aleatoria de cifrado en `passphrase_file`, 0600. Conservar una
   custodia independiente privada y comprobar su igualdad sin mostrar el secreto.
   No almacenarla en Git ni junto con los archivos cifrados del disco de backup.
7. Crear el destino, 0700, y adaptar `RequiresMountsFor` y `ReadWritePaths` en la
   unidad al **mismo disco y directorio** indicados en la configuración.
8. Instalar las unidades, verificar su sintaxis y ejecutar una primera copia.
   Habilitar el temporizador únicamente tras una restauración satisfactoria.

El ejemplo programa las **04:15 America/Argentina/Buenos_Aires** con
`Persistent=true`. No cambia otros planes de backup. El equipo de origen,
la VPN/conectividad y el disco deben estar disponibles; no se garantiza un RPO
de 24 horas cuando esas dependencias fallan.

```sh
sudo systemd-analyze verify /etc/systemd/system/istea-backup.service /etc/systemd/system/istea-backup.timer
sudo systemctl daemon-reload
sudo systemctl start istea-backup.service
sudo systemctl show istea-backup.service -p Result -p ExecMainStatus
sudo cat /var/lib/istea-backup/last-success.json
sudo systemctl enable --now istea-backup.timer
sudo systemctl list-timers istea-backup.timer
```

Un `oneshot` exitoso termina `inactive` con `Result=success`; el temporizador
debe quedar `active/enabled`. Revisar siempre la fecha del último éxito y
`last-run.json`: un recibo anterior no prueba una ejecución futura. No se incluye
una alerta externa de fallos.

La validación del worker corresponde al modo institucional con capturas reales
en `archive.snapshots`. El modo demo público no incluye ese archivo privado y
no sirve para acreditar su recuperación. Los dumps no contienen los roles
globales ni contraseñas: en un destino nuevo deben crearse roles y privilegios
según `scripts/init-db.sh`, restaurar primero en una base aislada con
`--no-owner --no-privileges`, verificar y recién después preparar la promoción.

No restaurar sobre producción para probar una copia. Una copia en otro host no
demuestra por sí sola separación geográfica.

## Encuestas (28/12/2026)

Si existe el módulo de encuestas, cada restauración también verifica el lote publicado, las fuentes y respuestas privadas, las respuestas a preguntas y la conciliación de respuestas únicas con el agregado público. El recibo incluye un digest del archivo de fuentes para compararlo con el origen. La ausencia del módulo en copias anteriores se admite sin inventar registros. Se conserva el horario y la política de retención existentes.
