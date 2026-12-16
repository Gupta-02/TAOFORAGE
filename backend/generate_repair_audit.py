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
 'FE-01':('C','Chrome checked landing links, FAQ, workflow tabs and all nine preview buttons. Preview navigation was fixed to open its matching route.'),
 'FE-02':('C','Chrome verified dark, light and system theme controls, persistence after reload, and system-mode response to dark and light OS preferences.'),
 'FE-04':('C','Chrome loaded public testnet discovery, filtered an empty search, opened SN1 finalized metagraph and exported JSON.'),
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
 'TE-02':('P','Chrome controlled workflow, all preview/workspace navigation, baseline and result controls, report preview/exports, mobile menu, simulated wallet selection, queue restart and live public discovery passed. Full external integration control matrix remains incomplete.'),
 'TE-03':('P','Live Finney and testnet SDK reads passed through a local API. Live TaoStats, actual wallet extensions and transactions remain unverified.'),
 'TE-04':('P','PostgreSQL concurrency and SQLite crash tests passed. Chrome overflow and serious accessibility checks passed at 390, 768, 1280 and 1440 pixels on three routes. Broad load coverage remains.'),
 'DE-02':('C','Local Docker Compose web, API, worker and PostgreSQL services were healthy on isolated port 13001. Target-host deployment acceptance is separate.'),
 'DE-03':('P','PostgreSQL backup/restore passed; process metrics, health and worker heartbeat added. Central monitoring and secret rotation remain.'),
 'DO-02':('C','Local root Git commit 503fec3 established a tracked source baseline. There is no configured remote or hosted workflow evidence.'),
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
copay=[
 ('CP-01','Live resource catalog','C','Deployed API returned 45 CoPay testnet resources; browser rendered the catalog; CoPay contract tests passed.'),
 ('CP-02','Resource search and filters','P','Search, category filter and 30-item page limit exist; full browser pagination and filter acceptance remain.'),
 ('CP-03','Validated read-only quotes','C','Live testnet returned two payment rails; deployed browser displayed the quote and stated no purchase was made.'),
 ('CP-04','Public account and ledger view','P','Public account read and credit summary work; complete purchase history UI is absent.'),
 ('CP-05','Public books and MCP discovery','C','Live testnet returned public books and five MCP tool definitions; no MCP research execution is claimed.'),
 ('CP-06','Paid-fetch authorization','M','No wallet-signed purchase authorization or spending policy is implemented.'),
 ('CP-07','Paid fetch execution','M','Disabled by default; no payment was made or paid response fetched.'),
 ('CP-08','Shared-purchase reuse','M','Quote describes reuse eligibility but TaoForge does not execute or persist a reuse.'),
 ('CP-09','Research agent and history','P','Authenticated read-only planning searches live catalog, saves free quote provenance, and isolates workspace history. Paid data synthesis and MCP execution remain absent.'),
 ('CP-10','Payment verification and spending limits','M','No x402 verification or local spending ledger is implemented.'),
]
cp_counts={s:sum(row[2]==s for row in copay) for s in labels}
wallet_tx=[
 ('WX-01','EVM extension detection and connection','P','EIP-6963 and injected-provider flows passed simulations; real extension matrix remains unverified.'),
 ('WX-02','Bittensor wallet detection and connection','P','Injected SS58 wallet path exists; real extension compatibility remains unverified.'),
 ('WX-03','EVM signature challenge and replay protection','P','Challenge/verify tests pass; real wallet signature acceptance remains unverified.'),
 ('WX-04','Bittensor signature challenge and replay protection','P','SS58 challenge/verify exists; real wallet acceptance remains unverified.'),
 ('WX-05','Account switching, disconnect and reconnection','P','Simulated account-change invalidation passed; real device/extension switching remains unverified.'),
 ('WX-06','TAO/alpha balance and portfolio','P','Read-only chain views exist; complete multi-account portfolio UI and history remain.'),
 ('TX-01','TAO transfer lifecycle','M','No wallet-side signing, broadcast and verified receipt workflow.'),
 ('TX-02','Stake lifecycle','M','Read-only stake data exists; no signed stake transaction flow.'),
 ('TX-03','Unstake lifecycle','M','No signed unstake transaction flow.'),
 ('TX-04','Delegate lifecycle','M','Read-only delegation data exists; no signed delegate transaction flow.'),
 ('TX-05','Undelegate lifecycle','M','No signed undelegate transaction flow.'),
 ('TX-06','Subnet alpha operations','M','No complete signed alpha operation workflow.'),
 ('TX-07','Registration and validator operations','P','Testnet registration plans and inclusion reads exist; signing, dispatch matching and verified completion remain.'),
 ('TX-08','Weight-setting operations','M','No approved signed weight-setting flow.'),
 ('TX-09','Base Sepolia report attestation','P','Preparation and receipt fixtures exist; live deployment and authorized transaction remain unverified.'),
]
wx_counts={s:sum(row[2]==s for row in wallet_tx) for s in labels}
expanded_n=54+len(copay)+len(wallet_tx)
expanded_implementation=(counts['C']+counts['U']+.5*counts['P']+cp_counts['C']+cp_counts['U']+.5*cp_counts['P']+wx_counts['C']+wx_counts['U']+.5*wx_counts['P'])/expanded_n*100
expanded_verified=(counts['C']+cp_counts['C']+wx_counts['C'])/expanded_n*100
expanded=(f'**Expanded inventory including CoPay, wallets and transactions: {expanded_n} capabilities · {expanded_implementation:.1f}% implemented · {expanded_verified:.1f}% verified.** '
          f'CoPay adds {cp_counts["C"]} complete, {cp_counts["P"]} partial and {cp_counts["M"]} missing; '
          f'wallet/transaction expansion adds {wx_counts["C"]} complete, {wx_counts["P"]} partial and {wx_counts["M"]} missing. '
          'The preserved 54-capability baseline above remains directly comparable to the 16 December acceptance report.\n')
