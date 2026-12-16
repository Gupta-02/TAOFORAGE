"""Kill the production supervisor while its scoring child is active."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time


def test_supervised_worker_crash_recovers_once(tmp_path):
    root=Path(__file__).resolve().parent
    database=tmp_path/'supervised.db'; marker=tmp_path/'scoring'
    env={**os.environ,'DATABASE_URL':'sqlite:///'+database.as_posix()}
    def run(code):
        return subprocess.run([sys.executable,'-c',code],cwd=root,env=env,check=True,
                              capture_output=True,text=True,timeout=30).stdout
    draft=int(run('''
from fastapi.testclient import TestClient
from api import app
c=TestClient(app)
h={'Authorization':'Bearer '+c.post('/api/v1/guest').json()['token']}
config={'subnet':'SN 01','version':'Local simulation v1','scenario':'Cached response','quality':68}
k=c.post('/api/v1/assessments',headers=h,json=config).raise_for_status().json()['id']
c.post(f'/api/v1/assessments/{k}/queue',headers=h).raise_for_status()
print(k)
'''))
    # Pause inside the isolated scorer before returning any result to the worker.
    child_code=(f"import sys,time; from pathlib import Path; sys.path.insert(0,{str(root)!r}); "
                f"import trusted_scoring; from engine import Config; "
                f"Path({str(marker)!r}).touch(); time.sleep(4); "
                f"import runpy; runpy.run_path({str(root/'score_runner.py')!r},run_name='__main__')")
    worker_code=f'''
import assessment_worker as w
original=w.subprocess.Popen
def paused(args,**kwargs):
    return original([args[0],'-I','-c',{child_code!r}],**kwargs)
w.subprocess.Popen=paused
w.LEASE_SECONDS=2
w.work_once(supervise=True)
'''
    process=subprocess.Popen([sys.executable,'-c',worker_code],cwd=root,env=env)
    try:
        deadline=time.monotonic()+25
        while not marker.exists() and process.poll() is None and time.monotonic()<deadline: time.sleep(.05)
        assert marker.exists(),'Scoring child did not start'
    finally:
        if process.poll() is None: process.kill()
        process.wait(timeout=10)
    time.sleep(5)  # Let the detached test child finish and the lease expire.
    run('''
from assessment_worker import work_once
assert work_once(supervise=True)
assert not work_once(supervise=True)
''')
    with sqlite3.connect(database) as conn:
        status,attempts,run_id=conn.execute('SELECT status,attempts,run_id FROM assessment_jobs WHERE draft_id=?',(draft,)).fetchone()
        records=[i for i,data in conn.execute("SELECT id,data FROM records WHERE kind='run'")
                 if json.loads(data)['assessment']==draft]
    assert (status,attempts)==('Completed',2)
    assert records==[run_id]
