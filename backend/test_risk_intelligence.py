from risk_intelligence import attribute_positions,evaluate_alert_rule,risk_classification

def test_attribution_does_not_infer_missing_validator():
    result=attribute_positions([{'amount':'1','netuid':1,'validator_hotkey':'5abc'},{'amount':'2','netuid':2}])
    assert len(result['positions'])==1 and result['unattributed']==1

def test_alert_threshold_and_dedupe_key():
    alert=evaluate_alert_rule({'id':4,'category':'balance_change','threshold':'1','enabled':True},{'category':'balance_change','value':'1.50','event_id':'e1','classification':'Confirmed chain observation'})
    assert alert['dedupe_key']=='4:e1'

def test_simulated_classification_stays_separate():
    assert risk_classification(finding={'simulation':True})=='Simulated weakness detected'
