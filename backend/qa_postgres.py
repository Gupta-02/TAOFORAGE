"""Isolated PostgreSQL acceptance using installed PostgreSQL client/server binaries."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile

import psycopg
from psycopg.conninfo import make_conninfo


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        default=Path('C:/Program Files/PostgreSQL/17/bin')
        bindir=Path(os.environ.get('TAOFORGE_PG_BIN',str(default))) if os.name=='nt' else Path(os.environ.get('TAOFORGE_PG_BIN',str(Path(shutil.which('pg_config') or '/usr/bin/pg_config').parent)))
        def binary(name):
            path=bindir/(name+('.exe' if os.name=='nt' else ''))
            if not path.is_file(): raise RuntimeError('PostgreSQL binary missing: '+str(path))
            return str(path)
        def run(name,*args):
            return subprocess.run([binary(name),*args],check=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        data=root/'pgdata'
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
        run('initdb','-D',str(data),'-U','taoforge_test','-A','trust','--encoding=UTF8')
        run('pg_ctl','-D',str(data),'-l',str(root/'postgres.log'),'-o',f'-h 127.0.0.1 -p {port}','-w','start')
        try:
            uri=f'postgresql://taoforge_test@127.0.0.1:{port}/postgres'
            os.environ['DATABASE_URL']=uri.replace('postgresql://','postgresql+psycopg://',1)
            from fastapi.testclient import TestClient
            from sqlalchemy import select,func
            import api
            from assessment_worker import work_once
            with api.db.connect() as conn:
                print('PostgreSQL:',conn.exec_driver_sql('SELECT version()').scalar().split(',')[0])
            with TestClient(api.app) as client:
                token=client.post('/api/v1/guest').raise_for_status().json()['token']
                headers={'Authorization':'Bearer '+token}
                config={'subnet':'SN 01','version':'Local simulation v1','scenario':'Cached response','quality':68}
                for _ in range(4):
                    key=client.post('/api/v1/assessments',headers=headers,json=config).raise_for_status().json()['id']
                    client.post(f'/api/v1/assessments/{key}/queue',headers=headers).raise_for_status()
                with ThreadPoolExecutor(max_workers=4) as pool:
                    list(pool.map(lambda _:work_once(supervise=True),range(12)))
                with api.db.connect() as conn:
                    rows=conn.execute(select(api.assessment_jobs.c.status,api.assessment_jobs.c.run_id)).all()
                    assert len(rows)==4 and all(r.status=='Completed' for r in rows) and len({r.run_id for r in rows})==4
                    count=conn.execute(select(func.count()).select_from(api.records).where(api.records.c.kind=='run')).scalar_one()
                    assert count==4
            print('PASS PostgreSQL migrations and concurrent workers: four unique runs')
            archive=str(Path(tmp)/'backup.dump')
            run('pg_dump','--dbname',uri,'--format=custom','--file',archive)
            with psycopg.connect(uri,autocommit=True) as conn:
                conn.execute('CREATE DATABASE taoforge_restore')
            target=make_conninfo(uri,dbname='taoforge_restore')
            run('pg_restore','--dbname',target,archive)
            with psycopg.connect(target) as conn:
                assert conn.execute("SELECT count(*) FROM records WHERE kind='run'").fetchone()[0]==4
            print('PASS PostgreSQL backup and separate-database restore')
        finally:
            run('pg_ctl','-D',str(data),'-m','fast','-w','stop')


if __name__=='__main__': main()