cp_table='| ID | CoPay capability | Status | Evidence or limitation |\n|---|---|---|---|\n'+'\n'.join(
    f'| {key} | {name} | {labels[status]} | {note} |' for key,name,status,note in copay)+'\n'
wx_table='| ID | Wallet or transaction capability | Status | Evidence or limitation |\n|---|---|---|---|\n'+'\n'.join(
    f'| {key} | {name} | {labels[status]} | {note} |' for key,name,status,note in wallet_tx)+'\n'
matrix='\n'.join(table)+'\n'
(root/'FEATURE_AUDIT.md').write_text('# TaoForge feature audit\n\n'+heading+'\n'+expanded+'\n## Historical 54-capability inventory\n\n'+matrix+'\n## CoPay extension\n\n'+cp_table+'\n## Wallet and transaction expansion\n\n'+wx_table,encoding='utf8')
report=('# TaoForge post-repair progress report\n\n'+heading+'\n## Area scores\n\n'+'\n'.join(areas)+
        '\n\n'+expanded+'\n## Capability matrix\n\n'+matrix+'\n## CoPay extension\n\n'+cp_table+'\n## Wallet and transaction expansion\n\n'+wx_table+'\n## Evidence and scope\n\n'
        'See [test results](FEATURE_TEST_RESULTS.md) for commands, failures and limits. '
        'The preserved [pre-repair audit](TAOFORGE_PRE_REPAIR_AUDIT.md) contains the original inventory. '
        'Live chain reads are read-only. Controlled scoring uses bundled policies. '
        'External execution is disabled until target-host isolation acceptance. '
        'No financial transactions or external deployments were performed.\n')
(root/'TAOFORGE_CODEX_PROGRESS_REPORT.md').write_text(report,encoding='utf8')
print(heading)
