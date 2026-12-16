# Local API
OpenAPI is served at /api/openapi.json and Swagger UI at /api/docs. Health is at GET /api/health. Protected routes use the session token directly in the Authorization header. POST /api/reports/{assessment_id} snapshots the caller's assessment. GET /api/reports/{report_id}?format=pdf or format=json returns that snapshot. Records owned by another caller return 404.
## Finney API
GET /api/subnets/discovery returns the read-only catalog and finalized block hash. POST /api/subnets with an integer netuid saves a row from that catalog to the caller's workspace. GET /api/subnets lists the caller's saved rows. Invalid netuids return 404, duplicates return 409 and network failures return 503.
## Versioning
The canonical REST paths are under /api/v1. Legacy /api paths remain compatible and are excluded from the OpenAPI schema. Protected endpoints accept Authorization: Bearer followed by the session token, with raw token compatibility for existing clients. Auth requests can return 429 with Retry-After.
