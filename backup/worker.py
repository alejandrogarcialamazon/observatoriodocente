#!/usr/bin/python3
"""Pull, encrypt, restore-test and atomically accept a PostgreSQL backup in LAN."""
from pathlib import Path
from datetime import datetime, timezone
import fcntl,hashlib,json,os,shutil,subprocess,sys,tempfile,time,uuid

CONFIG=Path('/etc/istea-backup/config.json')
STATE=Path('/var/lib/istea-backup')
RUNTIME=Path('/run/istea-backup')

class BackupError(Exception):pass

def run(args,**kwargs):
    result=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=kwargs.pop('timeout',120),**kwargs)
    if result.returncode:
        # Command errors can contain private data. Do not forward stderr to logs.
        raise BackupError('command_failed:'+Path(args[0]).name+':'+str(result.returncode))
    return result.stdout

def atomic_json(path,data):
    temp=path.with_suffix(path.suffix+'.tmp')
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,'w') as out:
        json.dump(data,out,ensure_ascii=False,indent=2);out.flush();os.fsync(out.fileno())
    os.replace(temp,path)

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def gpg(cfg,params):
    return ['/usr/bin/gpg','--no-options','--batch','--yes','--no-tty','--no-symkey-cache',
            '--pinentry-mode','loopback','--homedir',str(RUNTIME/'gnupg'),
            '--passphrase-file',cfg['passphrase_file']]+params

