# OCI execution acceptance

The operator worker reads TAOFORGE_VALIDATOR_REGISTRY, checks immutable image
identity and source label, and runs each batch with Docker network disabled,
read-only root, a non-root UID, no Linux capabilities, no extra privilege,
bounded CPU, memory, PID count and temporary storage. The API cannot start a
container. Submit only reviewed images in the registry.

Run `python qa_sandbox.py` on every target host. This machine passed the
cgroup v1 and container abuse checks on 16 December 2026. Keep the Docker
socket out of public API containers. See EXECUTION_SECURITY.md.
