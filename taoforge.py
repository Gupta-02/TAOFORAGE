"""CLI for the local TaoForge API."""
import argparse
import json
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from taoforge_sdk import request


def parser():
    cli=argparse.ArgumentParser(prog="taoforge")
    commands=cli.add_subparsers(dest="command",required=True)
    subnet=commands.add_parser("subnet").add_subparsers(dest="action",required=True)
    subnet.add_parser("list")
    subnet.add_parser("discover").add_argument("--network",choices=["finney","test"],default="finney")
    register=subnet.add_parser("register")
    register.add_argument("netuid",type=int)
    register.add_argument("--network",choices=["finney","test"],default="finney")
    validator=commands.add_parser("validator").add_subparsers(dest="action",required=True)
    for action in ("register","validate"):
        cmd=validator.add_parser(action)
        cmd.add_argument("network",choices=["finney","test"])
        cmd.add_argument("netuid",type=int)
        cmd.add_argument("version",choices=["Local simulation v1","Quality cap v2","Trusted scorer v1","Trusted scorer v2"])
    assess=commands.add_parser("assess").add_subparsers(dest="action",required=True)
    assess.add_parser("create").add_argument("config",type=Path)
    assess.add_parser("run").add_argument("target",help="Draft ID or JSON configuration file")
    assess.add_parser("status").add_argument("id",type=int)
    commands.add_parser("findings").add_subparsers(dest="action",required=True).add_parser("list")
    commands.add_parser("replay").add_argument("id",type=int)
    commands.add_parser("verify").add_argument("id",type=int,help="Mitigation ID")
    report=commands.add_parser("report").add_subparsers(dest="action",required=True)
    export=report.add_parser("export")
    export.add_argument("id",type=int)
    export.add_argument("output",type=Path)
    export.add_argument("--format",choices=["pdf","json"],default="json")
    return cli


def read_config(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def main():
    a=parser().parse_args()
    try:
        body=None
        if a.command=="subnet":
            path="subnets"
            if a.action=="discover": path+="/discovery?network="+a.network
            if a.action=="register": body={"netuid":a.netuid,"network":a.network}
        elif a.command=="validator":
            path=f"subnets/{a.network}/{a.netuid}/validators"
            if a.action=="validate": path+="/validate"
            body={"version":a.version}
        elif a.command=="assess":
            if a.action=="create": path="assessments";body=read_config(a.config)
            elif a.action=="status": path=f"assessments/{a.id}"
            elif a.target.isdigit(): path=f"assessments/{int(a.target)}/run";body={}
            else: path="run";body=read_config(a.target)
        elif a.command=="findings": path="findings"
        elif a.command=="replay": path=f"replay/{a.id}";body={}
        elif a.command=="verify": path=f"mitigations/{a.id}/verify";body={}
        else:
            data=request(f"reports/{a.id}?format={a.format}")
            with a.output.open("xb") as output: output.write(data)
            return 0
        print(request(path,body).decode())
    except HTTPError as error:
        print(f"TaoForge API returned HTTP {error.code}.",file=sys.stderr)
        return 1
    except (URLError,ValueError,OSError) as error:
        print(f"TaoForge request failed: {error}",file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
