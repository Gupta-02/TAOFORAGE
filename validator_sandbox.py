"""Operator-only OCI execution primitive. External API execution remains disabled.

Requires a trusted Docker daemon. No host mounts, host networking, or caller flags.
Images must be approved by the operator and addressed by immutable digest.
"""
import json
import re
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass

IMAGE = re.compile(r'[a-z0-9][a-z0-9./:_-]*@sha256:[0-9a-f]{64}\Z')
MAX_OUTPUT = 1024 * 1024


@dataclass(frozen=True)
class ApprovedImage:
    image: str
    source_sha256: str
    contract: str = 'bounded-score/v1'

    def __post_init__(self):
        if (not (IMAGE.fullmatch(self.image) or re.fullmatch(r'sha256:[0-9a-f]{64}',self.image)) or not re.fullmatch(r'[0-9a-f]{64}',self.source_sha256)
                or self.contract!='bounded-score/v1'):
            raise ValueError('Invalid pinned validator artifact')


def command(image, name):
    return ['docker','run','--pull','never','--rm','--name',name,'--network','none','--read-only',
            '--no-healthcheck','--ipc','none','--label','taoforge.isolated=1',
            '--user','65534:65534','--cap-drop','ALL','--security-opt','no-new-privileges',
            '--pids-limit','32','--cpus','0.5','--memory','128m','--memory-swap','128m',
            '--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=16m','--log-driver','none',
            '--interactive',image.image]


class Cancelled(Exception):
    pass


def inspect_image(image):
    raw=subprocess.run(['docker','image','inspect',image.image],capture_output=True,
                       timeout=15,check=True).stdout
    descriptor=json.loads(raw)[0]
    if image.image!=descriptor['Id'] and image.image not in (descriptor.get('RepoDigests') or []):
        raise ValueError('Image digest mismatch')
    config=descriptor['Config']
    if config.get('Volumes') or descriptor.get('Os')!='linux':
        raise ValueError('Only Linux images without declared volumes are supported')
    if (config.get('Labels') or {}).get('taoforge.source')!=image.source_sha256:
        raise ValueError('Source fingerprint mismatch')
    return ApprovedImage(descriptor['Id'],image.source_sha256)


def execute(image, payload, timeout=15, still_owned=lambda:True):
    """Only call from an operator-controlled acceptance environment.

    The product does not enable this path until the deployment passes isolation tests.
    """
    image=inspect_image(image)
    data=json.dumps(payload,allow_nan=False).encode()
    if len(data)>65536: raise ValueError('Input exceeds limit')
    name='taoforge-validator-'+uuid.uuid4().hex
    process=subprocess.Popen(command(image,name),stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL)
    result=bytearray()
    def read():
        while len(result)<=MAX_OUTPUT:
            chunk=process.stdout.read(8192)
            if not chunk: break
            result.extend(chunk)
    reader=threading.Thread(target=read,daemon=True)
    reader.start()
    def write():
        try:
            process.stdin.write(data)
            process.stdin.close()
        except (BrokenPipeError,OSError):
            pass
    threading.Thread(target=write,daemon=True).start()
    try:
        deadline=time.monotonic()+min(timeout,30)
        check=0
        while process.poll() is None:
            if time.monotonic()>=check:
                if not still_owned(): raise Cancelled()
                check=time.monotonic()+.25
            if len(result)>MAX_OUTPUT: raise ValueError('Validator output exceeds limit')
            if time.monotonic()>=deadline: raise TimeoutError('Validator timed out')
            time.sleep(.05)
        reader.join(timeout=2)
        if reader.is_alive() or len(result)>MAX_OUTPUT: raise ValueError('Validator output exceeds limit')
        if process.returncode: raise ValueError('Validator execution failed (exit %d)'%process.returncode)
        return json.loads(result,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Non-finite output')))
    finally:
        if process.poll() is None: process.kill(); process.wait(timeout=5)
        # Killing the Docker client alone can leave the container running.
        subprocess.run(['docker','rm','--force',name],stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL,timeout=10,check=False)
