# Historical replay

New controlled runs store a content-addressed declarative scoring policy,
interpreter fingerprint, result digest, original input rows and configuration.
Replay checks artifact and result integrity, restores the saved policy and
recomputes the full result from the recorded inputs. A missing artifact or
interpreter mismatch returns 409. Policies are data and cannot import code.

Older runs without an archived policy retain the original fingerprint check.
Their source cannot be reconstructed if that fingerprint is no longer available.
Historical Python interpreters and arbitrary external validator binaries are
not archived or executed. A changed orchestration implementation may produce
an output mismatch, which is reported as such.
