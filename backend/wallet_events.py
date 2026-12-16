from datetime import datetime,timezone
import hashlib,json
def event_key(category,owner,address,payload):
    raw=json.dumps([category,owner,address,payload],sort_keys=True,separators=(',',':')).encode()
    return hashlib.sha256(raw).hexdigest()
def contract(category,owner,address,network,payload,classification='Confirmed chain observation',source_id=None):
    return {'event_id':'we_'+event_key(category,owner,address,payload)[:24],'category':category,'owner':owner,'address':address,'network':network,'created':datetime.now(timezone.utc).isoformat(),'source_id':source_id,'classification':classification,'payload':payload,'idempotency_key':event_key(category,owner,address,payload)}
