"""Offline scoring jobs. Only the dedicated operator process can start a container."""
from datetime import datetime, timezone
import secrets
import time

from fastapi import Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Table, Column, Integer, String, JSON, UniqueConstraint, ForeignKey, select, insert, update
from sqlalchemy.exc import IntegrityError

from external_adapters import ObservationInput, ScoreOutput, ArtifactManifest, catalog
from scoring_artifacts import digest


def define_tables(meta):
    jobs=Table('offline_evaluations',meta,Column('id',String(32),primary_key=True),
        Column('owner',String,nullable=False),Column('request_id',String(64),nullable=False),
        Column('status',String(16),nullable=False),Column('attempts',Integer,nullable=False),
        Column('lease',Integer,nullable=False),Column('claim',String(32)),
        Column('specification',JSON,nullable=False),Column('fingerprint',String(64),nullable=False),
        Column('result',JSON),Column('created',String,nullable=False),UniqueConstraint('owner','request_id'))
    pins=Table('adapter_pins',meta,Column('owner',String,primary_key=True),
        Column('name',String(64),primary_key=True),Column('version',String(64),primary_key=True),
        Column('digest',String(64),nullable=False),Column('manifest',JSON,nullable=False))
    reports=Table('report_requests',meta,Column('owner',String,primary_key=True),
        Column('request_id',String(64),primary_key=True),Column('report',Integer,ForeignKey('records.id'),nullable=False))
    return jobs,pins,reports


