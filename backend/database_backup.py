"""SQLite backup/restore to a new file only. PostgreSQL uses pg_dump/pg_restore."""
import argparse
from pathlib import Path
import sqlite3


def copy_database(source,destination):
    source=Path(source).resolve(strict=True)
    destination=Path(destination).resolve()
    if destination.exists() or source==destination: raise ValueError('Destination must be a new file')
    # Exclusive creation prevents overwriting a concurrent backup.
    with destination.open('xb'): pass
    try:
        with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src, sqlite3.connect(destination) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchone()!=('ok',):
                raise ValueError('Backup integrity check failed')
    except Exception:
        destination.unlink(missing_ok=True)
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source'); parser.add_argument('new_destination')
    args=parser.parse_args()
    copy_database(args.source,args.new_destination)
    print('Copy completed and integrity checked')
