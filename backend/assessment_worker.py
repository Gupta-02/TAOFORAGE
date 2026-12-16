"""Durable worker for bounded, built-in assessment configurations."""
import logging
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import signal
import threading
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import and_, or_, select, update, insert

from api import assessment_jobs, db, execute_run, load_draft, Config, log_job, validate_adapter, wallet_events, wallet_alert_rules, wallet_alerts

LEASE_SECONDS = 120
MAX_ATTEMPTS = 3
EVENT_MAX_ATTEMPTS = 5
EXECUTION_SECONDS = 60
logger = logging.getLogger(__name__)
stopping = threading.Event()

def wallet_event_once(now=None, worker_id=None):
    """Claim and atomically evaluate one wallet event; returns whether work occurred."""
    now=int(time.time()) if now is None else now; worker_id=worker_id or secrets.token_hex(8); events=wallet_events.c
    claimable=and_(or_(events.status=='pending',and_(events.status=='processing',events.lease_until<=now)),events.attempts<EVENT_MAX_ATTEMPTS)
    with db.begin() as conn:
        row=conn.execute(select(wallet_events).where(claimable).order_by(events.id).limit(1).with_for_update(skip_locked=True)).mappings().first()
        if not row:return False
        changed=conn.execute(update(wallet_events).where(events.id==row['id'],claimable).values(status='processing',worker_id=worker_id,lease_until=now+LEASE_SECONDS,attempts=events.attempts+1)).rowcount
        if not changed:return True
        event=dict(row); event['attempts']=row['attempts']+1
        try:
            from risk_intelligence import evaluate_alert_rule
            rules=conn.execute(select(wallet_alert_rules).where(wallet_alert_rules.c.owner==event['owner'],wallet_alert_rules.c.address==event['address'],wallet_alert_rules.c.category==event['category'],wallet_alert_rules.c.enabled==1)).mappings()
            for rule in rules:
                match=evaluate_alert_rule(dict(rule),{'category':event['category'],'value':event['payload'].get('value',0),'event_id':event['event_id'],'source':event['classification']})
                if match:
                    try: conn.execute(insert(wallet_alerts).values(owner=event['owner'],address=event['address'],category=event['category'],title=match['title'],message=match['message'],source=match['source'],reference=match.get('reference'),read=0,created=datetime.now(timezone.utc).isoformat(),dedupe_key=match['dedupe_key']))
                    except Exception: pass
            conn.execute(update(wallet_events).where(events.id==event['id']).values(status='processed',processed=datetime.now(timezone.utc).isoformat(),lease_until=None,worker_id=None,error=None))
        except Exception as error:
            status='terminal_failure' if event['attempts']>=EVENT_MAX_ATTEMPTS else 'retryable_failure'
            conn.execute(update(wallet_events).where(events.id==event['id']).values(status=status,error=type(error).__name__,lease_until=None,worker_id=None))
    return True


class ExecutionCancelled(Exception):
    pass


def run_bundled(config, still_owned, timeout=EXECUTION_SECONDS):
    """Supervise a fresh process. This is a timeout boundary for bundled code only."""
    environment = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'PATH', 'LANG') if k in os.environ}
    with tempfile.TemporaryFile() as output:
        child = subprocess.Popen([sys.executable, '-I', str(Path(__file__).with_name('score_runner.py'))],
                                 stdin=subprocess.PIPE, stdout=output, stderr=subprocess.DEVNULL,
                                 env=environment)
        try:
            child.stdin.write(config.model_dump_json().encode())
            child.stdin.close()
            deadline = time.monotonic() + timeout
            while child.poll() is None:
                if not still_owned():
                    raise ExecutionCancelled()
                if time.monotonic() >= deadline:
                    raise TimeoutError('Assessment exceeded its wall-clock limit')
                time.sleep(.1)
            if child.returncode:
                raise RuntimeError('Scoring process failed')
            output.seek(0)
            data = output.read(1048577)
            if len(data) > 1048576:
                raise RuntimeError('Scoring output exceeded its limit')
            return json.loads(data)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=10)


