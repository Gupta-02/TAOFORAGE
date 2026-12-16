# Security acceptance report

16 December 2026. Local test evidence only.

Wallet namespace registration was closed to password accounts. Existing
ambiguous identities remain stored and their sessions are rejected. Regression
tests cover the route. Wallet challenge origin, signature, expiration and
nonce reuse passed existing tests. Protected workspace records and offline
evaluation history passed ownership checks. The OCI probe passed locally on
Docker Desktop with no network, root filesystem writes, privileges or app
secrets. Memory and process exhaustion, timeout, cancellation, invalid and
oversized output produced failures as expected. npm audit reported zero known
vulnerabilities at check time.

External image approval remains an operator responsibility. OCI acceptance
must be repeated on each deployment host. A full manual penetration test and
real wallet extension matrix have not been completed. This report does not
claim zero undiscovered defects.
