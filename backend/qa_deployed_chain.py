"""Read-only acceptance against an actual API process. No transactions or keys."""
import json
import os
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen


def main():
    with tempfile.TemporaryDirectory() as tmp:
        env={**os.environ,'DATABASE_URL':'sqlite:///'+os.path.join(tmp,'api.db').replace('\\','/')}
        flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
        server=subprocess.Popen([sys.executable,'-m','uvicorn','api:app','--host','127.0.0.1','--port','18110'],
                                env=env,creationflags=flags)
        def get(path):
            with urlopen('http://127.0.0.1:18110/api/v1/'+path,timeout=30) as response:
                return json.load(response)
        try:
            for _ in range(100):
                try:
                    health=get('health'); break
                except OSError:
                    if server.poll() is not None: raise RuntimeError('API exited')
                    time.sleep(.2)
            else: raise RuntimeError('API did not start')
            assert health['dependencies']['bittensor']['status']=='installed',health
            for network in ('finney','test'):
                graph=get(f'chain/{network}/subnets/1/metagraph')
                assert graph['network']==network and graph['status']=='finalized' and graph['neurons']
                address=graph['neurons'][0]['coldkey']
                balance=get(f'chain/{network}/balances/{address}')
                assert balance['network']==network and balance['balance']['unit']=='RAO'
                print(f"PASS {network}: API returned {len(graph['neurons'])} neurons at {graph['block_number']}; "
                      f"balance at {balance['block_number']}",flush=True)
                for view in ('hyperparameters','weights','bonds'):
                    data=get(f'chain/{network}/subnets/1/intelligence?view={view}')
                    assert data['network']==network and data['status']=='finalized'
                    print(f"PASS {network}: {view} at {data['block_number']}",flush=True)
                portfolio=get(f'chain/{network}/portfolios/{address}')
                assert portfolio['network']==network and 'stakes' in portfolio and 'delegations' in portfolio
                print(f"PASS {network}: stake and delegation reads",flush=True)
                roles=get(f'chain/{network}/identity/{address}')
                assert roles['network']==network and 'hotkey_owner' in roles
                print(f"PASS {network}: on-chain identity relationships",flush=True)
        finally:
            server.terminate()
            try: server.wait(timeout=10)
            except subprocess.TimeoutExpired: server.kill(); server.wait()


if __name__=='__main__': main()
