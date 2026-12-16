"""One-time baseline exporter. Refuses to overwrite an existing migration."""
import json
from pathlib import Path

import database_migrations

database_migrations.migrate=lambda *_: None
from api import meta
from sqlalchemy.dialects import sqlite, postgresql
from sqlalchemy.schema import CreateTable, CreateIndex

output=Path(__file__).with_name('migrations')/'0001_initial.json'
if output.exists(): raise SystemExit('Baseline already exists. Add a new migration instead.')
schemas={}
for name,dialect in [('sqlite',sqlite.dialect()),('postgresql',postgresql.dialect())]:
    statements=[]
    for table in meta.sorted_tables:
        statements.append(str(CreateTable(table,if_not_exists=True).compile(dialect=dialect)))
        for index in sorted(table.indexes,key=lambda i:i.name):
            statements.append(str(CreateIndex(index,if_not_exists=True).compile(dialect=dialect)))
    schemas[name]=statements
output.parent.mkdir(exist_ok=True)
output.write_text(json.dumps(schemas,indent=2)+'\n',encoding='utf8')
print(output)
