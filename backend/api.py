import hashlib, secrets, os, time, json
from dataclasses import dataclass
from typing import Literal
from datetime import datetime, timezone
from pathlib import Path
from fastapi.responses import Response
from reporting import render_pdf
from copay_client import (CoPayUnavailable, catalog as copay_catalog,
                          quote_resource as copay_quote_resource, account as copay_account,
                          stats as copay_stats, mcp_tools as copay_mcp_tools)
from request_limits import consume, define_buckets
from subnet_catalog import NETWORK, DiscoveryUnavailable, catalog, test_catalog, local_catalog
from taostats_client import configured as taostats_configured, subnet_details, subnet_metrics, subnet_neurons, subnet_history, network_stats, TaostatsUnavailable
from taostats_client import account_history, validator_history, alpha_portfolio, price_history, subnet_trades
from provenance import execution_metadata, replay_compatible, engine_fingerprint
from base_attestation import prepare as prepare_base, report_hash, verify_receipt
from testnet_registration import commands as registration_commands
from decimal import Decimal
from sqlalchemy.exc import IntegrityError
from fastapi import FastAPI, HTTPException, Depends, Header, APIRouter, Request, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Table, Column, MetaData, String, Integer, JSON, ForeignKey, ForeignKeyConstraint, UniqueConstraint, event, select, insert, delete, update
from engine import Adapter, Config, evaluate, metrics, DATASETS, fixtures, BaseModel, Field

