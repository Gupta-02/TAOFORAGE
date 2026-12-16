"""Run trusted OCI isolation probes. Does not enable external execution."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from validator_sandbox import ApprovedImage, execute, Cancelled


def main():
    root=Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        context=Path(tmp)
        for name in ('Dockerfile.sandbox-test','sandbox_probe.py'): shutil.copy(root/name,context/name)
        iid=context/'image-id'
        source=hashlib.sha256((context/'sandbox_probe.py').read_bytes()).hexdigest()
        subprocess.run(['docker','build','-q','--label','taoforge.source='+source,'--iidfile',str(iid),'-f',str(context/'Dockerfile.sandbox-test'),str(context)],check=True)
        image=ApprovedImage(iid.read_text().strip(),source)
        checks=execute(image,{})
        print(json.dumps(checks,indent=2))
        if not checks or not all(checks.values()): raise SystemExit('Isolation acceptance failed')
        assert execute(image,{'check':'tasks'})=={'pids_enforced':True}
        for case,exception,match,opts in [
            ('memory',ValueError,'exit 137',{}),('oversize',ValueError,'output exceeds',{}),
            ('invalid',json.JSONDecodeError,'Expecting',{}),('timeout',TimeoutError,'timed out',{'timeout':2}),
            ('timeout',Cancelled,'',{'still_owned':lambda:False})]:
            try: execute(image,{'check':case},**opts)
            except exception as error:
                if match not in str(error): raise
            else: raise AssertionError('Unexpected success: '+case)
            print('PASS',case,exception.__name__)
        print('PASS trusted isolation probe. External execution remains opt-in.')


if __name__=='__main__': main()
