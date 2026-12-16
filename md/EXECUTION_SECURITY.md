# Execution security

The product runs only bundled, reviewed scorers. The worker starts a separate
Python process for bundled scoring, enforces a 60-second wall-clock deadline,
polls cancellation and fences commits with its database claim. The subprocess
receives a reduced environment. This process boundary is not a sandbox for
arbitrary Python. Synchronous API routes also run bundled code only.

`validator_sandbox.py` defines an operator-only OCI runner with an immutable
image reference, no host mounts, no network, a read-only root, bounded tmpfs,
non-root UID, dropped capabilities, no-new-privileges, CPU/RAM/PID limits,
bounded output and forced cleanup. It requires a trusted Docker daemon.
`qa_sandbox.py` builds a trusted probe and checks the deployed boundaries.

The local Docker probe passed on a cgroup v1 engine. The operator catalog
requires an immutable image digest and a matching source fingerprint label.
Wallet workspaces can pin an approved version and queue offline scoring. Run
the dedicated operator process with a reviewed registry. It checks the OCI
probe before accepting jobs. The public API never owns a Docker socket.
Probe acceptance covers memory and process exhaustion, oversized and malformed
outputs, timeout, cancellation, network isolation and filesystem boundaries.
These tests cover this host and image contract. A target deployment requires
the same acceptance run and review.
Review the image supply chain, host kernel and cleanup behavior and pass
isolation tests on the target host before implementing an execution gate.
Never mount a Docker socket into the public API container.
