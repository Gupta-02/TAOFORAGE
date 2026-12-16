"""Bounded, process-local request metrics without request contents."""
import json
import logging
import threading
import time

logger=logging.getLogger('taoforge.requests')
lock=threading.Lock()
counts={'requests':0,'server_errors':0,'duration_seconds':0.0}


def record(method,route,status,elapsed):
    with lock:
        counts['requests']+=1
        counts['server_errors']+=int(status>=500)
        counts['duration_seconds']+=elapsed
    logger.info(json.dumps({'event':'http_request','method':method,'route':route,
                            'status':status,'duration_ms':round(elapsed*1000,2)}))


def snapshot():
    with lock: return dict(counts)


def install(app):
    @app.middleware('http')
    async def observe(request,call_next):
        started=time.monotonic(); status=500
        try:
            response=await call_next(request); status=response.status_code
            return response
        finally:
            route=getattr(request.scope.get('route'),'path','unmatched')
            record(request.method,route,status,time.monotonic()-started)
