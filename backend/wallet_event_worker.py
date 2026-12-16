from datetime import datetime,timezone,timedelta

def retry_delay(attempt):
    return min(300,2**max(0,attempt-1))

def next_state(attempt,max_attempts=5):
    return ('terminal_failure',None) if attempt>=max_attempts else ('retryable_failure',datetime.now(timezone.utc)+timedelta(seconds=retry_delay(attempt)))

def claimable(status,lease_until,now):
    return status=='pending' or (status=='processing' and lease_until is not None and lease_until<=now)
