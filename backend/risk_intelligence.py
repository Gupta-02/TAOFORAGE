from decimal import Decimal

def attribute_positions(positions):
    """Normalize only supplied chain/provider relationships; never infer missing links."""
    known=[p for p in positions if p.get('validator_hotkey') and p.get('netuid') is not None]
    total=sum((Decimal(str(p.get('amount',0) or 0)) for p in known),Decimal(0))
    out=[]
    for p in known:
        item=dict(p); amount=Decimal(str(p.get('amount',0) or 0)); item['allocation_percent']=str((amount/total*100).quantize(Decimal('0.001')) if total else Decimal(0)); item['attribution']='chain/provider supplied'; out.append(item)
    return {'positions':out,'unattributed':len(positions)-len(known),'total':str(total)}

def risk_classification(assessment=None, finding=None, evidence=None, mitigation=None):
    if mitigation and mitigation.get('verified'): return 'Mitigation verified'
    if evidence and evidence.get('mode')=='confirmed chain observation': return 'Confirmed chain observation'
    if assessment and assessment.get('authorized'): return 'Authorized validator assessment'
    if finding and finding.get('simulation'): return 'Simulated weakness detected'
    if assessment: return 'Assessment available'
    return 'No known assessment'

def evaluate_alert_rule(rule, event):
    """Evaluate only observable event values; caller persists the alert idempotently."""
    if not rule.get('enabled',True) or rule.get('category')!=event.get('category'): return None
    threshold=Decimal(str(rule.get('threshold','0')))
    value=Decimal(str(event.get('value',0)))
    if value < threshold:return None
    return {'category':event['category'],'title':event.get('title','Wallet alert'),'message':event.get('message','Supported wallet condition reached.'),'source':event.get('source','chain observation'),'reference':event.get('reference'),'dedupe_key':f"{rule.get('id')}:{event.get('event_id')}",'simulated':event.get('classification')=='Simulated weakness'}