def restore_test(cfg,ciphertext,expected_hash):
    clear=RUNTIME/'restore.dump'
    run(gpg(cfg,['--output',str(clear),'--decrypt',str(ciphertext)]))
    if sha(clear)!=expected_hash:raise BackupError('decrypted_hash_mismatch')
    password=RUNTIME/'restore-password'
    fd=os.open(password,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o444)
    with os.fdopen(fd,'w') as f:f.write(uuid.uuid4().hex+uuid.uuid4().hex)
    password.chmod(0o444)
    name='istea-restore-'+uuid.uuid4().hex[:12]
    created=False
    try:
        run(['/usr/bin/docker','run','--detach','--rm','--name',name,'--network','none',
             '--label','io.itenaccion.istea-backup.restore=true',
             '--memory','512m','--cpus','0.5','--pids-limit','128','--read-only',
             '--security-opt','no-new-privileges:true',
             '--tmpfs','/var/lib/postgresql:rw,size=268435456',
             '--tmpfs','/var/run/postgresql:rw,size=16777216','--tmpfs','/tmp:rw,size=16777216',
             '-e','POSTGRES_DB=istea_check','-e','POSTGRES_USER=restore_owner',
             '-e','POSTGRES_PASSWORD_FILE=/input/restore-password',
             '--mount',f'type=bind,src={clear},dst=/input/backup.dump,readonly',
             '--mount',f'type=bind,src={password},dst=/input/restore-password,readonly',cfg['postgres_image']])
        created=True
        for _ in range(60):
            check=subprocess.run(['/usr/bin/docker','exec',name,'pg_isready','-U','restore_owner','-d','istea_check'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5)
            if check.returncode==0:break
            time.sleep(1)
        else:raise BackupError('restore_postgres_not_ready')
        run(['/usr/bin/docker','exec','--user','0',name,'pg_restore','--exit-on-error','--no-owner',
             '--no-privileges','-U','restore_owner','-d','istea_check','/input/backup.dump'])
        query="""SELECT json_build_object(
          'public_courses',jsonb_array_length(p.document->'courses'),
          'archive_snapshots',(SELECT count(*) FROM archive.snapshots),
          'private_history_courses',jsonb_array_length(a.document->'history'->'courses'),
          'private_detail_courses',jsonb_array_length(a.document->'details'->'courses'),
          'enrollments',(p.document->'summary'->>'enrollments')::int)
          FROM published.dashboard p CROSS JOIN LATERAL
          (SELECT document FROM archive.snapshots ORDER BY id DESC LIMIT 1) a WHERE p.id=1;"""
        result=json.loads(run(['/usr/bin/docker','exec','--user','0','-i',name,'psql','-v','ON_ERROR_STOP=1',
            '-At','-U','restore_owner','-d','istea_check'],input=query.encode()).decode())
        survey_table=run(['/usr/bin/docker','exec','--user','0','-i',name,'psql','-At','-U','restore_owner','-d','istea_check'],input=b"SELECT to_regclass('archive.survey_publication') IS NOT NULL;").decode().strip()
        if survey_table=='t':
            survey_query="""SELECT json_build_object(
              'public_responses',(s.document->'coverage'->>'responses')::int,
              'private_responses',(SELECT count(*) FROM archive.survey_responses WHERE batch_id=b.batch_id),
              'unique_responses',(SELECT count(*) FROM archive.survey_responses WHERE batch_id=b.batch_id AND NOT duplicate),
              'sources',(SELECT count(*) FROM archive.survey_sources WHERE batch_id=b.batch_id),
              'answers',(SELECT count(*) FROM archive.survey_answers WHERE batch_id=b.batch_id),
              'source_digest',(SELECT md5(string_agg(source_id||sha256||document::text,'' ORDER BY source_id)) FROM archive.survey_sources WHERE batch_id=b.batch_id))
              FROM published.surveys s CROSS JOIN archive.survey_publication b WHERE s.id=1 AND b.id=1;"""
            survey=json.loads(run(['/usr/bin/docker','exec','--user','0','-i',name,'psql','-v','ON_ERROR_STOP=1','-At','-U','restore_owner','-d','istea_check'],input=survey_query.encode()).decode())
            if survey['public_responses']!=survey['unique_responses'] or survey['sources']<1 or survey['answers']<survey['private_responses']:
                raise BackupError('restored_survey_mismatch')
            result['surveys']=survey
        if not (result['public_courses']>0 and result['public_courses']==result['private_history_courses']==result['private_detail_courses'] and result['archive_snapshots']>=1):
            raise BackupError('restore_content_mismatch')
        return result
    finally:
        if created:
            subprocess.run(['/usr/bin/docker','rm','--force',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30)
        clear.unlink(missing_ok=True);password.unlink(missing_ok=True)

def backup():
    os.umask(0o077)
    cfg=json.loads(CONFIG.read_text())
    STATE.mkdir(mode=0o700,exist_ok=True);RUNTIME.mkdir(mode=0o700,exist_ok=True)
    lock=(STATE/'lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    started=datetime.now(timezone.utc).isoformat()
    atomic_json(STATE/'last-run.json',{'status':'running','started_at':started})
    stage=RUNTIME/'source.dump';partial=None
    (RUNTIME/'gnupg').mkdir(mode=0o700,exist_ok=True)
    try:
        mount=json.loads(run(['/usr/bin/findmnt','--json','--output','TARGET,UUID,FSTYPE','--target',cfg['mount']]).decode())['filesystems'][0]
        if mount['target']!=cfg['mount'] or mount['uuid']!=cfg['mount_uuid'] or mount['fstype']!='ext4':
            raise BackupError('backup_mount_not_expected_usb')
        destination=Path(cfg['destination'])
        if destination.is_symlink():raise BackupError('backup_destination_symlink')
        destination.mkdir(mode=0o700,exist_ok=True)
        if shutil.disk_usage(destination).free<512*1024*1024:raise BackupError('insufficient_usb_space')
        ssh=['/usr/bin/ssh','-F','/dev/null','-T','-o','BatchMode=yes','-o','IdentitiesOnly=yes',
             '-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=15','-o','ServerAliveInterval=15',
             '-o','ServerAliveCountMax=2','-o','HostKeyAlias='+cfg['ssh_host_alias'],
             '-o','UserKnownHostsFile='+cfg['known_hosts'],'-i',cfg['ssh_key'],
             cfg['ssh_target'],'istea-backup-v1']
        fd=os.open(stage,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as out:
            process=subprocess.Popen(ssh,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            size=0;deadline=time.monotonic()+120
            try:
                # ssh itself is bounded by keepalives and the service timeout.
                while True:
                    chunk=process.stdout.read(65536)
                    if not chunk:break
                    size+=len(chunk)
                    if size>cfg['max_dump_bytes'] or time.monotonic()>deadline:
                        raise BackupError('dump_limit_exceeded')
                    out.write(chunk)
                if process.wait(timeout=20)!=0:raise BackupError('ssh_export_failed')
            finally:
                if process.poll() is None:process.kill();process.wait(timeout=5)
            out.flush();os.fsync(out.fileno())
        if not 32<stage.stat().st_size<=cfg['max_dump_bytes'] or stage.open('rb').read(5)!=b'PGDMP':
            raise BackupError('invalid_pg_dump')
        plain_hash=sha(stage)
        generation=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]
        final=destination/('istea-'+generation+'.dump.gpg');partial=destination/(final.name+'.partial')
        run(gpg(cfg,['--cipher-algo','AES256','--compress-algo','none','--symmetric','--output',str(partial),str(stage)]))
        result=restore_test(cfg,partial,plain_hash)
        # Recheck media identity immediately before accepting a generation.
        checked=json.loads(run(['/usr/bin/findmnt','--json','--output','TARGET,UUID','--target',cfg['mount']]).decode())['filesystems'][0]
        if checked['uuid']!=cfg['mount_uuid']:raise BackupError('backup_mount_changed')
        with partial.open('rb') as f:os.fsync(f.fileno())
        encrypted_hash=sha(partial);encrypted_size=partial.stat().st_size
        os.replace(partial,final)
        receipt={'status':'success','started_at':started,'completed_at':datetime.now(timezone.utc).isoformat(),
            'generation':generation,'encrypted_file':final.name,'encrypted_bytes':encrypted_size,
            'encrypted_sha256':encrypted_hash,'dump_sha256':plain_hash,'dump_bytes':stage.stat().st_size,
            'restore_verified':True,'restore':result,'destination':str(destination),'retention':'keep_all',
            'transport':'SSH over laboratory VPN','encryption':'GnuPG AES256','restore_network':'none'}
        atomic_json(final.with_suffix(final.suffix+'.json'),receipt)
        atomic_json(STATE/'last-success.json',receipt);atomic_json(STATE/'last-run.json',receipt)
        dfd=os.open(destination,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(dfd)
        finally:os.close(dfd)
        print(json.dumps(receipt,ensure_ascii=False))
    except Exception as error:
        kind=str(error) if isinstance(error,BackupError) else type(error).__name__
        atomic_json(STATE/'last-run.json',{'status':'failed','started_at':started,'completed_at':datetime.now(timezone.utc).isoformat(),'error':kind})
        print(json.dumps({'status':'failed','error':kind}),file=sys.stderr)
        raise SystemExit(1)
    finally:
        stage.unlink(missing_ok=True)
        if partial:partial.unlink(missing_ok=True)
        (RUNTIME/'restore.dump').unlink(missing_ok=True)
        (RUNTIME/'restore-password').unlink(missing_ok=True)

if __name__=='__main__':backup()
