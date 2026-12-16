"""Verify tracked-path hygiene and immutability of archived experiment JSON."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ARCHIVES={
 'research/experiment-001/audit.json':'111b98e26cac86bce9d3ad9840ca9ac7fe6cea28',
 'research/experiment-001/metrics.json':'111b98e26cac86bce9d3ad9840ca9ac7fe6cea28',
 'research/experiment-002/integrity_audit.json':'c38a93a43d2e6e3d61635836b3b28f46fb91c1c8',
 'research/experiment-003/manual.json':'68d6dfdda1c7bf370724a02b180929f8fd9934bd',
 'research/experiment-003/push.json':'68d6dfdda1c7bf370724a02b180929f8fd9934bd',
 'research/experiment-004/calibration.json':'3748785c14628c2eab3457b316e6186dfb42cf27',
 'research/experiment-006/warehouse_audit.json':'33c440f8d0d4b0822f0b42d2ca3ee7d17543697f',
 'research/experiment-009/pilot.json':'e94c59264195739ae3b22d33efee26b3b106521d',
 'research/experiment-010/results.json':'4c6dcfecc2ddff0c1f9cf996b2d8ee1c3ce241e8',
 'research/experiment-011/results.json':'5185d8a7146a8576da44cd29604e35e18274bee4',
 'research/experiment-012/results.json':'4b04ad3e4d9f101f85191d3468870df92b62404a',
 'research/experiment-013/results.json':'d64058f24947911553d0159e028fd1b30caa6101',
 'research/experiment-015/baseline.json':'f0e8025ae87fb0e3a466d41812820f0a649c0c27',
 'research/experiment-015/transformer.json':'c43ed77c23db9874e9e6809a64834fad516e3b2c',
}
BANNED_SUFFIXES=('.pem','.key','.p12','.pfx','.sqlite','.sqlite3','.db','.parquet','.json.gz','.pkl','.pickle','.joblib','.safetensors','.pt','.pth','.bin')
def git(*args,root=ROOT):
    return subprocess.check_output(['git',*args],cwd=root)
def prohibited(path):
    p=Path(path);n=p.name.lower()
    return (any(x in ('data','results','.venv','.venv-v2') for x in p.parts) or
            n.endswith(BANNED_SUFFIXES) or (n.startswith('.env') and n!='.env.example') or
            n in ('credentials.json','application_default_credentials.json') or
            (n.startswith('service-account') and n.endswith('.json')))
def verify(root=ROOT):
    root=Path(root)
    names=git('ls-files','-z',root=root).decode().strip('\0').split('\0')
    bad=[p for p in names if prohibited(p)]
    if bad:raise ValueError('Prohibited tracked paths found; inspect locally before release')
    checks=[]
    for path,ref in ARCHIVES.items():
        current=(root/path).read_bytes()
        original=git('show',ref+':'+path,root=root)
        if current!=original:raise ValueError('Archived research evidence changed: '+path)
        checks.append({'path':path,'archive_commit':ref,'sha256':hashlib.sha256(current).hexdigest()})
    return {'tracked_paths':len(names),'prohibited_tracked_paths':0,'unchanged_archives':len(checks),'archives':checks,
            'scope':'Path and archive verification only; not a credential, privacy or security certification'}
if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
