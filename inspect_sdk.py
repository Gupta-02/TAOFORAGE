"""Print supported read contracts from the pinned SDK catalog."""
import json
import bittensor as bt

client=bt.Subtensor('test')
for item in client.reads():
    text=json.dumps(item,default=str)
    name=str(item.get('name',''))
    if any(word in name for word in ('hyperparameter','weight','bond','stake','delegat')):
        print(text)
