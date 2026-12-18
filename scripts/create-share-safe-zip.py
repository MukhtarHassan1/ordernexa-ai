#!/usr/bin/env python3
"""Create a SOURCE-only OrderNexa archive without .git, .env backups or generated data.

Run: python3 scripts/create-share-safe-zip.py --output /path/to/Downloads/OrderNexa_Source_Review.zip
Manually scan source/docs for embedded secrets before sharing: this is not a DLP scanner.
"""
from __future__ import annotations
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = {'apps','database','docs','evals','infra','integrations','sample-data','scripts','services','tests','workflows','.github'}
ROOT_FILES = {'README.md','docker-compose.yml','.gitignore','.editorconfig','.env.example'}
EXCLUDED_DIRS = {'.git','node_modules','venv','.venv','__pycache__','.pytest_cache','.mypy_cache',
                 '.ruff_cache','.next','.idea','dist','build','out','coverage','htmlcov','data',
                 '.data','tmp','temp','logs','postgres_data','odoo_data','redis_data','minio_data','n8n_data'}
EXCLUDED_RELATIVE_PREFIXES = ('evals/reports/', 'sample-data/generated/', 'ordernexa-backups/')
EXCLUDED_EXTS = {'.zip','.tar','.gz','.log','.pem','.key','.p12','.pfx','.db','.sqlite','.sqlite3','.pyc','.swp'}

def allowed(relative: Path) -> bool:
    parts=relative.parts
    if not parts or (parts[0] not in SOURCE_DIRS and not (len(parts)==1 and relative.name in ROOT_FILES)):return False
    if relative.as_posix().startswith(EXCLUDED_RELATIVE_PREFIXES):return False
    if any(p in EXCLUDED_DIRS for p in parts):return False
    if any(p.startswith('.env') and p != '.env.example' for p in parts):return False
    if any('backup' in p.lower() for p in parts):return False
    if relative.suffix.lower() in EXCLUDED_EXTS:return False
    if relative.name.startswith(('credentials','service-account')) and relative.suffix == '.json':return False
    return True

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT.parent/'OrderNexa_Source_Review.zip')
    args=parser.parse_args()
    output=args.output.expanduser().resolve()
    if output.is_relative_to(ROOT):raise SystemExit('Output ZIP must be outside the project directory.')
    output.parent.mkdir(parents=True,exist_ok=True)
    count=0
    with ZipFile(output,'w',compression=ZIP_DEFLATED,compresslevel=8) as z:
        for f in ROOT.rglob('*'):
            if not f.is_file() or f.is_symlink():continue
            rel=f.relative_to(ROOT)
            if allowed(rel):
                z.write(f,arcname=rel.as_posix()); count+=1
    print(f'Source-only ZIP: {output}\nIncluded {count} files.')
    print('IMPORTANT: Review all source/doc files for embedded credentials before sharing.')

if __name__=='__main__':main()