def work_once(now=None, supervise=False):
    now = int(time.time()) if now is None else now
    jobs = assessment_jobs.c
    expired = and_(jobs.status == "Running", jobs.lease_until <= now)
    claimable = and_(or_(jobs.status == "Queued", expired), jobs.attempts < MAX_ATTEMPTS)
    claim = secrets.token_hex(16)
    with db.begin() as conn:
        exhausted = conn.execute(update(assessment_jobs).where(expired, jobs.attempts >= MAX_ATTEMPTS)
                     .values(status="Failed", error="Worker lease expired after maximum attempts", claim=None)
                     .returning(jobs.draft_id)).scalars().all()
        for draft_id in exhausted: log_job(conn,draft_id,'Maximum recovery attempts exhausted')
        key = conn.execute(select(jobs.draft_id).where(claimable)
                           .order_by(jobs.draft_id).limit(1).with_for_update(skip_locked=True)).scalar()
        if key is None:
            return False
        changed = conn.execute(update(assessment_jobs).where(jobs.draft_id == key, claimable)
                               .values(status="Running", claim=claim, lease_until=now + LEASE_SECONDS,
                                       attempts=jobs.attempts + 1))
        if not changed.rowcount:
            return True
        log_job(conn,key,'Claimed by worker')

    owned = and_(jobs.draft_id == key, jobs.claim == claim, jobs.status == "Running")
    try:
        computed = None
        if supervise:
            with db.connect() as conn:
                owner = conn.execute(select(jobs.owner).where(owned)).scalar_one()
                config = Config(**load_draft(conn, owner, key)['config'])
                validate_adapter(conn, owner, config)
            next_renewal=time.monotonic()+LEASE_SECONDS/3
            def still_owned():
                nonlocal next_renewal
                with db.begin() as conn:
                    if time.monotonic()>=next_renewal:
                        next_renewal=time.monotonic()+LEASE_SECONDS/3
                        return bool(conn.execute(update(assessment_jobs).where(owned)
                            .values(lease_until=int(time.time())+LEASE_SECONDS)).rowcount)
                    return conn.execute(select(jobs.draft_id).where(owned)).scalar() is not None
            computed = run_bundled(config, still_owned)
        with db.begin() as conn:
            # Fence stale workers and hold the claim until the result commits.
            if not conn.execute(update(assessment_jobs).where(owned).values(claim=claim)).rowcount:
                return True
            owner = conn.execute(select(jobs.owner).where(owned)).scalar_one()
            draft = load_draft(conn, owner, key)
            if supervise:
                run_id = execute_run(conn, owner, Config(**draft["config"]), key, computed=computed)
            else:
                run_id = execute_run(conn, owner, Config(**draft["config"]), key)
            conn.execute(update(assessment_jobs).where(owned)
                         .values(status="Completed", run_id=run_id, claim=None))
            log_job(conn,key,'Completed')
    except ExecutionCancelled:
        pass
    except Exception as error:
        logger.error("Assessment job %d failed (%s)", key, type(error).__name__)
        with db.begin() as conn:
            if isinstance(error,OSError) and not isinstance(error,TimeoutError):
                if conn.execute(update(assessment_jobs).where(owned,jobs.attempts<MAX_ATTEMPTS)
                        .values(status='Queued',claim=None,lease_until=0)).rowcount:
                    log_job(conn,key,'Scorer process unavailable. Retry queued.')
                    return True
            reason='Assessment timed out' if isinstance(error,TimeoutError) else 'Assessment execution failed'
            changed = conn.execute(update(assessment_jobs).where(owned)
                         .values(status="Failed", error=reason, claim=None))
            if changed.rowcount: log_job(conn,key,reason)
    return True


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for sig in (signal.SIGINT,signal.SIGTERM):
        signal.signal(sig,lambda *_: stopping.set())
    while not stopping.is_set():
        heartbeat = Path(os.getenv('TAOFORGE_WORKER_HEARTBEAT') or
                         Path(tempfile.gettempdir()) / 'taoforge-worker-heartbeat')
        heartbeat.touch()
        if not work_once(supervise=True):
            stopping.wait(1)
