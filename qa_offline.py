"""Run a known benign quality scorer through real Docker and temporary API storage."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from fastapi.testclient import TestClient
from eth_account import Account
from eth_account.messages import encode_defunct


def main():
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        os.environ['DATABASE_URL']='sqlite:///'+(path/'qa.db').as_posix()
        os.environ['TAOFORGE_VALIDATOR_REGISTRY']=str(path/'catalog.json')
        from api import app,db
        from offline_jobs import work_once
        # Build both revisions before replay so the current release can change.
        manifests=[]
        for version in [1,2]:
            source='import json,sys\nrows=json.load(sys.stdin)["observations"]\nprint(json.dumps({"scores":[max(0,r["quality"]-'+str(version)+') for r in rows]}))'
            fingerprint=hashlib.sha256(source.encode()).hexdigest()
            dockerfile='FROM python:3.12-slim-bookworm\nLABEL taoforge.source='+fingerprint+'\nENTRYPOINT '+json.dumps(['python','-I','-c',source])
            image=subprocess.run(['docker','build','-q','-'],input=dockerfile.encode(),capture_output=True,check=True).stdout.decode().strip()
            manifests.append(dict(name='quality',version=str(version),source_sha256=fingerprint,image=image,provenance='TaoForge QA only'))
        (path/'catalog.json').write_text(json.dumps(manifests))
        with TestClient(app) as client:
            account=Account.create()
            origin={'Origin':os.getenv('TAOFORGE_WALLET_ORIGIN','http://127.0.0.1:3000')}
            def post(name,data,headers):
                return client.post('/api/v1/'+name,json=data,headers=headers).raise_for_status().json()
            ch=post('wallet/challenge',{'address':account.address},origin)
            sig=account.sign_message(encode_defunct(text=ch['message'])).signature
            token=post('wallet/verify',dict(address=account.address,nonce=ch['nonce'],signature='0x'+sig.hex()),origin)['token']
            h={'Authorization':'Bearer '+token}
            def get(name): return client.get('/api/v1/'+name,headers=h).raise_for_status().json()
            ids=[]
            for i,entry in enumerate(get('external-adapters')):
                pin={'sha256':entry['sha256']}
                post('external-adapters/pin',pin,h)
                job=post('offline-evaluations',dict(pin,request_id='test-request-'+str(i),
                    observations=[dict(miner=1,quality=70,submitted_metric=70,expected_query='a',answered_query='a')]),h)
                ids.append(job['id'])
                assert work_once()
                row=get('offline-evaluations')[0]
                assert row['status']=='Completed' and row['result']['scores']==[69-i],row
            post('offline-evaluations/'+ids[0]+'/replay',{'request_id':'test-replay-1'},h)
            assert work_once() and not work_once()
            assert get('offline-evaluations')[0]['result']['match']
            print('PASS signed wallet, two isolated image revisions, persisted scores and old-version replay.')
        db.dispose()


if __name__=='__main__': main()
