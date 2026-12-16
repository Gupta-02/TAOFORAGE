from decimal import Decimal
from datetime import datetime, timezone, timedelta

def concentration(rows, amount_key='amount'):
    values=[Decimal(str(row.get(amount_key,0) or 0)) for row in rows]
    total=sum(values,Decimal(0))
    allocations=[(value/total*Decimal(100)) if total else Decimal(0) for value in values]
    return {'total':str(total),'largest_percent':str(max(allocations,default=Decimal(0)).quantize(Decimal('0.001'))),'allocations_percent':[str(v.quantize(Decimal('0.001'))) for v in allocations],'method':'share of observed supported positions'}

def normalize_snapshot(address,network,source,data,observed_at,block_number=None):
    return {'address':address,'network':network,'source':source,'observed_at':observed_at,'block_number':block_number,'data':data}

def history(rows, days):
    cutoff=datetime.now(timezone.utc)-timedelta(days=days)
    points=[]
    for row in rows:
        try: observed=datetime.fromisoformat(row['observed_at'].replace('Z','+00:00'))
        except (KeyError,ValueError,TypeError): continue
        if observed>=cutoff: points.append({'observed_at':row['observed_at'],'block_number':row.get('block_number'),'source':row.get('source'),'data':row.get('data',{})})
    points.sort(key=lambda p:p['observed_at'])
    return {'days':days,'points':points,'coverage':len(points),'sufficient':len(points)>=2,'note':'Observed persisted snapshots only; no interpolation.'}
