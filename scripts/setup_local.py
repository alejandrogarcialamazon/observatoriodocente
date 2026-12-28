"""Create local secrets without printing them or committing configuration."""
from pathlib import Path
import os,secrets
root=Path(__file__).resolve().parents[1]
for name in ['private','secrets']:
    directory=root/name
    if directory.is_symlink():raise SystemExit('Refusing symlink: '+name)
    directory.mkdir(mode=0o700,exist_ok=True);directory.chmod(0o700)
for name in ['owner_password','reader_password']:
    path=root/'secrets'/name
    if path.is_symlink():raise SystemExit('Refusing secret symlink')
    if not path.exists():
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o444)
        with os.fdopen(fd,'w') as output:output.write(secrets.token_urlsafe(48)+'\n')
    path.chmod(0o444)
env=root/'.env'
if not env.exists():
    env.write_text('SITE_DOMAIN=docencia.example.org\nISTEA_APP_IMAGE=istea-docencia-app:20261228-surveys2\n'
        +'ISTEA_DATASET_VERSION=2026-12-28.1\nISTEA_EXPECTED_COURSES=39\n'
        +f'IMPORT_UID={os.getuid()}\nIMPORT_GID={os.getgid()}\n');env.chmod(0o600)
(root/'scripts/init-db.sh').chmod(0o755)
print('Local configuration prepared; existing secrets preserved. No secret values printed.')
