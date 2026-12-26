"""Remove only disposable restore containers created by this backup service."""
import subprocess,json
r=subprocess.run(['/usr/bin/docker','ps','--all','--quiet','--filter','label=io.itenaccion.istea-backup.restore=true'],stdout=subprocess.PIPE,check=True)
for cid in r.stdout.decode().split():
    info=json.loads(subprocess.run(['/usr/bin/docker','inspect',cid],stdout=subprocess.PIPE,check=True).stdout)[0]
    if info['Name'].startswith('/istea-restore-') and info['Config']['Labels'].get('io.itenaccion.istea-backup.restore')=='true':
        subprocess.run(['/usr/bin/docker','rm','--force',cid],stdout=subprocess.DEVNULL,check=True)
