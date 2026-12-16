"""Regenerate the 54-capability matrix from the preserved audit and reviewed changes."""
from pathlib import Path
import re

root=Path(__file__).resolve().parent
original=(root/'TAOFORGE_PRE_REPAIR_AUDIT.md').read_text(encoding='utf8')
rows={}
for line in original.splitlines():
    if not re.match(r'^\| [A-Z]{2}-\d\d \|',line): continue
    cells=[part.strip() for part in line.strip('|').split('|')]
    key,name=cells[:2]; note=cells[-1]
    status=('C' if note.startswith('Completed and verified') else
            'U' if note.startswith('Implemented, untested') else
            'P' if note.startswith('Partial') else 'M')
    rows[key]=[name,status,note]

# Changes are bounded to the evidence in FEATURE_TEST_RESULTS.md.
changes={
 'FE-05':('C','Chrome controlled workflow, report PDF preview/download, reload and 390px overflow passed.'),
 'FE-06':('P','Embedded stake, role and inclusion views exist. Dedicated operations screens and transaction lifecycle remain incomplete.'),
 'BE-03':('P','Supervised deadlines, cancellation, persistent events and fenced commits added. SQLite supervisor-crash and PostgreSQL concurrent tests passed; active cancellation browser test pending.'),
 'DB-03':('P','Checksummed baseline migration tested on SQLite and PostgreSQL. Retention and multi-release upgrade drills remain.'),
 'DB-04':('C','qa_postgres.py passed on PostgreSQL 17.6 with four unique concurrent runs and pg_dump/pg_restore into a separate database.'),
 'BT-05':('C','qa_deployed_chain.py passed real Finney and testnet SDK metagraph and balance requests through a running Linux API.'),
 'BT-07':('P','Live finalized hyperparameters, weights and bonds passed on both networks. Snapshot comparison added; full historical/mechanism coverage remains unverified.'),
 'BT-09':('P','Testnet plan and finalized extrinsic inclusion check exist. Dispatch success and intended-call matching remain unverified; no signing or submission.'),
 'BT-10':('P','Live SDK stake/delegation reads passed on both networks. Stake/unstake submission and full valuation remain absent.'),
 'TS-04':('P','Account, validator, portfolio, price and trade reads and paging added. HTTP fixtures passed; live key unavailable.'),
 'WA-03':('P','On-chain role reads passed live. Account-change and disconnect handling added; real extension/device matrix remains unverified.'),
 'EN-06':('P','Archived declarative policies and original inputs restore with integrity checks. Interpreter changes and legacy missing artifacts cannot be restored.'),
 'SE-02':('C','Local OCI isolation passed on Docker Desktop with CPU, RAM, PID, filesystem, network, malformed output, timeout and cancellation checks. Target-host acceptance is separate.'),
 'EN-07':('P','Operator-approved OCI images run offline scoring with persisted results and version-pinned replay. Live traffic ingestion and general validator adapters remain incomplete.'),
 'WA-03':('P','On-chain roles passed live. Account-change, disconnect and chain-change handling exist. Real extension and device tests remain unverified.'),
 'SE-04':('P','Receipt checks include canonical block and finalized head, tested with HTTP fixtures. No live deployment or transaction was authorized.'),
 'TE-02':('P','Chrome controlled workflow, report preview/download, mobile overflow, simulated wallet selection and account-change invalidation, and queue restart passed. Broad browser coverage remains incomplete.'),
 'TE-03':('P','Live Finney and testnet SDK reads passed through a local API. Live TaoStats, actual wallet extensions and transactions remain unverified.'),
 'TE-04':('P','PostgreSQL concurrency and SQLite crash tests passed. Chrome overflow and serious accessibility checks passed at 390, 768, 1280 and 1440 pixels on three routes. Broad load coverage remains.'),
 'DE-02':('C','Local Docker Compose web, API, worker and PostgreSQL services were healthy on isolated port 13001. Target-host deployment acceptance is separate.'),
 'DE-03':('P','PostgreSQL backup/restore passed; process metrics, health and worker heartbeat added. Central monitoring and secret rotation remain.'),
}
for key,(status,note) in changes.items(): rows[key][1:]=[status,note]
assert len(rows)==54
labels={'C':'Completed and verified','U':'Implemented, untested','P':'Partial','M':'Missing'}
counts={s:sum(r[1]==s for r in rows.values()) for s in labels}
implementation=(counts['C']+counts['U']+.5*counts['P'])/54*100
verified=counts['C']/54*100
groups={'Frontend':['FE'],'Backend':['BE'],'Database':['DB'],'Bittensor':['BT'],
        'TaoStats':['TS'],'Wallet':['WA'],'Core engine':['EN'],'Security':['SE'],
        'Testing':['TE'],'Deployment':['DE'],'Documentation':['DO']}
table=['| ID | Capability | Status | Evidence or remaining limitation |','|---|---|---|---|']
for key,(name,status,note) in rows.items():
    table.append(f'| {key} | {name} | {labels[status]} | {note.replace("|","/")} |')
areas=['| Area | Capabilities | Implementation | Verified |','|---|---:|---:|---:|']
for name,prefix in groups.items():
    subset=[r for k,r in rows.items() if k[:2] in prefix]
    score=sum({'C':1,'U':1,'P':.5,'M':0}[r[1]] for r in subset)
    areas.append(f'| {name} | {len(subset)} | {100*score/len(subset):.1f}% | {100*sum(r[1]=="C" for r in subset)/len(subset):.1f}% |')
heading=(f'**Implementation {implementation:.1f}% · Verified {verified:.1f}%**\n\n'
         f'54 capabilities: {counts["C"]} completed and verified, {counts["U"]} implemented without current acceptance, '
         f'{counts["P"]} partial, {counts["M"]} missing.\n\n'
         'Implementation = (complete + untested + 0.5 × partial) / 54. '
         'Verified = complete / 54. Equal capability weights; these are audit estimates, not code coverage. '
         'Unchanged bounded capabilities retain evidence from the pre-repair audit.\n')
matrix='\n'.join(table)+'\n'
(root/'FEATURE_AUDIT.md').write_text('# TaoForge feature audit\n\n'+heading+'\n'+matrix,encoding='utf8')
report=('# TaoForge post-repair progress report\n\n'+heading+'\n## Area scores\n\n'+'\n'.join(areas)+
        '\n\n## Capability matrix\n\n'+matrix+'\n## Evidence and scope\n\n'
        'See [test results](FEATURE_TEST_RESULTS.md) for commands, failures and limits. '
        'The preserved [pre-repair audit](TAOFORGE_PRE_REPAIR_AUDIT.md) contains the original inventory. '
        'Live chain reads are read-only. Controlled scoring uses bundled policies. '
        'External execution is disabled until target-host isolation acceptance. '
        'No financial transactions or external deployments were performed.\n')
(root/'TAOFORGE_CODEX_PROGRESS_REPORT.md').write_text(report,encoding='utf8')
print(heading)