app=FastAPI(title="TaoForge API", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
_cors_origins=[origin.strip().rstrip('/') for origin in os.getenv('TAOFORGE_CORS_ORIGINS','http://127.0.0.1:3000,http://localhost:3000,https://tao-forge-alpha.vercel.app').split(',') if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=_cors_origins, allow_credentials=True, allow_methods=['GET','POST','PUT','PATCH','DELETE','OPTIONS'], allow_headers=['*'])
from observability import install as install_observability, snapshot as metrics_snapshot
install_observability(app)
_database_url=os.getenv('DATABASE_URL','sqlite:///'+str(Path.home()/'taoforge-local.db'))
if os.getenv('TAOFORGE_ENV','development').lower() in {'production','prod'} and _database_url.startswith('sqlite'):
    raise RuntimeError('DATABASE_URL must point to PostgreSQL in production; refusing SQLite fallback.')
_engine_options={'pool_pre_ping':True}
if not _database_url.startswith('sqlite'):
    _engine_options.update(pool_recycle=1800, pool_size=int(os.getenv('TAOFORGE_DB_POOL_SIZE','5')), max_overflow=int(os.getenv('TAOFORGE_DB_MAX_OVERFLOW','5')))
db=create_engine(_database_url,**_engine_options)
if db.dialect.name=='sqlite':
    @event.listens_for(db,'connect')
    def enable_foreign_keys(connection, _):
        connection.execute('PRAGMA foreign_keys=ON')
meta=MetaData()
users=Table('accounts',meta,Column('name',String,primary_key=True),Column('password',String),Column('role',String))
sessions=Table('sessions',meta,Column('digest',String,primary_key=True),Column('owner',String),Column('expires',Integer))
records=Table('records',meta,Column('id',Integer,primary_key=True),Column('owner',String,index=True),Column('kind',String),Column('data',JSON),Column('created',String))
registered_subnets=Table(
    'registered_subnets',meta,
    Column('owner',String,primary_key=True),
    Column('network',String(24),primary_key=True),
    Column('netuid',Integer,primary_key=True),
    Column('name',String(128),nullable=False),
    Column('observed_at',String,nullable=False),
    Column('block_hash',String(66)),
    Column('tempo',Integer),
    Column('chain_registered_at',Integer),
    Column('registered_at',String,nullable=False),
)
workspaces=Table('workspaces',meta,
    Column('id',String(40),primary_key=True),
    Column('name',String(80),nullable=False),
    Column('creator',String,ForeignKey('accounts.name'),nullable=False),
    Column('created',String,nullable=False))
memberships=Table('workspace_memberships',meta,
    Column('workspace',String(40),ForeignKey('workspaces.id'),primary_key=True),
    Column('account',String,ForeignKey('accounts.name'),primary_key=True),
    Column('role',String(12),nullable=False))
findings=Table('findings',meta,
    Column('id',Integer,primary_key=True),
    Column('owner',String,index=True,nullable=False),
    Column('run_id',Integer,ForeignKey('records.id'),nullable=False),
    Column('data',JSON,nullable=False),
    Column('status',String(20),nullable=False),
    Column('created',String,nullable=False),
    UniqueConstraint('owner','run_id',name='uq_finding_owner_run'))
validator_bindings=Table('validator_bindings',meta,
    Column('id',Integer,primary_key=True),
    Column('owner',String,nullable=False),
    Column('network',String(24),nullable=False),
    Column('netuid',Integer,nullable=False),
    Column('label',String(64),nullable=False),
    Column('version',String(40),nullable=False),
    Column('digest',String(64),nullable=False),
    Column('validated',String),
    ForeignKeyConstraint(['owner','network','netuid'],[
        'registered_subnets.owner','registered_subnets.network','registered_subnets.netuid']),
    UniqueConstraint('owner','network','netuid','version',name='uq_validator_binding'))
buckets=define_buckets(meta)
assessment_jobs=Table('assessment_jobs',meta,
    Column('draft_id',Integer,ForeignKey('records.id'),primary_key=True),
    Column('owner',String,nullable=False,index=True),
    Column('status',String,nullable=False,index=True),
    Column('attempts',Integer,nullable=False),
    Column('lease_until',Integer,nullable=False),
    Column('claim',String),
    Column('run_id',Integer,ForeignKey('records.id')),
    Column('error',String))
job_events=Table('job_events',meta,
    Column('id',Integer,primary_key=True),
    Column('draft_id',Integer,ForeignKey('assessment_jobs.draft_id'),nullable=False,index=True),
    Column('created',String,nullable=False),Column('message',String,nullable=False))
scoring_artifacts=Table('scoring_artifacts',meta,
    Column('digest',String(64),primary_key=True),Column('data',JSON,nullable=False))
wallet_challenges=Table('wallet_challenges',meta,
    Column('nonce',String(48),primary_key=True),
    Column('address',String(64),nullable=False),
    Column('origin',String(255),nullable=False),
    Column('expires',Integer,nullable=False,index=True))
chain_snapshots=Table('chain_snapshots',meta,
    Column('id',Integer,primary_key=True),
    Column('owner',String,index=True,nullable=False),
    Column('network',String(24),nullable=False),
    Column('netuid',Integer,nullable=False),
    Column('block_number',Integer,nullable=False),
    Column('data',JSON,nullable=False),
    UniqueConstraint('owner','network','netuid','block_number',name='uq_workspace_chain_snapshot'))
transaction_intents=Table('transaction_intents',meta,
    Column('id',String(64),primary_key=True), Column('owner',String,nullable=False,index=True),
    Column('network',String(24),nullable=False), Column('from_address',String(64),nullable=False),
    Column('to_address',String(64),nullable=False), Column('amount_rao',String(40),nullable=False),
    Column('status',String(24),nullable=False,index=True), Column('idempotency_key',String(96),nullable=False),
    Column('created',String,nullable=False), Column('updated',String,nullable=False),
    UniqueConstraint('owner','idempotency_key',name='uq_transaction_intent_idempotency'))
transaction_submissions=Table('transaction_submissions',meta,
    Column('id',Integer,primary_key=True), Column('intent_id',String(64),ForeignKey('transaction_intents.id'),nullable=False,index=True),
    Column('extrinsic_hash',String(66),nullable=False), Column('submitted_at',String,nullable=False),
    Column('status',String(24),nullable=False), UniqueConstraint('intent_id','extrinsic_hash',name='uq_transaction_submission'))
transaction_events=Table('transaction_events',meta,
    Column('id',Integer,primary_key=True), Column('intent_id',String(64),ForeignKey('transaction_intents.id'),nullable=False,index=True),
    Column('event_index',Integer,nullable=False), Column('module',String(80),nullable=False), Column('name',String(80),nullable=False),
    Column('data',JSON,nullable=False), Column('created',String,nullable=False), UniqueConstraint('intent_id','event_index',name='uq_transaction_event'))
transaction_receipts=Table('transaction_receipts',meta,
    Column('intent_id',String(64),ForeignKey('transaction_intents.id'),primary_key=True), Column('extrinsic_hash',String(66),nullable=False),
    Column('block_hash',String(66)), Column('block_number',Integer), Column('finalized',Integer,nullable=False),
    Column('dispatch_success',Integer), Column('events',JSON,nullable=False), Column('verified_at',String,nullable=False))
transaction_audit=Table('transaction_audit_log',meta,
    Column('id',Integer,primary_key=True), Column('intent_id',String(64),ForeignKey('transaction_intents.id'),nullable=False,index=True),
    Column('owner',String,nullable=False), Column('action',String(64),nullable=False), Column('detail',JSON,nullable=False), Column('created',String,nullable=False))
wallet_snapshots=Table('wallet_portfolio_snapshots',meta,
    Column('id',Integer,primary_key=True),Column('owner',String,nullable=False,index=True),Column('address',String(64),nullable=False),Column('network',String(24),nullable=False),Column('observed_at',String,nullable=False),Column('block_number',Integer),Column('source',String,nullable=False),Column('data',JSON,nullable=False),Column('integrity',String(64),nullable=False),UniqueConstraint('owner','address','network','block_number','source',name='uq_wallet_snapshot'))
wallet_alerts=Table('wallet_alerts',meta,
    Column('id',Integer,primary_key=True),Column('owner',String,nullable=False,index=True),Column('address',String(64),nullable=False),Column('category',String(48),nullable=False),Column('title',String(160),nullable=False),Column('message',String(500),nullable=False),Column('source',String,nullable=False),Column('reference',String(200)),Column('read',Integer,nullable=False),Column('created',String,nullable=False),Column('dedupe_key',String(160),nullable=False),UniqueConstraint('owner','dedupe_key',name='uq_wallet_alert'))
wallet_alert_rules=Table('wallet_alert_rules',meta,
    Column('id',Integer,primary_key=True),Column('owner',String,nullable=False,index=True),Column('address',String(64),nullable=False),Column('category',String(48),nullable=False),Column('threshold',String(80),nullable=False),Column('enabled',Integer,nullable=False),Column('created',String,nullable=False),UniqueConstraint('owner','address','category',name='uq_wallet_alert_rule'))
wallet_events=Table('wallet_events',meta,
    Column('id',Integer,primary_key=True),Column('event_id',String(64),nullable=False,unique=True),Column('owner',String,nullable=False,index=True),Column('address',String(64),nullable=False),Column('network',String(24),nullable=False),Column('category',String(48),nullable=False),Column('classification',String(64),nullable=False),Column('payload',JSON,nullable=False),Column('status',String(24),nullable=False),Column('created',String,nullable=False),Column('processed',String),Column('error',String),Column('attempts',Integer,nullable=False),Column('lease_until',Integer),Column('worker_id',String(80)),Column('next_retry',String))
tickets=Table('transaction_tickets',meta,
    Column('id',Integer,primary_key=True), Column('serial',String(32),nullable=False,unique=True),
    Column('intent_id',String(64),ForeignKey('transaction_intents.id'),nullable=False,unique=True),
    Column('owner',String,nullable=False,index=True), Column('data',JSON,nullable=False), Column('template_version',String(16),nullable=False),
    Column('created',String,nullable=False))
from offline_jobs import define_tables, install_routes
offline_jobs,adapter_pins,report_requests=define_tables(meta)
from database_migrations import migrate
migrate(db,meta)
router=APIRouter()

from trusted_scoring import CONTROLLED_STRATEGIES, TRUSTED_VERSIONS

class Credentials(BaseModel):
    name:str=Field(pattern=r'^[a-zA-Z0-9_-]{3,32}$')
    password:str=Field(min_length=10,max_length=128)

class Note(BaseModel):
    note:str=Field(min_length=1,max_length=400,pattern=r'\S')

def save(conn,user,kind,data):
    return conn.execute(insert(records).values(owner=user,kind=kind,data=data,created=datetime.now(timezone.utc).isoformat())).inserted_primary_key[0]

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def password(p,salt):
    return hashlib.scrypt(p.encode(),salt=salt.encode(),n=16384,r=8,p=1).hex()

def issue(conn,name):
    token=secrets.token_urlsafe(32)
    conn.execute(insert(sessions).values(digest=digest(token),owner=name,expires=int(time.time())+86400))
    save(conn,name,'audit','Session opened')
    return dict(token=token)

@router.post('/guest')
def guest():
    consume(db,buckets,'guest',30)
    with db.begin() as conn:
        name='guest.'+secrets.token_hex(16)
        conn.execute(insert(users).values(name=name,role='demo'))
        return issue(conn,name)

class WalletAddress(BaseModel):
    address:str=Field(pattern=r'^0x[0-9a-fA-F]{40}$')

class WalletProof(WalletAddress):
    nonce:str=Field(pattern=r'^[0-9a-f]{48}$')
    signature:str=Field(pattern=r'^0x[0-9a-fA-F]{130}$')

def wallet_origin(request:Request):
    configured=os.getenv('TAOFORGE_WALLET_ORIGIN','http://127.0.0.1:3000').rstrip('/')
    if request.headers.get('origin')!=configured:
        raise HTTPException(403,'Wallet connection is unavailable from this site address.')
    return configured

def wallet_message(address,origin,nonce,expires):
    return (f"TaoForge wallet login\nSite: {origin}\nWallet: {address}\n"
            f"Nonce: {nonce}\nExpires (Unix seconds): {expires}\n"
            "Sign to access your TaoForge workspace.")

class BittensorAddress(BaseModel):
    address:str=Field(pattern=r'^[1-9A-HJ-NP-Za-km-z]{46,50}$')

class BittensorProof(BittensorAddress):
    nonce:str=Field(pattern=r'^[0-9a-f]{48}$')
    signature:str=Field(pattern=r'^0x(?:[0-9a-fA-F]{128}|[0-9a-fA-F]{130})$')

def new_wallet_challenge(address,request):
    origin=wallet_origin(request)
    consume(db,buckets,'wallet-challenge',30)
    now=int(time.time())
    nonce=secrets.token_hex(24)
    expires=now+300
    with db.begin() as conn:
        conn.execute(delete(wallet_challenges).where(wallet_challenges.c.expires<=now))
        conn.execute(insert(wallet_challenges).values(nonce=nonce,address=address,origin=origin,expires=expires))
    return dict(nonce=nonce,message=wallet_message(address,origin,nonce,expires))

@router.post('/wallet/challenge')
def create_wallet_challenge(data:WalletAddress,request:Request):
    return new_wallet_challenge(data.address.lower(),request)

@router.post('/wallet/bittensor/challenge')
def create_bittensor_challenge(data:BittensorAddress,request:Request):
    validate_bittensor_address(data.address)
    return new_wallet_challenge(data.address,request)

def validate_bittensor_address(address):
    from testnet_registration import valid_hotkey
    if not valid_hotkey(address):
        raise HTTPException(422,'Choose an account with a Bittensor SS58 address.')

def authenticate_wallet(address,nonce,request,name,verify):
    origin=wallet_origin(request)
    consume(db,buckets,'wallet-verify',30)
    challenges=wallet_challenges.c
    match=(challenges.nonce==nonce)&(challenges.address==address)&(challenges.origin==origin)
    with db.begin() as conn:
        expires=conn.execute(select(challenges.expires).where(match)).scalar()
        if expires is None or expires<=time.time():
            raise HTTPException(401,'Wallet challenge expired or already used.')
        if not verify(wallet_message(address,origin,nonce,expires)):
            raise HTTPException(401,'Signature does not match this wallet.')
        consumed=conn.execute(delete(wallet_challenges).where(match,challenges.expires>time.time()))
        if consumed.rowcount!=1:
            raise HTTPException(401,'Wallet challenge expired or already used.')
        account=conn.execute(select(users.c.password).where(users.c.name==name)).first()
        if account and account.password is not None:
            raise HTTPException(409,'Identity conflict. Contact the workspace operator for recovery.')
        if not account:
            try:
                with conn.begin_nested():
                    conn.execute(insert(users).values(name=name,role='owner'))
            except IntegrityError:
                pass
        return issue(conn,name)

@router.post('/wallet/verify')
def verify_wallet(data:WalletProof,request:Request):
    from eth_account import Account
    from eth_account.messages import encode_defunct
    from eth_keys.exceptions import BadSignature, ValidationError

    address=data.address.lower()

    def check(message):
        try:
            signer=Account.recover_message(encode_defunct(text=message),signature=data.signature)
        except (ValueError,BadSignature,ValidationError):
            return False
        return signer.lower()==address

    return authenticate_wallet(address,data.nonce,request,'wallet.'+address,check)

@router.post('/wallet/bittensor/verify')
def verify_bittensor_wallet(data:BittensorProof,request:Request):
    from testnet_registration import bittensor_public_key
    import sr25519
    from Crypto.Signature import eddsa

    validate_bittensor_address(data.address)
    public_key=bittensor_public_key(data.address)

    def check(message):
        signature=bytes.fromhex(data.signature[2:])
        if len(signature)==65:
            schemes=(signature[0],) if signature[0] in (0,1) else ()
            signature=signature[1:]
        else:
            schemes=(1,0)
        raw=message.encode()
        for scheme in schemes:
            for payload in (raw,b'<Bytes>'+raw+b'</Bytes>'):
                try:
                    if scheme==1:
                        if sr25519.verify(signature,payload,public_key):
                            return True
                    else:
                        eddsa.new(eddsa.import_public_key(public_key),'rfc8032').verify(payload,signature)
                        return True
                except (TypeError,ValueError):
                    continue
        return False

    return authenticate_wallet(data.address,data.nonce,request,'bittensor.'+data.address,check)

@router.post('/auth/{action}')
def auth(action:str,c:Credentials):
    if action not in ("login","register"):
        raise HTTPException(404,"Unknown authentication operation")
    consume(db,buckets,action,20)
    name=c.name.lower()
    with db.begin() as conn:
        row=conn.execute(select(users).where(users.c.name==name)).first()
        if action=='register':
            if row: raise HTTPException(409,'Username taken')
            salt=secrets.token_hex(16)
            try:
                with conn.begin_nested():
                    conn.execute(insert(users).values(name=name,password=salt+password(c.password,salt),role='owner'))
            except IntegrityError as error:
                raise HTTPException(409,'Username taken') from error
        elif not row or not row.password or not secrets.compare_digest(row.password[32:],password(c.password,row.password[:32])):
            raise HTTPException(401,'Invalid username or password')
        return issue(conn,name)

def session_identity(authorization:str=Header('')):
    with db.connect() as conn:
        row=conn.execute(select(users.c.name,users.c.role,users.c.password.is_not(None).label('legacy')).join(sessions,users.c.name==sessions.c.owner).where(
            sessions.c.digest==digest(authorization.removeprefix('Bearer ')),sessions.c.expires>time.time())).first()
        if not row or (row.legacy and row.name.startswith(('wallet.','bittensor.'))):
            raise HTTPException(401,'Session expired. Reopen the workspace or reconnect your wallet.')
        return row

@dataclass
class Principal:
    name: str
    role: str
    account: str

def identity(request:Request, account=Depends(session_identity), workspace:str=Header('',alias='X-Workspace-ID')):
    if not workspace:
        return Principal(account.name,account.role,account.name)
    with db.connect() as conn:
        role=conn.execute(select(memberships.c.role).where(
            memberships.c.workspace==workspace,memberships.c.account==account.name)).scalar()
    if not role:
        raise HTTPException(404,'Workspace unavailable')
    if role=='viewer' and request.method not in ('GET','HEAD','OPTIONS'):
        raise HTTPException(403,'This workspace is read-only for your account.')
    return Principal(workspace,role,account.name)

class WorkspaceInput(BaseModel):
    name:str=Field(min_length=1,max_length=80,pattern=r'\S')

class MemberName(BaseModel):
    name:str=Field(pattern=r'^(?:[a-zA-Z0-9_-]{3,32}|(?:wallet\.)?0x[0-9a-fA-F]{40}|(?:bittensor\.)?5[1-9A-HJ-NP-Za-km-z]{46,49})$')

    def account_name(self):
        if self.name.startswith('bittensor.'):
            return self.name
        if self.name.startswith('5') and len(self.name)>32:
            return 'bittensor.'+self.name
        name=self.name.lower()
        return 'wallet.'+name if name.startswith('0x') else name
class MemberInput(MemberName):
    role:Literal['editor','viewer']

@router.get('/workspaces')
def list_workspaces(account=Depends(session_identity)):
    with db.connect() as conn:
        rows=conn.execute(select(workspaces.c.id,workspaces.c.name,memberships.c.role)
            .join(memberships,workspaces.c.id==memberships.c.workspace)
            .where(memberships.c.account==account.name)).mappings()
        return [{'id':'','name':'Personal workspace','role':account.role},*[dict(row) for row in rows]]

@router.post('/workspaces',status_code=201)
def create_workspace(c:WorkspaceInput,account=Depends(session_identity)):
    key='ws.'+secrets.token_hex(16)
    with db.begin() as conn:
        conn.execute(insert(workspaces).values(id=key,name=c.name.strip(),creator=account.name,
            created=datetime.now(timezone.utc).isoformat()))
        conn.execute(insert(memberships).values(workspace=key,account=account.name,role='owner'))
        save(conn,key,'audit','Workspace created by '+account.name)
    return {'id':key,'name':c.name.strip(),'role':'owner'}

@router.post('/workspaces/{key}/members',status_code=201)
def add_member(key:str,c:MemberInput,account=Depends(session_identity)):
    with db.begin() as conn:
        role=conn.execute(select(memberships.c.role).where(
            memberships.c.workspace==key,memberships.c.account==account.name)).scalar()
        if role!='owner': raise HTTPException(403,'Workspace owner required.')
        name=c.account_name()
        match=select(users.c.name).where(users.c.name==name)
        if name.startswith(('wallet.','bittensor.')):
            match=match.where(users.c.password.is_(None))
        if not conn.execute(match).first():
            raise HTTPException(404,'Account unavailable')
        try:
            conn.execute(insert(memberships).values(workspace=key,account=name,role=c.role))
        except IntegrityError as error:
            raise HTTPException(409,'Account is already a member.') from error
        save(conn,key,'audit',f'Added {name} as {c.role} by {account.name}')
    return {'name':name,'role':c.role}

@router.get('/workspaces/{key}/members')
def workspace_members(key:str,account=Depends(session_identity)):
    with db.connect() as conn:
        role=conn.execute(select(memberships.c.role).where(memberships.c.workspace==key,
            memberships.c.account==account.name)).scalar()
        if not role: raise HTTPException(404,'Workspace unavailable')
        return [dict(row) for row in conn.execute(select(memberships.c.account,memberships.c.role)
            .where(memberships.c.workspace==key)).mappings()]

@router.post('/workspaces/{key}/members/revoke')
def revoke_member(key:str,c:MemberName,account=Depends(session_identity)):
    with db.begin() as conn:
        role=conn.execute(select(memberships.c.role).where(memberships.c.workspace==key,
            memberships.c.account==account.name)).scalar()
        if role!='owner': raise HTTPException(403,'Workspace owner required.')
        name=c.account_name()
        changed=conn.execute(delete(memberships).where(memberships.c.workspace==key,
            memberships.c.account==name,memberships.c.role!='owner')).rowcount
        if not changed: raise HTTPException(404,'Revocable membership unavailable')
        save(conn,key,'audit',f'Revoked {name} by {account.name}')
    return {'revoked':name}

@router.post('/logout')
def logout(authorization:str=Header(''),user=Depends(session_identity)):
    with db.begin() as conn:
        conn.execute(delete(sessions).where(sessions.c.digest==digest(authorization.removeprefix('Bearer '))))
        save(conn,user.name,'audit','Signed out')
    return {}

@router.get('/state')
def state(user=Depends(identity)):
    with db.connect() as conn:
        live_count=len(conn.execute(select(registered_subnets.c.netuid).where(registered_subnets.c.owner==user.name)).all())
        return dict(name=user.name,account=user.account,role=user.role,live_subnet_count=live_count,items=[dict(x) for x in conn.execute(select(records).where(records.c.owner==user.name).order_by(records.c.id.desc())).mappings()])

@router.post('/adapter')
def adapter(c:Adapter,user=Depends(identity)):
    with db.begin() as conn:
        if user.role=='demo' and len(conn.execute(select(records.c.id).where(records.c.owner==user.name,records.c.kind=='adapter')).all())>=5:
            raise HTTPException(403,'Create an account for more than five registrations.')
        if c.version in TRUSTED_VERSIONS:
            previous = conn.execute(select(records.c.data).where(
                records.c.owner==user.name, records.c.kind=='trusted_pin')).scalars()
            if any(pin['adapter']==c.model_dump() for pin in previous):
                raise HTTPException(409,'Trusted adapter is already pinned.')
            evaluate(Config(**c.model_dump(),scenario='Cached response',quality=68))
            save(conn,user.name,'trusted_pin',dict(adapter=c.model_dump(),digest=engine_fingerprint()))
        save(conn,user.name,'adapter',c.model_dump())
    return {}

@router.post('/adapters/repin')
def repin_adapter(c:Adapter,user=Depends(identity)):
    if c.version not in TRUSTED_VERSIONS: raise HTTPException(422,'Choose a trusted scorer')
    with db.begin() as conn:
        registered=conn.execute(select(records.c.data).where(records.c.owner==user.name,
            records.c.kind=='adapter')).scalars()
        if c.model_dump() not in registered: raise HTTPException(404,'Adapter unavailable')
        pins=conn.execute(select(records.c.data).where(records.c.owner==user.name,
            records.c.kind=='trusted_pin')).scalars()
        current=engine_fingerprint()
        if any(p['adapter']==c.model_dump() and p['digest']==current for p in pins): return {'digest':current}
        evaluate(Config(**c.model_dump(),scenario='Cached response',quality=68))
        save(conn,user.name,'trusted_pin',{'adapter':c.model_dump(),'digest':current})
        return {'digest':current}

def validate_adapter(conn, owner, config):
    if config.subnet=="SN 01" and config.version=="Local simulation v1":
        return
    registered=conn.execute(select(records.c.data).where(
        records.c.owner==owner,records.c.kind=="adapter")).scalars()
    if config.model_dump(include={"subnet","version"}) not in registered:
        raise HTTPException(400,"Register this adapter first")
    binding=conn.execute(select(validator_bindings).where(validator_bindings.c.owner==owner,
        validator_bindings.c.label==config.subnet,validator_bindings.c.version==config.version)).mappings().first()
    if config.version in TRUSTED_VERSIONS and not binding:
        pins=conn.execute(select(records.c.data).where(
            records.c.owner==owner,records.c.kind=='trusted_pin')).scalars()
        if not any(pin['adapter']==config.model_dump(include={'subnet','version'})
                   and pin['digest']==engine_fingerprint() for pin in pins):
            raise HTTPException(409,'Register and validate this trusted adapter version first.')
    if binding and (not binding['validated'] or binding['digest']!=engine_fingerprint()):
        raise HTTPException(409,'Validate the pinned local adapter before running an assessment.')
    return binding

@router.post('/baseline')
def baseline(c:Config,user=Depends(identity)):
    with db.connect() as conn:
        validate_adapter(conn,user.name,c)
    return checked_evaluate(c)["baseline"]

@router.post('/run')
def run(c:Config,user=Depends(identity)):
    with db.begin() as conn:
        return {'id':execute_run(conn,user.name,c)}

def checked_evaluate(config):
    try:
        return evaluate(config)
    except ValueError as error:
        raise HTTPException(422,str(error)) from error

def execute_run(conn,owner,c,assessment=None,computed=None):
    binding=validate_adapter(conn,owner,c)
    result=checked_evaluate(c) if computed is None else computed
    metadata=execution_metadata(c)
    if c.version in TRUSTED_VERSIONS:
        import scoring_artifacts as artifacts
        pinned=artifacts.artifact(c.version)
        fingerprint=artifacts.digest(pinned)
        try:
            with conn.begin_nested():
                conn.execute(insert(scoring_artifacts).values(digest=fingerprint,data=pinned))
        except IntegrityError:
            pass
        metadata['artifact_sha256']=fingerprint
        metadata['result_sha256']=artifacts.digest(result)
    if binding:
        network,netuid=binding['network'],binding['netuid']
        registered=conn.execute(select(registered_subnets).where(
            registered_subnets.c.owner==owner,registered_subnets.c.network==network,
            registered_subnets.c.netuid==netuid)).mappings().one()
        snapshot=conn.execute(select(chain_snapshots.c.id,chain_snapshots.c.block_number).where(
            chain_snapshots.c.owner==owner,chain_snapshots.c.network==network,
            chain_snapshots.c.netuid==netuid).order_by(chain_snapshots.c.block_number.desc()).limit(1)).first()
        metadata['chain_context']=dict(source='Workspace registration from Subtensor discovery',
            network=network, netuid=netuid, block_hash=registered['block_hash'],
            observed_at=registered['observed_at'], metagraph_snapshot_id=snapshot.id if snapshot else None,
            metagraph_block_number=snapshot.block_number if snapshot else None,
            scoring_scope='Bundled local adapter')
    key=save(conn,owner,'run',dict(config=c.model_dump(),result=result,
        provenance=metadata,assessment=assessment,status='Completed'))
    create_finding(conn,owner,key,c,result)
    return key

@router.post('/assessments',status_code=201)
def create_assessment(c:Config,user=Depends(identity)):
    with db.begin() as conn:
        validate_adapter(conn,user.name,c)
        return {'id':save(conn,user.name,'draft',dict(config=c.model_dump(),status='Draft'))}

def load_draft(conn,owner,key):
    data=conn.execute(select(records.c.data).where(records.c.id==key,records.c.owner==owner,
        records.c.kind=='draft')).scalar()
    if not data: raise HTTPException(404,'Assessment draft unavailable')
    return data

@router.post('/assessments/{key}/run')
def run_assessment(key:int,user=Depends(identity)):
    with db.begin() as conn:
        draft=load_draft(conn,user.name,key)
        try:
            with conn.begin_nested():
                conn.execute(insert(assessment_jobs).values(draft_id=key,owner=user.name,
                    status='Running',attempts=1,lease_until=0,claim='inline'))
        except IntegrityError:
            row=job_row(conn,user.name,key)
            if row['status']=='Completed': return {'id':row['run_id']}
            raise HTTPException(409,'Assessment already queued or running.')
        run_id=execute_run(conn,user.name,Config(**draft['config']),key)
        conn.execute(update(assessment_jobs).where(assessment_jobs.c.draft_id==key)
                     .values(status='Completed',run_id=run_id,claim=None))
        log_job(conn,key,'Completed synchronously')
        return {'id':run_id}

def log_job(conn,key,message):
    conn.execute(insert(job_events).values(draft_id=key,created=datetime.now(timezone.utc).isoformat(),message=message))

@router.post('/assessments/{key}/queue',status_code=202)
def queue_assessment(key:int,user=Depends(identity)):
    with db.begin() as conn:
        load_draft(conn,user.name,key)
        try:
            with conn.begin_nested():
                conn.execute(insert(assessment_jobs).values(
                    draft_id=key,owner=user.name,status='Queued',attempts=0,lease_until=0))
                log_job(conn,key,'Queued')
        except IntegrityError:
            pass
        return job_row(conn,user.name,key)

def job_row(conn,owner,key):
    columns=[assessment_jobs.c[name] for name in
             ('draft_id','status','attempts','run_id','error')]
    row=conn.execute(select(*columns).where(
        assessment_jobs.c.owner==owner,assessment_jobs.c.draft_id==key)).mappings().first()
    if row is None:
        raise HTTPException(404,'Assessment job unavailable')
    return dict(row)

@router.get('/assessments/{key}/job')
def assessment_job(key:int,user=Depends(identity)):
    with db.connect() as conn:
        return job_row(conn,user.name,key)

@router.post('/assessments/{key}/cancel')
def cancel_assessment(key:int,user=Depends(identity)):
    with db.begin() as conn:
        changed=conn.execute(update(assessment_jobs).where(
            assessment_jobs.c.owner==user.name,assessment_jobs.c.draft_id==key,
            assessment_jobs.c.status.in_(['Queued','Running'])).values(status='Cancelled',claim=None))
        current=job_row(conn,user.name,key)
        if not changed.rowcount and current['status']!='Cancelled':
            raise HTTPException(409,'Only queued or running jobs can be cancelled')
        if changed.rowcount: log_job(conn,key,'Cancelled by workspace')
        return current

@router.get('/assessments/{key}/logs')
def assessment_logs(key:int,user=Depends(identity)):
    with db.connect() as conn:
        job_row(conn,user.name,key)
        return [dict(row) for row in conn.execute(select(job_events.c.created,job_events.c.message)
            .where(job_events.c.draft_id==key).order_by(job_events.c.id)).mappings()]

@router.get('/assessment-jobs')
def assessment_job_list(user=Depends(identity)):
    with db.connect() as conn:
        ids=conn.execute(select(assessment_jobs.c.draft_id).where(
            assessment_jobs.c.owner==user.name)).scalars()
        return [job_row(conn,user.name,key) for key in ids]

@router.get('/assessments/{key}')
def assessment_status(key:int,user=Depends(identity)):
    with db.connect() as conn:
        row=conn.execute(select(records.c.kind,records.c.data).where(records.c.id==key,
            records.c.owner==user.name,records.c.kind.in_(['draft','run']))).first()
        if not row: raise HTTPException(404,'Assessment unavailable')
        return {'id':key,'kind':row.kind,**row.data}

def create_finding(conn,owner,key,config,result):
    if result['delta']<=0:
        return None
    evidence=dict(title=result['finding'],severity=result['severity'],
        confidence='Observed in the controlled validator run' if result.get('evidence') else 'Deterministic in the synthetic fixture',
        criterion='High for excess >= 20 points; Medium for excess 1–19 points.',
        config=config.model_dump(),component=result['component'],
        expected=result['expected'],observed=result['actual'],delta=result['delta'],
        impact=result['impact'],recommendation=result['recommendation'],simulation=not bool(result.get('evidence')),
        observation=result.get('evidence'))
    return conn.execute(insert(findings).values(owner=owner,run_id=key,data=evidence,status='open',
        created=datetime.now(timezone.utc).isoformat())).inserted_primary_key[0]

class FindingStatus(BaseModel):
    status:Literal['open','acknowledged','dismissed']

@router.get('/findings')
def list_findings(search:str='',severity:Literal['High','Medium']|None=None,
                  status:Literal['open','acknowledged','dismissed']|None=None,
                  offset:int=0,limit:int=50,user=Depends(identity)):
    if offset<0 or not 1<=limit<=100: raise HTTPException(422,'Invalid pagination')
    with db.connect() as conn:
        rows=[dict(row) for row in conn.execute(select(findings).where(
            findings.c.owner==user.name).order_by(findings.c.id.desc())).mappings()]
    rows=[r for r in rows if (not severity or r['data']['severity']==severity)
          and (not status or r['status']==status)
          and search.lower() in (r['data']['title']+' '+r['data']['config']['subnet']).lower()]
    return {'items':rows[offset:offset+limit],'total':len(rows)}

@router.post('/findings/from-run/{key}')
def recover_finding(key:int,user=Depends(identity)):
    with db.begin() as conn:
        data=load(conn,user,key)
        existing=conn.execute(select(findings.c.id).where(findings.c.owner==user.name,
            findings.c.run_id==key)).scalar()
        if existing: return {'id':existing}
        try:
            with conn.begin_nested():
                finding_id=create_finding(conn,user.name,key,Config(**data['config']),data['result'])
        except IntegrityError:
            finding_id=conn.execute(select(findings.c.id).where(findings.c.owner==user.name,
                findings.c.run_id==key)).scalar()
        if not finding_id: raise HTTPException(400,'No evidence of an excess score.')
        return {'id':finding_id}

@router.post('/findings/{key}/status')
def update_finding(key:int,c:FindingStatus,user=Depends(identity)):
    with db.begin() as conn:
        changed=conn.execute(update(findings).where(findings.c.id==key,findings.c.owner==user.name)
            .values(status=c.status)).rowcount
        if not changed: raise HTTPException(404,'Finding unavailable')
        save(conn,user.name,'finding_status',dict(finding=key,status=c.status,actor=user.account))
    return {'status':c.status}

def load(conn,user,key):
    data=conn.execute(select(records.c.data).where(records.c.id==key,records.c.owner==user.name,records.c.kind=='run')).scalar()
    if not data: raise HTTPException(404,'Assessment unavailable')
    return data

@router.post('/replay/{key}')
def replay(key:int,user=Depends(identity)):
    with db.begin() as conn:
        data=load(conn,user,key)
        config=Config(**data['config'])
        provenance=data.get('provenance') or {}
        artifact_id=provenance.get('artifact_sha256')
        if artifact_id:
            import scoring_artifacts as artifacts
            from trusted_scoring import Observation
            from engine import evaluate_trusted
            saved=conn.execute(select(scoring_artifacts.c.data).where(scoring_artifacts.c.digest==artifact_id)).scalar()
            if saved is None: raise HTTPException(409,'Archived scoring artifact is missing.')
            try:
                policy=artifacts.restore(saved,artifact_id)
                if saved['version']!=config.version or artifacts.digest(data['result'])!=provenance.get('result_sha256'):
                    raise ValueError('Original result integrity check failed')
                evidence=data['result']['evidence']
                inputs=tuple([Observation(**row) for row in evidence[field]] for field in ('baseline_inputs','scenario_inputs'))
                result=evaluate_trusted(config,[],False,inputs=inputs,policy=policy)
            except (ValueError,KeyError,TypeError) as error:
                raise HTTPException(409,str(error)) from error
        else:
            if not replay_compatible(provenance,config):
                raise HTTPException(409,'The original engine fingerprint is unavailable or differs. Run a new assessment.')
            result=evaluate(config)
        out=dict(run=key,match=result==data['result'],result=result)
        save(conn,user.name,'replay',out)
        return out

@router.post('/fix/{key}')
def fix(key:int,c:Note,user=Depends(identity)):
    with db.begin() as conn:
        data=load(conn,user,key)
        if not replay_compatible(data.get('provenance'),Config(**data['config'])):
            raise HTTPException(409,'The original engine fingerprint is unavailable or differs. Run a new assessment.')
        if data['result']['delta']<=0: raise HTTPException(400,'No excess to verify')
        original=Config(**data['config'])
        if original.version in TRUSTED_VERSIONS:
            raise HTTPException(422,'Register and verify a pinned candidate through Mitigations.')
        result=evaluate(original,True)
        out=dict(run=key,note=c.note,policy='Quality cap v2',result=result,verified=result['delta']<=0)
        save(conn,user.name,'fix',out)
        return out

class MitigationInput(Note):
    run:int=Field(gt=0)
    version:Literal['Local simulation v1','Quality cap v2','Trusted scorer v1','Trusted scorer v2']

@router.post('/mitigations',status_code=201)
def register_mitigation(c:MitigationInput,user=Depends(identity)):
    with db.begin() as conn:
        data=load(conn,user,c.run)
        if data['result']['delta']<=0: raise HTTPException(400,'No excess to mitigate.')
        original=Config(**data['config'])
        if (original.version in TRUSTED_VERSIONS)!=(c.version in TRUSTED_VERSIONS):
            raise HTTPException(422,'Choose a candidate from the same execution mode.')
        if c.version in TRUSTED_VERSIONS:
            validate_adapter(conn,user.name,original.model_copy(update={'version':c.version}))
        key=save(conn,user.name,'mitigation',{**c.model_dump(),'engine_sha256':engine_fingerprint()})
        return {'id':key}

@router.post('/mitigations/{key}/verify')
def verify_mitigation(key:int,user=Depends(identity)):
    with db.begin() as conn:
        mitigation=conn.execute(select(records.c.data).where(records.c.id==key,
            records.c.owner==user.name,records.c.kind=='mitigation')).scalar()
        if not mitigation: raise HTTPException(404,'Mitigation unavailable')
        data=load(conn,user,mitigation['run'])
        original=Config(**data['config'])
        if not replay_compatible(data.get('provenance'),original) or mitigation['engine_sha256']!=engine_fingerprint():
            raise HTTPException(409,'The pinned engine changed. Register a new assessment and mitigation.')
        candidate=original.model_copy(update={'version':mitigation['version']})
        result=evaluate(candidate)
        delta=result['delta']
        status=('Fixed under tested conditions' if delta<=0 else
                'Partially mitigated' if delta<data['result']['delta'] else 'Still reproducible')
        out=dict(run=mitigation['run'],mitigation=key,note=mitigation['note'],policy=mitigation['version'],
                 result=result,verified=delta<=0,status=status)
        save(conn,user.name,'fix',out)
        return out


@router.get('/health')
def health():
    with db.connect() as conn:
        conn.execute(select(1))
    return {"status": "ok", "mode": os.getenv('TAOFORGE_ENV','development'), "database": db.dialect.name,
            "dependencies": {"bittensor": dependency_status()}}

@router.get('/ready')
def readiness():
    """Deployment readiness probe: database must be reachable; worker is reported separately."""
    try:
        with db.connect() as conn: conn.execute(select(1))
    except Exception as error:
        raise HTTPException(503,'Database is not ready.') from error
    heartbeat=Path(os.getenv('TAOFORGE_WORKER_HEARTBEAT') or Path(os.getenv('TEMP', '/tmp'))/'taoforge-worker-heartbeat')
    age=(time.time()-heartbeat.stat().st_mtime) if heartbeat.exists() else None
    worker={'status':'ok' if age is not None and age<120 else 'unknown','age_seconds':round(age,1) if age is not None else None}
    return {'status':'ok','database':'ok','worker':worker}

@router.get('/metrics',include_in_schema=False)
def operational_metrics(authorization:str|None=Header(default=None)):
    token=os.getenv('TAOFORGE_METRICS_TOKEN','')
    if not token or not authorization or not secrets.compare_digest(authorization,'Bearer '+token):
        raise HTTPException(404,'Not found')
    return metrics_snapshot()

@router.get('/external-adapters')
def external_adapter_catalog(user=Depends(identity)):
    from external_adapters import catalog
    try: return catalog()
    except (OSError,ValueError,TypeError) as error:
        raise HTTPException(503,'Operator validator registry is unavailable or invalid.') from error

@router.get('/datasets')
def list_datasets(user=Depends(identity)):
    return [{'id':key,'name':value[0],'mode':'synthetic'} for key,value in DATASETS.items()]

@router.get('/strategies')
def list_strategies(user=Depends(identity)):
    return [{'id':name,'mode':'controlled' if name in CONTROLLED_STRATEGIES else 'synthetic fixture'}
            for name in dict.fromkeys((*fixtures,*CONTROLLED_STRATEGIES))]

@router.post('/reports/{key}', status_code=201)
def create_report(key:int,user=Depends(identity),request_id:str|None=Header(default=None,alias='Idempotency-Key',pattern=r'^[a-zA-Z0-9_-]{12,64}$')):
    with db.begin() as conn:
        original=load(conn,user,key)
        entries=conn.execute(select(records.c.kind,records.c.data).where(
            records.c.owner==user.name,records.c.kind.in_(["fix","replay"])
        ).order_by(records.c.id.desc())).all()
        latest={}
        for kind,data in entries:
            if data["run"]==key and kind not in latest:
                latest[kind]=data
        snapshot=dict(**original,run=key,generated_at=datetime.now(timezone.utc).isoformat(),
                      simulation=not bool(original["result"].get("evidence")),fix=latest.get("fix"),replay=latest.get("replay"))
        if not request_id: return {"id":save(conn,user.name,"report",snapshot)}
        try:
            with conn.begin_nested():
                report=save(conn,user.name,"report",snapshot)
                conn.execute(insert(report_requests).values(owner=user.name,request_id=request_id,report=report))
        except IntegrityError:
            report=conn.execute(select(report_requests.c.report).where(
                report_requests.c.owner==user.name,report_requests.c.request_id==request_id)).scalar_one()
            if report_snapshot(conn,user.name,report)['run']!=key:
                raise HTTPException(409,'Request ID already used for a different assessment.')
        return {'id':report}

@router.get('/reports/{key}')
def read_report(key:int, format:str="json", user=Depends(identity)):
    with db.connect() as conn:
        snapshot=conn.execute(select(records.c.data).where(records.c.id==key,
            records.c.owner==user.name,records.c.kind=="report")).scalar()
    if snapshot is None:
        raise HTTPException(404,"Report unavailable")
    if format=="json":
        return snapshot
    if format=="pdf":
        return Response(render_pdf(snapshot),media_type="application/pdf",headers={
            "Content-Disposition":f"inline; filename=taoforge-report-{key}.pdf",
            "Cache-Control":"no-store",
        })
    raise HTTPException(400,"Choose json or pdf")

def report_snapshot(conn,owner,key):
    snapshot=conn.execute(select(records.c.data).where(records.c.id==key,
        records.c.owner==owner,records.c.kind=='report')).scalar()
    if snapshot is None: raise HTTPException(404,'Report unavailable')
    return snapshot

class TransactionHash(BaseModel):
    transaction_hash:str=Field(pattern=r'^0x[0-9a-fA-F]{64}$')

class TransactionIntentInput(BaseModel):
    network:Literal['test']='test'
    from_address:str=Field(min_length=46,max_length=50)
    to_address:str=Field(min_length=46,max_length=50)
    amount_rao:int=Field(strict=True,gt=0)
    idempotency_key:str=Field(min_length=12,max_length=96,pattern=r'^[A-Za-z0-9_-]+$')

class TransactionSubmissionInput(BaseModel):
    extrinsic_hash:str=Field(pattern=r'^0x[0-9a-fA-F]{64}$')

class TransactionReceiptInput(BaseModel):
    extrinsic_hash:str=Field(pattern=r'^0x[0-9a-fA-F]{64}$')
    block_hash:str|None=Field(default=None,pattern=r'^0x[0-9a-fA-F]{64}$')
    block_number:int|None=Field(default=None,ge=0)
    finalized:bool=True
    dispatch_success:bool|None=None
    events:list[dict]=[]

def _intent(conn, owner, intent_id):
    row=conn.execute(select(transaction_intents).where(transaction_intents.c.id==intent_id, transaction_intents.c.owner==owner)).mappings().first()
    if not row: raise HTTPException(404,'Transaction intent unavailable')
    return dict(row)

@router.post('/transactions/intents',status_code=201)
def create_transaction_intent(c:TransactionIntentInput,user=Depends(identity)):
    validate_bittensor_address(c.from_address); validate_bittensor_address(c.to_address)
    if c.from_address==c.to_address: raise HTTPException(422,'Sender and recipient must differ.')
    now=datetime.now(timezone.utc).isoformat(); intent_id='ti_'+secrets.token_urlsafe(24)
    with db.begin() as conn:
        existing=conn.execute(select(transaction_intents).where(transaction_intents.c.owner==user.name, transaction_intents.c.idempotency_key==c.idempotency_key)).mappings().first()
        if existing: return dict(existing)
        try:
            conn.execute(insert(transaction_intents).values(id=intent_id,owner=user.name,network=c.network,from_address=c.from_address,to_address=c.to_address,amount_rao=str(c.amount_rao),status='created',idempotency_key=c.idempotency_key,created=now,updated=now))
            conn.execute(insert(transaction_audit).values(intent_id=intent_id,owner=user.name,action='created',detail=c.model_dump(),created=now))
        except IntegrityError as error: raise HTTPException(409,'Transaction intent already exists.') from error
        return _intent(conn,user.name,intent_id)

@router.get('/transactions')
def transaction_history(user=Depends(identity),limit:int=Query(default=50,ge=1,le=200)):
    with db.connect() as conn:
        return [dict(row) for row in conn.execute(select(transaction_intents).where(transaction_intents.c.owner==user.name).order_by(transaction_intents.c.created.desc()).limit(limit)).mappings()]

@router.get('/transactions/{intent_id}')
def transaction_detail(intent_id:str,user=Depends(identity)):
    with db.connect() as conn:
        intent=_intent(conn,user.name,intent_id)
        submission=conn.execute(select(transaction_submissions).where(transaction_submissions.c.intent_id==intent_id)).mappings().first()
        receipt=conn.execute(select(transaction_receipts).where(transaction_receipts.c.intent_id==intent_id)).mappings().first()
        events=[dict(row) for row in conn.execute(select(transaction_events).where(transaction_events.c.intent_id==intent_id).order_by(transaction_events.c.event_index))]
        audit=[dict(row) for row in conn.execute(select(transaction_audit).where(transaction_audit.c.intent_id==intent_id).order_by(transaction_audit.c.id))]
        return {**intent,'submission':dict(submission) if submission else None,'receipt':dict(receipt) if receipt else None,'events':events,'audit':audit}

@router.post('/transactions/{intent_id}/submission',status_code=201)
def record_transaction_submission(intent_id:str,c:TransactionSubmissionInput,user=Depends(identity)):
    now=datetime.now(timezone.utc).isoformat()
    with db.begin() as conn:
        _intent(conn,user.name,intent_id)
        existing=conn.execute(select(transaction_submissions).where(transaction_submissions.c.intent_id==intent_id)).mappings().first()
        if existing:
            if existing['extrinsic_hash'].lower()!=c.extrinsic_hash.lower(): raise HTTPException(409,'Intent already has a different submission.')
            return dict(existing)
        try: conn.execute(insert(transaction_submissions).values(intent_id=intent_id,extrinsic_hash=c.extrinsic_hash,submitted_at=now,status='submitted'))
        except IntegrityError as error: raise HTTPException(409,'Extrinsic was already recorded.') from error
        conn.execute(update(transaction_intents).where(transaction_intents.c.id==intent_id).values(status='submitted',updated=now))
        conn.execute(insert(transaction_audit).values(intent_id=intent_id,owner=user.name,action='submitted',detail={'extrinsic_hash':c.extrinsic_hash},created=now))
        return dict(conn.execute(select(transaction_submissions).where(transaction_submissions.c.intent_id==intent_id)).mappings().one())

@router.post('/transactions/{intent_id}/receipt',status_code=201)
def record_transaction_receipt(intent_id:str,c:TransactionReceiptInput,user=Depends(identity)):
    now=datetime.now(timezone.utc).isoformat()
    with db.begin() as conn:
        _intent(conn,user.name,intent_id)
        submission=conn.execute(select(transaction_submissions).where(transaction_submissions.c.intent_id==intent_id)).mappings().first()
        if not submission or submission['extrinsic_hash'].lower()!=c.extrinsic_hash.lower(): raise HTTPException(409,'Record the matching submission first.')
        existing=conn.execute(select(transaction_receipts).where(transaction_receipts.c.intent_id==intent_id)).mappings().first()
        if existing: return dict(existing)
        conn.execute(insert(transaction_receipts).values(intent_id=intent_id,extrinsic_hash=c.extrinsic_hash,block_hash=c.block_hash,block_number=c.block_number,finalized=int(c.finalized),dispatch_success=None if c.dispatch_success is None else int(c.dispatch_success),events=c.events,verified_at=now))
        conn.execute(update(transaction_intents).where(transaction_intents.c.id==intent_id).values(status='finalized' if c.finalized else 'included',updated=now))
        conn.execute(update(transaction_submissions).where(transaction_submissions.c.intent_id==intent_id).values(status='finalized' if c.finalized else 'included'))
        for index,event_data in enumerate(c.events):
            conn.execute(insert(transaction_events).values(intent_id=intent_id,event_index=index,module=str(event_data.get('module','')),name=str(event_data.get('name','')),data=event_data,created=now))
        conn.execute(insert(transaction_audit).values(intent_id=intent_id,owner=user.name,action='receipt_verified',detail=c.model_dump(),created=now))
        return dict(conn.execute(select(transaction_receipts).where(transaction_receipts.c.intent_id==intent_id)).mappings().one())

@router.post('/transactions/{intent_id}/ticket',status_code=201)
def issue_transaction_ticket(intent_id:str,user=Depends(identity)):
    from reporting import render_ticket_pdf
    now=datetime.now(timezone.utc).isoformat()
    with db.begin() as conn:
        intent=_intent(conn,user.name,intent_id)
        receipt=conn.execute(select(transaction_receipts).where(transaction_receipts.c.intent_id==intent_id)).mappings().first()
        if not receipt or not receipt['finalized'] or receipt['dispatch_success'] is not True:
            raise HTTPException(409,'A ticket requires a finalized receipt with successful dispatch.')
        events=receipt['events'] or []
        transfer=next((event for event in events if str(event.get('name','')).lower()=='transfer'),None)
        if transfer is None: raise HTTPException(409,'Verified transfer event is required before issuing a ticket.')
        existing=conn.execute(select(tickets).where(tickets.c.intent_id==intent_id,tickets.c.owner==user.name)).mappings().first()
        if existing: return dict(existing)
        serial='TF-'+receipt['extrinsic_hash'][2:10].upper()
        payload={**intent,'amount':str(Decimal(intent['amount_rao'])/Decimal(1000000000)),'asset':'TAO','extrinsic_hash':receipt['extrinsic_hash'],'block_hash':receipt['block_hash'],'block_number':receipt['block_number'],'finalized':True,'dispatch_success':True,'events':events,'explorer':f"https://testnet.explorer.opentensor.ai/#/extrinsic/{receipt['extrinsic_hash']}"}
        try: conn.execute(insert(tickets).values(serial=serial,intent_id=intent_id,owner=user.name,data=payload,template_version='1',created=now))
        except IntegrityError as error: raise HTTPException(409,'A ticket already exists for this transaction.') from error
        return dict(conn.execute(select(tickets).where(tickets.c.intent_id==intent_id)).mappings().one())

@router.get('/tickets')
def list_tickets(user=Depends(identity),q:str|None=None,network:str|None=None,limit:int=Query(default=50,ge=1,le=200),offset:int=Query(default=0,ge=0)):
    with db.connect() as conn:
        rows=[dict(row) for row in conn.execute(select(tickets).where(tickets.c.owner==user.name).order_by(tickets.c.created.desc()).offset(offset).limit(limit)).mappings()]
    return [row for row in rows if (not q or q.lower() in row['serial'].lower() or q.lower() in row['data'].get('extrinsic_hash','').lower()) and (not network or row['data'].get('network')==network)]

@router.get('/tickets/{ticket_id}')
def get_ticket(ticket_id:str,user=Depends(identity)):
    with db.connect() as conn:
        row=conn.execute(select(tickets).where(tickets.c.owner==user.name,((tickets.c.serial==ticket_id)|(tickets.c.id==int(ticket_id) if ticket_id.isdigit() else tickets.c.id==0)))).mappings().first()
    if not row: raise HTTPException(404,'Ticket unavailable')
    return dict(row)

@router.get('/tickets/{ticket_id}/export')
def export_ticket(ticket_id:str,format:Literal['pdf','json']='pdf',user=Depends(identity)):
    from reporting import render_ticket_pdf
    row=get_ticket(ticket_id,user)
    if format=='json': return row
    return Response(render_ticket_pdf(row),media_type='application/pdf',headers={'Content-Disposition':f"attachment; filename={row['serial']}.pdf"})

@router.get('/reports/{key}/base')
def base_report(key:int,user=Depends(identity)):
    with db.connect() as conn:
        snapshot=report_snapshot(conn,user.name,key)
        return prepare_base(snapshot)

@router.post('/reports/{key}/base/verify')
async def verify_base_report(key:int,c:TransactionHash,user=Depends(identity)):
    with db.connect() as conn:
        expected=report_hash(report_snapshot(conn,user.name,key))
    consume(db,buckets,'base-verify',20)
    try:
        proof=await verify_receipt(c.transaction_hash,expected)
    except ValueError as error:
        raise HTTPException(400,str(error)) from error
    with db.begin() as conn:
        entries=conn.execute(select(records.c.data).where(records.c.owner==user.name,
            records.c.kind=='base_attestation')).scalars()
        existing=next((entry for entry in entries if entry['report']==key and
                       entry['transaction_hash']==proof['transaction_hash']),None)
        if existing and existing.get('status')=='finalized': return existing
        if existing and existing=={**proof,'report':key,'report_hash':expected}: return existing
        result={**proof,'report':key,'report_hash':expected}
        save(conn,user.name,'base_attestation',result)
        return result


class RegisterSubnet(BaseModel):
    netuid: int = Field(strict=True, ge=0, le=65535)
    network: Literal["finney","test"] = "finney"

@router.get('/integrations/taostats/status')
def taostats_status(user=Depends(identity)):
    return {"configured":taostats_configured(),"mode":"read-only","verified":False}

async def public_stats(operation,*args):
    consume(db,buckets,'taostats',20)
    try:
        return await operation(*args)
    except TaostatsUnavailable as error:
        status=429 if error.retry_after else 503
        headers={'Retry-After':str(error.retry_after)} if error.retry_after else None
        raise HTTPException(status,str(error),headers=headers) from error

@router.get('/subnets/{netuid}/taostats')
async def taostats_subnet(netuid:int,view:Literal['overview','metrics','neurons','history']='overview',
                         page:int=Query(default=1,ge=1,le=50)):
    if not 0 <= netuid <= 65535:
        raise HTTPException(422,'Invalid netuid')
    if view=='history':
        return await public_stats(subnet_history,netuid,page)
    operation={'overview':subnet_details,'metrics':subnet_metrics,'neurons':subnet_neurons}[view]
    return await public_stats(operation,netuid)

@router.get('/integrations/taostats/network')
async def taostats_network():
    return await public_stats(network_stats)

@router.get('/integrations/copay/catalog')
async def public_copay_catalog():
    consume(db,buckets,'copay-catalog',30)
    try:
        return await copay_catalog()
    except CoPayUnavailable as error:
        raise HTTPException(error.status,str(error)) from error

class CoPayQuoteInput(BaseModel):
    params:dict[str,str]=Field(default_factory=dict)
    max_age_seconds:int|None=Field(default=None,ge=0,le=86400)
    max_wait_seconds:int=Field(default=0,ge=0,le=60)
    max_price_usd:Decimal|None=Field(default=None,ge=0,le=100)
    rail:str|None=None

@router.post('/integrations/copay/quote/{resource_id}')
async def public_copay_quote(resource_id:str,body:CoPayQuoteInput):
    consume(db,buckets,'copay-quote',30)
    try:
        return await copay_quote_resource(resource_id,body.params,body.max_age_seconds,
                                          body.max_wait_seconds,body.max_price_usd,body.rail)
    except ValueError as error:
        raise HTTPException(422,str(error)) from error
    except CoPayUnavailable as error:
        raise HTTPException(error.status,str(error)) from error

@router.get('/integrations/copay/account/{address}')
async def public_copay_account(address:str):
    consume(db,buckets,'copay-account',20)
    try: return await copay_account(address)
    except ValueError as error: raise HTTPException(422,str(error)) from error
    except CoPayUnavailable as error: raise HTTPException(error.status,str(error)) from error

@router.get('/integrations/copay/stats')
async def public_copay_stats():
    consume(db,buckets,'copay-stats',20)
    try: return await copay_stats()
    except CoPayUnavailable as error: raise HTTPException(error.status,str(error)) from error

@router.get('/integrations/copay/mcp/tools')
async def public_copay_mcp_tools():
    consume(db,buckets,'copay-mcp',20)
    try: return await copay_mcp_tools()
    except CoPayUnavailable as error: raise HTTPException(error.status,str(error)) from error

class CoPayResearchInput(BaseModel):
    question:str=Field(min_length=3,max_length=240,pattern=r'\S')

@router.post('/integrations/copay/research')
async def copay_research_plan(body:CoPayResearchInput,user=Depends(identity)):
    """Persist a sourced, free quote plan. Never invoke paid fetch or payment tools."""
    consume(db,buckets,'copay-quote',30)
    try:
        listing=await copay_catalog()
        terms=[term.lower() for term in body.question.split() if len(term)>2][:12]
        rows=[]
        for resource in listing['resources']:
            haystack=' '.join(str(resource.get(key,'')) for key in ('id','title','description','tags')).lower()
            if resource.get('method')=='GET' and terms and any(term in haystack for term in terms):
                rows.append(resource)
            if len(rows)>=3: break
        if not rows:
            return {'question':body.question,'source':listing['source'],
                    'observed_at':listing['observed_at'],'recommendations':[],
                    'message':'No matching read-only CoPay resources. No purchase or research record was created.'}
        recommendations=[]
        for resource in rows:
            params=(resource.get('example') or {}).get('query') or {}
            try:
                priced=await copay_quote_resource(resource['id'],params,0,0)
                recommendations.append({'resource_id':resource['id'],'title':resource['title'],
                    'params':params,'quote':priced['quote'],'source':priced['source'],
                    'observed_at':priced['observed_at'],'status':'quoted_only'})
            except (ValueError,CoPayUnavailable) as error:
                recommendations.append({'resource_id':resource['id'],'title':resource['title'],
                    'status':'quote_unavailable','error':str(error)})
        data={'question':body.question,'source':listing['source'],
              'observed_at':datetime.now(timezone.utc).isoformat(),
              'recommendations':recommendations,'payment_status':'disabled',
              'interpretation':'Catalog matches and free quotes only; no paid content was retrieved.'}
        with db.begin() as conn:
            row_id=save(conn,user.name,'copay_research',data)
        return {'id':row_id,**data}
    except CoPayUnavailable as error:
        raise HTTPException(error.status,str(error)) from error

@router.get('/integrations/copay/research')
def copay_research_history(user=Depends(identity)):
    with db.connect() as conn:
        rows=conn.execute(select(records.c.id,records.c.data,records.c.created).where(
            records.c.owner==user.name,records.c.kind=='copay_research').order_by(
            records.c.id.desc()).limit(30)).all()
    return [{'id':row.id,'created':row.created,**row.data} for row in rows]

@router.get('/integrations/taostats/account/{address}')
async def taostats_account(address:str,view:Literal['history','portfolio','validator']='history',
                           page:int=Query(default=1,ge=1,le=50)):
    validate_bittensor_address(address)
    if view=='portfolio': return await public_stats(alpha_portfolio,address)
    return await public_stats(validator_history if view=='validator' else account_history,address,page)

@router.get('/integrations/taostats/price')
async def taostats_price(page:int=Query(default=1,ge=1,le=50)):
    return await public_stats(price_history,page)

@router.get('/integrations/taostats/subnets/{netuid}/trades')
async def taostats_trades(netuid:int,page:int=Query(default=1,ge=1,le=50)):
    if not 0<=netuid<=65535: raise HTTPException(422,'Invalid netuid')
    return await public_stats(subnet_trades,netuid,page)


async def get_catalog(network="finney"):
    try:
        return await {"finney":catalog,"test":test_catalog,"local":local_catalog}[network].get()
    except DiscoveryUnavailable as error:
        raise HTTPException(503, str(error)) from error

from bittensor_chain import (ChainUnavailable, balance as chain_balance, metagraph as chain_metagraph,
    dependency_status, subnet_intelligence, portfolio as chain_portfolio, identity_roles)

ChainNetwork = Literal['finney','test','local']

async def sdk_read(operation,*args):
    consume(db,buckets,'chain-sdk',20)
    try:
        return await operation(*args)
    except ChainUnavailable as error:
        raise HTTPException(503,str(error)) from error

@router.get('/chain/{network}/subnets/{netuid}/metagraph')
async def read_metagraph(network:ChainNetwork,netuid:int):
    if not 0<=netuid<=65535:
        raise HTTPException(422,'Invalid netuid.')
    graph=await sdk_read(chain_metagraph,network,netuid)
    if graph is None:
        raise HTTPException(404,'Subnet metagraph not found.')
    return graph

@router.get('/chain/{network}/balances/{address}')
async def read_chain_balance(network:ChainNetwork,address:str):
    validate_bittensor_address(address)
    return await sdk_read(chain_balance,network,address)

@router.get('/chain/{network}/subnets/{netuid}/intelligence')
async def chain_intelligence(network:ChainNetwork,netuid:int,view:Literal['hyperparameters','weights','bonds']='hyperparameters',
                             page:int=Query(default=1,ge=1,le=3000),mechid:int=Query(default=0,ge=0,le=255)):
    if not 0<=netuid<=65535: raise HTTPException(422,'Invalid netuid')
    return await sdk_read(subnet_intelligence,network,netuid,view,page,mechid)

@router.get('/chain/{network}/portfolios/{address}')
async def chain_portfolio_read(network:ChainNetwork,address:str):
    validate_bittensor_address(address)
    return await sdk_read(chain_portfolio,network,address)

@router.post('/wallet/{network}/{address}/snapshots',status_code=201)
async def save_wallet_snapshot(network:ChainNetwork,address:str,user=Depends(identity)):
    validate_bittensor_address(address)
    portfolio=await chain_portfolio_read(network,address)
    raw=json.dumps(portfolio,sort_keys=True,separators=(',',':')).encode(); integrity=hashlib.sha256(raw).hexdigest()
    with db.begin() as conn:
        existing=conn.execute(select(wallet_snapshots).where(wallet_snapshots.c.owner==user.name,wallet_snapshots.c.address==address,wallet_snapshots.c.network==network,wallet_snapshots.c.block_number==portfolio.get('block_number'),wallet_snapshots.c.source==portfolio.get('source','Bittensor SDK'))).mappings().first()
        if existing:return dict(existing)
        key=conn.execute(insert(wallet_snapshots).values(owner=user.name,address=address,network=network,observed_at=portfolio.get('observed_at',datetime.now(timezone.utc).isoformat()),block_number=portfolio.get('block_number'),source=portfolio.get('source','Bittensor SDK'),data=portfolio,integrity=integrity)).inserted_primary_key[0]
        from wallet_events import contract
        event=contract('portfolio_snapshot',user.name,address,network,{'snapshot_id':key,'block_number':portfolio.get('block_number'),'observed_at':portfolio.get('observed_at'),'source':portfolio.get('source','Bittensor SDK'),'integrity':integrity},'Synthetic local snapshot' if portfolio.get('simulation') else 'Confirmed chain observation',str(key))
        conn.execute(insert(wallet_events).values(event_id=event['event_id'],owner=user.name,address=address,network=network,category=event['category'],classification=event['classification'],payload=event['payload'],status='pending',created=event['created'],attempts=0))
        return {**dict(conn.execute(select(wallet_snapshots).where(wallet_snapshots.c.id==key)).mappings().one()),'event_id':event['event_id']}

@router.get('/wallet/{network}/{address}/snapshots')
def list_wallet_snapshots(network:ChainNetwork,address:str,user=Depends(identity),limit:int=Query(default=50,ge=1,le=200)):
    validate_bittensor_address(address)
    with db.connect() as conn:return [dict(row) for row in conn.execute(select(wallet_snapshots).where(wallet_snapshots.c.owner==user.name,wallet_snapshots.c.address==address,wallet_snapshots.c.network==network).order_by(wallet_snapshots.c.id.desc()).limit(limit)).mappings()]

@router.get('/wallet/{network}/{address}/history')
def wallet_history(network:ChainNetwork,address:str,days:int=Query(default=30,ge=1,le=365),user=Depends(identity)):
    validate_bittensor_address(address)
    from wallet_intelligence import history
    with db.connect() as conn:
        rows=[dict(row) for row in conn.execute(select(wallet_snapshots).where(wallet_snapshots.c.owner==user.name,wallet_snapshots.c.address==address,wallet_snapshots.c.network==network).order_by(wallet_snapshots.c.observed_at.asc())).mappings()]
    return history(rows,days)

@router.get('/wallet/{network}/{address}/alerts')
def list_wallet_alerts(network:ChainNetwork,address:str,user=Depends(identity),unread:bool=False):
    validate_bittensor_address(address)
    with db.connect() as conn:
        where=[wallet_alerts.c.owner==user.name,wallet_alerts.c.address==address]
        if unread:where.append(wallet_alerts.c.read==0)
        return [dict(row) for row in conn.execute(select(wallet_alerts).where(*where).order_by(wallet_alerts.c.id.desc()).limit(100)).mappings()]

class WalletAlertRuleInput(BaseModel):
    category:str=Field(min_length=3,max_length=48,pattern=r'^[a-z_]+$')
    threshold:str=Field(min_length=1,max_length=80)
    enabled:bool=True

@router.get('/wallet/{network}/{address}/alert-rules')
def list_wallet_alert_rules(network:ChainNetwork,address:str,user=Depends(identity)):
    validate_bittensor_address(address)
    with db.connect() as conn:return [dict(row) for row in conn.execute(select(wallet_alert_rules).where(wallet_alert_rules.c.owner==user.name,wallet_alert_rules.c.address==address).order_by(wallet_alert_rules.c.id)).mappings()]

@router.post('/wallet/{network}/{address}/alert-rules',status_code=201)
def upsert_wallet_alert_rule(network:ChainNetwork,address:str,c:WalletAlertRuleInput,user=Depends(identity)):
    validate_bittensor_address(address); now=datetime.now(timezone.utc).isoformat()
    with db.begin() as conn:
        existing=conn.execute(select(wallet_alert_rules).where(wallet_alert_rules.c.owner==user.name,wallet_alert_rules.c.address==address,wallet_alert_rules.c.category==c.category)).mappings().first()
        if existing:
            conn.execute(update(wallet_alert_rules).where(wallet_alert_rules.c.id==existing['id']).values(threshold=c.threshold,enabled=int(c.enabled)))
            return dict(conn.execute(select(wallet_alert_rules).where(wallet_alert_rules.c.id==existing['id'])).mappings().one())
        key=conn.execute(insert(wallet_alert_rules).values(owner=user.name,address=address,category=c.category,threshold=c.threshold,enabled=int(c.enabled),created=now)).inserted_primary_key[0]
        return dict(conn.execute(select(wallet_alert_rules).where(wallet_alert_rules.c.id==key)).mappings().one())

class WalletEventInput(BaseModel):
    category:str=Field(min_length=3,max_length=48,pattern=r'^[a-z_]+$')
    payload:dict
    value:str='0'
    classification:str='Confirmed chain observation'

@router.post('/wallet/{network}/{address}/events',status_code=201)
def create_wallet_event(network:ChainNetwork,address:str,c:WalletEventInput,user=Depends(identity)):
    validate_bittensor_address(address); from wallet_events import contract
    event=contract(c.category,user.name,address,network,{**c.payload,'value':c.value},c.classification)
    now=datetime.now(timezone.utc).isoformat()
    with db.begin() as conn:
        existing=conn.execute(select(wallet_events).where(wallet_events.c.event_id==event['event_id'],wallet_events.c.owner==user.name)).mappings().first()
        if existing:return {'event':dict(existing),'duplicate':True,'alerts':[]}
        key=conn.execute(insert(wallet_events).values(event_id=event['event_id'],owner=user.name,address=address,network=network,category=c.category,classification=c.classification,payload=event['payload'],status='pending',created=now,attempts=0)).inserted_primary_key[0]
        # Alert evaluation is authoritative in the background worker. The API
        # only persists the event and returns its durable pending status.
        return {'event':dict(conn.execute(select(wallet_events).where(wallet_events.c.id==key)).mappings().one()),'duplicate':False,'alerts':[]}

@router.get('/wallet/events/summary')
def wallet_event_summary(user=Depends(identity)):
    with db.connect() as conn:
        rows=conn.execute(select(wallet_events.c.status,wallet_events.c.created,wallet_events.c.processed).where(wallet_events.c.owner==user.name)).all()
    counts={status:sum(1 for row in rows if row.status==status) for status in ('pending','processing','processed','retryable_failure','terminal_failure')}
    pending=[row.created for row in rows if row.status=='pending']
    heartbeat=Path(os.getenv('TAOFORGE_WORKER_HEARTBEAT') or Path(os.getenv('TEMP','/tmp'))/'taoforge-worker-heartbeat')
    return {'counts':counts,'total':len(rows),'oldest_pending':min(pending) if pending else None,'last_processed':max((row.processed for row in rows if row.processed),default=None),'worker_heartbeat':datetime.fromtimestamp(heartbeat.stat().st_mtime,timezone.utc).isoformat() if heartbeat.exists() else None,'expired_leases':sum(1 for row in rows if row.status=='processing')}

@router.post('/wallet/alerts/{alert_id}/read')
def mark_wallet_alert_read(alert_id:int,user=Depends(identity)):
    with db.begin() as conn:
        changed=conn.execute(update(wallet_alerts).where(wallet_alerts.c.id==alert_id,wallet_alerts.c.owner==user.name).values(read=1)).rowcount
        if not changed:raise HTTPException(404,'Alert unavailable')
    return {'id':alert_id,'read':True}

@router.get('/wallet/operation-capabilities')
def wallet_operation_capabilities():
    from wallet_operations import capabilities
    return capabilities()

@router.get('/chain/{network}/identity/{address}')
async def chain_identity_read(network:ChainNetwork,address:str):
    validate_bittensor_address(address)
    return await sdk_read(identity_roles,network,address)

@router.get('/chain/snapshots/{key}/compare/{other}')
def compare_snapshots(key:int,other:int,user=Depends(identity)):
    with db.connect() as conn:
        def get(item):
            data=conn.execute(select(chain_snapshots.c.data).where(chain_snapshots.c.id==item,
                chain_snapshots.c.owner==user.name)).scalar()
            if data is None: raise HTTPException(404,'Snapshot unavailable')
            return data
        before,after=get(key),get(other)
        if (before['network'],before['netuid'])!=(after['network'],after['netuid']):
            raise HTTPException(422,'Compare snapshots from the same network and subnet')
        previous={row['hotkey']:row for row in before['neurons']}
        changes=[]
        for row in after['neurons']:
            old=previous.get(row['hotkey'])
            if old:
                changes.append({'hotkey':row['hotkey'],'uid':row['uid'],**{
                    field:row[field]-old[field] if isinstance(row.get(field),(int,float)) and
                    isinstance(old.get(field),(int,float)) else None for field in ('incentive','dividends','trust')}})
        return {'network':before['network'],'netuid':before['netuid'],'from_block':before['block_number'],
                'to_block':after['block_number'],'changes':changes}

@router.post('/chain/{network}/subnets/{netuid}/snapshots',status_code=201)
async def save_metagraph(network:ChainNetwork,netuid:int,user=Depends(identity)):
    graph=await read_metagraph(network,netuid)
    unique=(chain_snapshots.c.owner==user.name,chain_snapshots.c.network==network,
            chain_snapshots.c.netuid==netuid,chain_snapshots.c.block_number==graph['block_number'])
    with db.begin() as conn:
        try:
            with conn.begin_nested():
                conn.execute(insert(chain_snapshots).values(owner=user.name,network=network,
                    netuid=netuid,block_number=graph['block_number'],data=graph))
        except IntegrityError:
            pass
        saved=conn.execute(select(chain_snapshots.c.id,chain_snapshots.c.data).where(*unique)).one()
    return {'id':saved.id,'snapshot':{**saved.data,'status':'historical snapshot'}}

@router.get('/chain/{network}/subnets/{netuid}/snapshots')
def list_metagraphs(network:ChainNetwork,netuid:int,user=Depends(identity)):
    where=(chain_snapshots.c.owner==user.name,chain_snapshots.c.network==network,
           chain_snapshots.c.netuid==netuid)
    with db.connect() as conn:
        rows=conn.execute(select(chain_snapshots.c.id,chain_snapshots.c.block_number)
            .where(*where).order_by(chain_snapshots.c.block_number.desc()).limit(25)).mappings()
        return [dict(row) for row in rows]

@router.get('/chain/snapshots/{key}')
def retrieve_metagraph(key:int,user=Depends(identity)):
    with db.connect() as conn:
        result=conn.execute(select(chain_snapshots.c.data).where(
            chain_snapshots.c.id==key,chain_snapshots.c.owner==user.name)).scalar()
    if result is None:
        raise HTTPException(404,'Snapshot unavailable in this workspace.')
    return {**result,'status':'historical snapshot'}

@router.get('/subnets/discovery')
async def discover_subnets(network:Literal["finney","test","local"]="finney"):
    return await get_catalog(network)

@router.get('/subnets')
def list_registered_subnets(user=Depends(identity)):
    with db.connect() as conn:
        rows=conn.execute(select(registered_subnets).where(
            registered_subnets.c.owner==user.name
        ).order_by(registered_subnets.c.netuid)).mappings()
        return [{key:value for key,value in row.items() if key!="owner"} for row in rows]

@router.post('/subnets', status_code=201)
async def register_subnet(request:RegisterSubnet,user=Depends(identity)):
    listing=await get_catalog(request.network)
    entry=next((row for row in listing["subnets"] if row["netuid"]==request.netuid),None)
    if entry is None:
        raise HTTPException(404,"Subnet not found in the selected network catalog.")
    row=dict(**entry,network=request.network,observed_at=listing["observed_at"],
             registered_at=datetime.now(timezone.utc).isoformat(),block_hash=listing.get("block_hash"))
    try:
        with db.begin() as conn:
            conn.execute(insert(registered_subnets).values(owner=user.name,**row))
            save(conn,user.name,"audit",f"Registered {request.network} subnet {request.netuid}")
    except IntegrityError as error:
        raise HTTPException(409,"This subnet is already registered in your workspace.") from error
    return row

class BindingInput(BaseModel):
    version:Literal['Local simulation v1','Quality cap v2','Trusted scorer v1','Trusted scorer v2']

def binding_row(conn,owner,network,netuid,version):
    row=conn.execute(select(validator_bindings).where(validator_bindings.c.owner==owner,
        validator_bindings.c.network==network,validator_bindings.c.netuid==netuid,
        validator_bindings.c.version==version)).mappings().first()
    if not row: raise HTTPException(404,'Validator binding unavailable')
    return dict(row)

@router.get('/subnets/{network}/{netuid}/validators')
def list_validators(network:Literal['finney','test'],netuid:int,user=Depends(identity)):
    with db.connect() as conn:
        rows=conn.execute(select(validator_bindings).where(validator_bindings.c.owner==user.name,
            validator_bindings.c.network==network,validator_bindings.c.netuid==netuid)).mappings()
        return [{**dict(row),'current':row['digest']==engine_fingerprint()} for row in rows]

@router.post('/subnets/{network}/{netuid}/validators',status_code=201)
def bind_validator(network:Literal['finney','test'],netuid:int,c:BindingInput,user=Depends(identity)):
    label=f'{"Finney" if network=="finney" else "Test"} SN {netuid}'
    try:
        with db.begin() as conn:
            exists=conn.execute(select(registered_subnets.c.netuid).where(registered_subnets.c.owner==user.name,
                registered_subnets.c.network==network,registered_subnets.c.netuid==netuid)).first()
            if not exists: raise HTTPException(404,'Register the subnet in this workspace first.')
            conn.execute(insert(validator_bindings).values(owner=user.name,network=network,netuid=netuid,
                label=label,version=c.version,digest=engine_fingerprint()))
            adapter_data={'subnet':label,'version':c.version}
            registered=conn.execute(select(records.c.data).where(records.c.owner==user.name,
                records.c.kind=='adapter')).scalars()
            if adapter_data not in registered: save(conn,user.name,'adapter',adapter_data)
            save(conn,user.name,'audit',f'Registered adapter binding for {network} SN {netuid}')
            return binding_row(conn,user.name,network,netuid,c.version)
    except IntegrityError as error:
        raise HTTPException(409,'This validator version is already registered.') from error

@router.post('/subnets/{network}/{netuid}/validators/validate')
def validate_binding(network:Literal['finney','test'],netuid:int,c:BindingInput,user=Depends(identity)):
    with db.begin() as conn:
        row=binding_row(conn,user.name,network,netuid,c.version)
        if row['digest']!=engine_fingerprint():
            raise HTTPException(409,'The pinned engine changed. Register a new adapter version.')
        sample=Config(subnet=row['label'],version=c.version,scenario='Cached response',quality=68)
        evaluate(sample)
        conn.execute(update(validator_bindings).where(validator_bindings.c.id==row['id'])
            .values(validated=datetime.now(timezone.utc).isoformat()))
        save(conn,user.name,'audit',f'Validated adapter binding for {network} SN {netuid}')
        return {**binding_row(conn,user.name,network,netuid,c.version),'mode':'controlled validator execution' if c.version in TRUSTED_VERSIONS else 'local simulation'}

@router.post('/subnets/{network}/{netuid}/validators/repin')
def repin_binding(network:Literal['finney','test'],netuid:int,c:BindingInput,user=Depends(identity)):
    with db.begin() as conn:
        row=binding_row(conn,user.name,network,netuid,c.version)
        current=engine_fingerprint()
        if row['digest']==current: return {**row,'current':True}
        evaluate(Config(subnet=row['label'],version=c.version,scenario='Cached response',quality=68))
        save(conn,user.name,'binding_revision',{'binding_id':row['id'],'version':c.version,
            'previous_digest':row['digest'],'digest':current,'previous_validated':row['validated']})
        conn.execute(update(validator_bindings).where(validator_bindings.c.id==row['id'])
            .values(digest=current,validated=datetime.now(timezone.utc).isoformat()))
        return {**binding_row(conn,user.name,network,netuid,c.version),'current':True}

class HotkeyPlan(BaseModel):
    netuid:int=Field(strict=True,ge=1,le=65535)
    hotkey:str=Field(min_length=46,max_length=50)
    max_burn_tao:Decimal=Field(gt=0,le=1000000,max_digits=16,decimal_places=9)

@router.post('/testnet/hotkey-plans',status_code=201)
def hotkey_plan(c:HotkeyPlan,user=Depends(identity)):
    with db.begin() as conn:
        exists=conn.execute(select(registered_subnets.c.netuid).where(registered_subnets.c.owner==user.name,
            registered_subnets.c.network=='test',registered_subnets.c.netuid==c.netuid)).first()
        if not exists: raise HTTPException(404,'Register this testnet subnet in the workspace first.')
        try:
            plan=registration_commands(c.netuid,c.hotkey,c.max_burn_tao)
        except ValueError as error:
            raise HTTPException(422,str(error)) from error
        key=save(conn,user.name,'hotkey_plan',plan)
        return {'id':key,**plan}

class TestnetReceipt(BaseModel):
    transaction_hash:str=Field(pattern=r'^0x[0-9a-fA-F]{64}$')
    block_number:int=Field(strict=True,ge=0,le=2**32-1)

@router.post('/testnet/receipts/verify')
async def verify_testnet_receipt(c:TestnetReceipt,user=Depends(identity)):
    from chain_receipts import verify_inclusion
    consume(db,buckets,'testnet-receipt',20)
    try: proof=await verify_inclusion(c.transaction_hash,c.block_number)
    except ValueError as error: raise HTTPException(422,str(error)) from error
    except RuntimeError as error: raise HTTPException(503,str(error)) from error
    with db.begin() as conn:
        key=save(conn,user.name,'testnet_receipt',proof)
    return {'id':key,**proof}


install_routes(router,identity)
app.include_router(router,prefix='/api/v1')
app.include_router(router,prefix='/api',include_in_schema=False)
