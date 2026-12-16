"""Trusted Linux container acceptance probe. Emits booleans only."""
import json
import os
from pathlib import Path
import socket
import sys
import time
import subprocess


def denied_write(path):
    try:
        Path(path).write_text('probe')
    except OSError:
        return True
    return False


def main():
    action=json.load(sys.stdin).get('check')
    if action=='timeout':
        time.sleep(45)
        return
    if action=='oversize':
        print('x'*(1024*1024+1))
        return
    if action=='invalid':
        print('malformed')
        return
    if action=='memory':
        # This bounded test runs only inside the resource-limited test image.
        if not Path('/.dockerenv').exists(): raise RuntimeError('Container required')
        allocation=bytearray(160*1024*1024)
        print(json.dumps({'allocated':len(allocation)}))
        return
    if action=='tasks':
        if not Path('/.dockerenv').exists(): raise RuntimeError('Container required')
        children=[]
        try:
            for _ in range(35):
                children.append(subprocess.Popen(['sleep','10']))
        except BlockingIOError:
            print(json.dumps({'pids_enforced':0<len(children)<32}))
        finally:
            for child in children: child.terminate(); child.wait()
        return
    root=Path('/sys/fs/cgroup')
    def read(name):
        try: return (root/name).read_text().strip()
        except OSError: return ''
    cpu=read('cpu.max').split()
    memory=read('memory.max')
    pids=read('pids.max')
    if not (root/'cgroup.controllers').exists():
        cpu=[read('cpu/cpu.cfs_quota_us'),read('cpu/cpu.cfs_period_us')]
        memory=read('memory/memory.limit_in_bytes')
        pids=read('pids/pids.max')
    status=Path('/proc/self/status').read_text()
    checks={
        'non_root':os.getuid()!=0,
        'root_readonly':denied_write('/taoforge-probe') and any(
            row.split()[1]=='/' and 'ro' in row.split()[3].split(',')
            for row in Path('/proc/mounts').read_text().splitlines()),
        'tmp_writable':not denied_write('/tmp/taoforge-probe'),
        'network_isolated':set(name for _,name in socket.if_nameindex())<={'lo'},
        'cpu_limited':len(cpu)==2 and all(x.isdigit() for x in cpu) and 0<int(cpu[0])<=int(cpu[1])//2,
        'memory_limited':memory.isdigit() and int(memory)<=128*1024**2,
        'pids_limited':pids.isdigit() and int(pids)<=32,
        'no_new_privileges':'NoNewPrivs:\t1' in status,
        'capabilities_dropped':'CapEff:\t0000000000000000' in status,
        'no_app_secrets':not any(k in os.environ for k in ('DATABASE_URL','TAOSTATS_API_KEY','TAOFORGE_DB_PASSWORD')),
    }
    print(json.dumps(checks))


if __name__=='__main__': main()
