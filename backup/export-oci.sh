#!/bin/sh
# Forced command for the dedicated laboratory backup key.
set -eu
case "${SSH_ORIGINAL_COMMAND:-}" in
  istea-backup-v1) ;;
  *) exit 64 ;;
esac
exec /usr/bin/docker exec istea-docencia-db-1 pg_dump -U istea_owner -d istea -Fc
