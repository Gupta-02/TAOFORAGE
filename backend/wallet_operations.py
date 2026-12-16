"""Explicit capability registry for wallet operations; no speculative calls."""
OPERATIONS=[
 {'id':'tao_transfer','name':'TAO transfer','networks':['test','finney'],'runtime_call':'balances.transferKeepAlive','status':'implemented','fee_estimation':True,'verification_event':'balances.Transfer'},
 {'id':'root_stake','name':'Root staking','networks':['test','finney'],'runtime_call':None,'status':'read-only preparation','fee_estimation':False,'verification_event':None},
 {'id':'root_unstake','name':'Root unstaking','networks':['test','finney'],'runtime_call':None,'status':'read-only preparation','fee_estimation':False,'verification_event':None},
 {'id':'subnet_stake','name':'Subnet alpha staking','networks':['test','finney'],'runtime_call':None,'status':'read-only preparation','fee_estimation':False,'verification_event':None},
 {'id':'subnet_unstake','name':'Subnet alpha unstaking','networks':['test','finney'],'runtime_call':None,'status':'read-only preparation','fee_estimation':False,'verification_event':None},
 {'id':'delegate','name':'Delegation','networks':['test','finney'],'runtime_call':None,'status':'read-only preparation','fee_estimation':False,'verification_event':None},
 {'id':'undelegate','name':'Undelegation','networks':['test','finney'],'runtime_call':None,'status':'read-only preparation','fee_estimation':False,'verification_event':None},
]
def capabilities(): return {'source':'TaoForge operation registry','operations':OPERATIONS,'note':'Only operations marked implemented may construct transactions; runtime metadata must be checked before enabling additional calls.'}
