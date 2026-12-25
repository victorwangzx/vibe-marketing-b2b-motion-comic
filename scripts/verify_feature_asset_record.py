"""Verify durable per-file asset validation evidence without inferring shot C1."""
from pathlib import Path
import hashlib,json

def sha(file):return hashlib.sha256(Path(file).read_bytes()).hexdigest()

def require(reference,base=None):
    file=Path(reference['file'])
    if not file.is_absolute():file=Path(base or Path.cwd())/file
    file=file.resolve()
    if sha(file)!=reference['sha256']:raise ValueError('Feature validation record changed: '+str(file))
    record=json.loads(file.read_text())
    if record.get('status')!='verified-source-assets' or not record.get('scope') or not record.get('evidence'):
        raise ValueError('Feature source validation incomplete: '+str(file))
    for evidence in record['evidence']:
        target=Path(evidence['file']);target=target if target.is_absolute() else file.parent/target
        if sha(target)!=evidence['sha256']:raise ValueError('Feature evidence missing or changed: '+evidence['file'])
    files=set()
    for item in record['sourceStateBindings']:
        source=Path(item['file']);source=(source if source.is_absolute() else file.parent/source).resolve()
        if sha(source)!=item['sha256']:raise ValueError('Validated feature pixels changed: '+str(source))
        files.add(source)
    return files
