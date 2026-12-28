#!/bin/sh
# Run inside the disposable PostgreSQL service as postgres, with no secret output.
set -eu
umask 077
passfile=$(mktemp /tmp/istea-reader-check.XXXXXX)
trap 'rm -f "$passfile"' EXIT HUP INT TERM
password=$(cat /run/secrets/reader_password)
printf '127.0.0.1:5432:istea:istea_reader:%s\n' "$password" > "$passfile"
unset password
PGPASSFILE="$passfile" psql -X -w -h 127.0.0.1 -U istea_reader -d istea -v ON_ERROR_STOP=1 -At <<'SQL'
SELECT CASE WHEN current_user='istea_reader'
 AND has_schema_privilege(current_user,'published','USAGE')
 AND has_table_privilege(current_user,'published.dashboard','SELECT')
 AND has_table_privilege(current_user,'published.surveys','SELECT')
 AND NOT has_table_privilege(current_user,'published.surveys','UPDATE')
 AND NOT has_schema_privilege(current_user,'archive','USAGE')
 AND NOT has_table_privilege(current_user,'published.dashboard','UPDATE')
 THEN 'PASS: reader authentication and isolated privileges' ELSE 'FAIL' END;
SQL
