from wallet_intelligence import concentration,history
from datetime import datetime,timezone

def test_concentration_is_decimal_safe():
    result=concentration([{'amount':'0.1'},{'amount':'0.2'}])
    assert result['total']=='0.3' and result['largest_percent']=='66.667'

def test_history_does_not_interpolate():
    now=datetime.now(timezone.utc).isoformat()
    result=history([{'observed_at':now,'data':{'balance':'1'},'source':'chain'}],30)
    assert result['coverage']==1 and result['sufficient'] is False and len(result['points'])==1