class Pin(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    sha256:str=Field(pattern=r'^[a-f0-9]{64}$')


class RequestKey(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    request_id:str=Field(pattern=r'^[a-zA-Z0-9_-]{12,64}$')


class Batch(RequestKey,Pin):
    observations:list[ObservationInput]=Field(min_length=1,max_length=64)


def approved(fingerprint):
    entry=next((e for e in catalog() if e['sha256']==fingerprint),None)
    if not entry: raise ValueError('No current operator approval for this exact manifest')
    return entry['manifest']


def authorize(user):
    if not user.account.startswith(('bittensor.','wallet.')):
        raise HTTPException(403,'A wallet session is required for isolated evaluations.')


def install_routes(router,identity):
    import api as a
    jobs,pins=a.offline_jobs,a.adapter_pins

    def enqueue(conn,user,key,spec):
        fingerprint=digest(spec)
        job=secrets.token_hex(16)
        try:
            with conn.begin_nested():
                conn.execute(insert(jobs).values(id=job,owner=user.name,request_id=key,
                    status='Queued',attempts=0,lease=0,specification=spec,fingerprint=fingerprint,
                    created=datetime.now(timezone.utc).isoformat()))
        except IntegrityError:
            prior=conn.execute(select(jobs).where(jobs.c.owner==user.name,jobs.c.request_id==key)).one()
            if prior.fingerprint!=fingerprint: raise HTTPException(409,'Request ID was already used for another input.')
            return {'id':prior.id,'status':prior.status}
        a.save(conn,user.name,'audit','Offline evaluation '+job+' queued by '+user.account)
        return {'id':job,'status':'Queued'}

    def checked(sha):
        try: return approved(sha)
        except (OSError,ValueError,TypeError) as error:
            raise HTTPException(409,'Approved artifact missing or incompatible.') from error

    @router.post('/external-adapters/pin')
    def pin(c:Pin,user=Depends(identity)):
        authorize(user)
        if user.role!='owner': raise HTTPException(403,'Workspace owner required.')
        manifest=checked(c.sha256)
        with a.db.begin() as conn:
            try:
                with conn.begin_nested():
                    conn.execute(insert(pins).values(owner=user.name,name=manifest['name'],
                        version=manifest['version'],digest=c.sha256,manifest=manifest))
                a.save(conn,user.name,'audit','Pinned '+c.sha256+' by '+user.account)
            except IntegrityError:
                existing=conn.execute(select(pins.c.digest).where(pins.c.owner==user.name,
                    pins.c.name==manifest['name'],pins.c.version==manifest['version'])).scalar()
                if existing!=c.sha256: raise HTTPException(409,'Version already pinned to a different digest.')
        return {'sha256':c.sha256}

    @router.post('/offline-evaluations',status_code=202)
    def submit(c:Batch,user=Depends(identity)):
        authorize(user)
        manifest=checked(c.sha256)
        observations=[r.model_dump() for r in c.observations]
        if len({r.miner for r in c.observations})!=len(observations):
            raise HTTPException(422,'Miner identifiers must be unique.')
        import json
        if len(json.dumps({'observations':observations}).encode())>65536:
            raise HTTPException(422,'Encoded batch exceeds the input limit.')
        a.consume(a.db,a.buckets,'offline',20)
        with a.db.begin() as conn:
            if not conn.execute(select(pins.c.name).where(pins.c.owner==user.name,pins.c.digest==c.sha256)).first():
                raise HTTPException(409,'Pin this version in the current workspace first.')
            return enqueue(conn,user,c.request_id,dict(manifest=manifest,sha256=c.sha256,
                observations=observations,engine='offline-batch/v1',policy='bounded-score/v1'))

    @router.get('/offline-evaluations')
    def history(limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0),user=Depends(identity)):
        authorize(user)
        with a.db.connect() as conn:
            return [dict(row) for row in conn.execute(select(jobs.c.id,jobs.c.status,jobs.c.created,
                jobs.c.attempts,jobs.c.specification,jobs.c.fingerprint,jobs.c.result)
                .where(jobs.c.owner==user.name).order_by(jobs.c.created.desc()).offset(offset).limit(limit)).mappings()]

    @router.post('/offline-evaluations/{key}/replay',status_code=202)
    def replay(key:str,c:RequestKey,user=Depends(identity)):
        authorize(user)
        a.consume(a.db,a.buckets,'offline',20)
        with a.db.begin() as conn:
            old=conn.execute(select(jobs).where(jobs.c.owner==user.name,jobs.c.id==key)).first()
            if not old: raise HTTPException(404,'Evaluation unavailable.')
            if (old.status!='Completed' or digest(old.specification)!=old.fingerprint
                    or old.result['sha256']!=digest(old.result['scores'])):
                raise HTTPException(409,'Original evidence unavailable or invalid.')
            checked(old.specification['sha256'])
            return enqueue(conn,user,c.request_id,{**old.specification,'replay_of':key,'expected':old.result['sha256']})

    @router.post('/offline-evaluations/{key}/cancel')
    def cancel(key:str,user=Depends(identity)):
        authorize(user)
        with a.db.begin() as conn:
            if not conn.execute(update(jobs).where(jobs.c.owner==user.name,jobs.c.id==key,
                    jobs.c.status.in_(['Queued','Running'])).values(status='Cancelled',claim=None)).rowcount:
                raise HTTPException(409,'No cancellable evaluation.')
            a.save(conn,user.name,'audit','Offline evaluation '+key+' cancelled by '+user.account)
        return {'status':'Cancelled'}


def work_once():
    import api as a
    import validator_sandbox as sandbox
    jobs=a.offline_jobs
    j=jobs.c
    claim=secrets.token_hex(16)
    now=int(time.time())
    ready=(j.status=='Queued')|((j.status=='Running')&(j.lease<=now))
    with a.db.begin() as conn:
        for key,owner in conn.execute(update(jobs).where(ready,j.attempts>=3)
                .values(status='Failed',claim=None,result={'error':'Retry limit reached'})
                .returning(j.id,j.owner)).all():
            a.save(conn,owner,'audit','Offline evaluation '+key+' exhausted its retries')
        job=conn.execute(select(jobs).where(ready,j.attempts<3).order_by(j.created)
                         .limit(1).with_for_update(skip_locked=True)).first()
        if not job: return False
        if not conn.execute(update(jobs).where(j.id==job.id,ready,j.attempts<3)
                .values(claim=claim,attempts=j.attempts+1,status='Running',lease=now+90)).rowcount:
            return True
        a.save(conn,job.owner,'audit','Started isolated evaluation '+job.id)
    owned=(j.id==job.id)&(j.status=='Running')&(j.claim==claim)
    def active():
        with a.db.connect() as conn:
            return conn.execute(select(j.id).where(owned)).first() is not None
    try:
        spec=job.specification
        if (digest(spec)!=job.fingerprint or spec['engine']!='offline-batch/v1'
                or spec['policy']!='bounded-score/v1' or approved(spec['sha256'])!=spec['manifest']):
            raise ValueError('Missing artifact or integrity failure')
        manifest=ArtifactManifest.model_validate(spec['manifest'])
        payload={'observations':spec['observations']}
        result=sandbox.execute(manifest.image_reference(),payload,still_owned=active)
        scores=ScoreOutput.model_validate(result).scores
        if len(scores)!=len(payload['observations']): raise ValueError('Unexpected score count')
        output={'scores':scores,'sha256':digest(scores),'mode':'isolated offline evaluation'}
        if 'expected' in spec: output['match']=output['sha256']==spec['expected']
        status='Completed'
    except sandbox.Cancelled:
        return True
    except Exception as error:
        status='Failed'
        output={'error':'Timeout' if isinstance(error,TimeoutError) else
                'Check image availability, operator approval, input integrity and score contract.',
                'category':type(error).__name__}
    with a.db.begin() as conn:
        if conn.execute(update(jobs).where(owned).values(status=status,result=output,claim=None)).rowcount:
            a.save(conn,job.owner,'audit','Offline evaluation '+job.id+' '+status)
    return True


if __name__=='__main__':
    import qa_sandbox
    import signal
    import threading
    import os
    if not os.getenv('TAOFORGE_VALIDATOR_REGISTRY') or not catalog():
        raise SystemExit('Provide a reviewed TAOFORGE_VALIDATOR_REGISTRY first.')
    qa_sandbox.main()
    stop=threading.Event()
    for sig in (signal.SIGINT,signal.SIGTERM): signal.signal(sig,lambda *_:stop.set())
    while not stop.is_set():
        if not work_once(): stop.wait(1)
