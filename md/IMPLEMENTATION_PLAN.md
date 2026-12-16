# Implementation plan
1. Lock down the existing local path. Verify personal-workspace authorization, durable auth limits, consistent adapter admission, v1 routes and browser reload behavior.
2. Version the evidence contract. Record validated inputs, spec digests, reference and observed outputs, invariant rules and replay compatibility. Retain legacy payload readers.
3. Introduce relational tenancy via migrations. Backfill personal workspaces, test role enforcement on every mutation and export, then add membership management.
4. Add lifecycle services for bounded defensive evaluations. Persist state transitions and logs, verify retries and cancellation, and keep arbitrary executable input outside the service boundary.
5. Add developer access and deployment gates. Use scoped, revocable credentials, documented rate policies, paginated APIs, CLI and CI evidence export. Validate clean and upgraded database installs, backups, restores, worker failures and permissions before shared deployment.
