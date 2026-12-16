"""Run the browser acceptance suite against disposable local API/web processes."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parent
PYTHON=ROOT/'.venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')


def main():
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as logs:
        env={**os.environ,'DATABASE_URL':'sqlite:///'+(Path(tmp)/'qa.db').as_posix(),
             'TAOFORGE_API_ORIGIN':'http://127.0.0.1:18111',
             'TAOFORGE_WALLET_ORIGIN':'http://127.0.0.1:13100',
             'TAOFORGE_BROWSER_URL':'http://127.0.0.1:13100'}
        flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
        commands=[[str(PYTHON),'-m','uvicorn','api:app','--host','127.0.0.1','--port','18111'],
                  ['node','node_modules/next/dist/bin/next','dev','--webpack','-H','127.0.0.1','-p','13100']]
        children=[]
        try:
            for command in commands:
                children.append(subprocess.Popen(command,cwd=ROOT,env=env,stdout=logs,stderr=logs,creationflags=flags))
            for _ in range(180):
                try:
                    with urlopen(env['TAOFORGE_BROWSER_URL']+'/api/health',timeout=2) as response:
                        if response.status==200: break
                except OSError:
                    if any(child.poll() is not None for child in children): raise RuntimeError('Server exited')
                    time.sleep(.5)
            else: raise RuntimeError('Servers did not become ready')
            subprocess.run([sys.executable,'qa_trusted.py'],cwd=ROOT,env=env,check=True,timeout=180)
            subprocess.run(['node','qa_wallet.cjs'],cwd=ROOT,env=env,check=True,timeout=120)
            subprocess.run([sys.executable,'qa_queue_restart.py'],cwd=ROOT,env=env,check=True,timeout=120)
        except Exception:
            logs.seek(0); print(logs.read().decode(errors='replace')[-8000:].encode('ascii','replace').decode()); raise
        finally:
            for child in children:
                child.terminate()
                try: child.wait(timeout=10)
                except subprocess.TimeoutExpired: child.kill(); child.wait()


if __name__=='__main__': main()
