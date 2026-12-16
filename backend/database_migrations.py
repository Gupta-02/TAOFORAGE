"""Transactional, checksummed SQL migrations for SQLite and PostgreSQL."""
import hashlib
import json
from pathlib import Path

from sqlalchemy import inspect, text

MIGRATIONS=Path(__file__).with_name('migrations')


def migrate(engine, metadata):
    dialect=engine.dialect.name
    if dialect not in ('sqlite','postgresql'): raise RuntimeError('Unsupported database dialect')
    with engine.connect() as conn:
        if dialect=='sqlite': conn.exec_driver_sql('BEGIN IMMEDIATE')
        else:
            conn.begin()
            conn.execute(text('SELECT pg_advisory_xact_lock(724139021)'))
        try:
            conn.exec_driver_sql('CREATE TABLE IF NOT EXISTS schema_migrations '
                '(version VARCHAR(80) PRIMARY KEY, checksum VARCHAR(64) NOT NULL)')
            applied=dict(conn.execute(text('SELECT version, checksum FROM schema_migrations')).all())
            files=sorted(MIGRATIONS.glob('*.json'))
            if not files: raise RuntimeError('Database migrations are missing')
            for path in files:
                raw=path.read_bytes(); contents=json.loads(raw)
                checksum=hashlib.sha256(json.dumps(contents,sort_keys=True,separators=(',',':')).encode()).hexdigest()
                version=path.stem
                if version in applied:
                    if applied[version]!=checksum: raise RuntimeError('Migration checksum mismatch: '+version)
                    continue
                for statement in contents[dialect]: conn.exec_driver_sql(statement)
                conn.execute(text('INSERT INTO schema_migrations(version,checksum) VALUES (:v,:c)'),
                             {'v':version,'c':checksum})
            # Existing pre-migration databases must match the adopted baseline.
            inspector=inspect(conn)
            for table in metadata.sorted_tables:
                if not inspector.has_table(table.name): raise RuntimeError('Missing table: '+table.name)
                actual={c['name'] for c in inspector.get_columns(table.name)}
                missing=set(table.columns.keys())-actual
                if missing: raise RuntimeError('Missing columns in '+table.name+': '+','.join(sorted(missing)))
            conn.commit()
        except Exception:
            conn.rollback(); raise
