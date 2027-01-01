"""Private GitHub Releases mirror for complete Kenya Schools backups.

The application remains SQLite-first. A verified ZIP snapshot (SQLite online
backup plus the complete uploads tree) is uploaded as a GitHub Release asset.
The latest verified asset is used to bootstrap an absent/empty local database.
"""
from __future__ import annotations
import hashlib, json, os, sqlite3, tempfile, time, zipfile
from pathlib import Path
from datetime import datetime, timezone
import requests

API = 'https://api.github.com'
TIMEOUT = (15, 180)

def _config():
    token = os.environ.get('GITHUB_BACKUP_TOKEN', '').strip()
    repo = os.environ.get('GITHUB_BACKUP_REPOSITORY', '').strip()
    tag = os.environ.get('GITHUB_BACKUP_RELEASE_TAG', 'kenya-schools-live-backup').strip()
    if not token or not repo or '/' not in repo:
        return None
    return token, repo, tag

def _session(token):
    s = requests.Session()
    s.headers.update({'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json',
                      'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'Kenya-Schools-Backup/1.0'})
    return s

def _row_count(db):
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True, timeout=30)
    try:
        if con.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise RuntimeError('SQLite integrity check failed')
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        return sum(con.execute('SELECT COUNT(*) FROM "' + t.replace('"','""') + '"').fetchone()[0] for t in tables)
    finally: con.close()

def _github_error(response, operation):
    """Raise a useful, secret-safe error from GitHub's JSON error response."""
    try:
        payload = response.json()
    except ValueError:
        payload = response.text[:1500]

    if isinstance(payload, dict):
        message = payload.get('message', str(payload))
        details = payload.get('errors')
        documentation = payload.get('documentation_url')
    else:
        message, details, documentation = str(payload), None, None

    accepted = response.headers.get('X-Accepted-GitHub-Permissions', 'not provided')
    remaining = response.headers.get('X-RateLimit-Remaining', 'not provided')
    retry_after = response.headers.get('Retry-After', 'not provided')
    extra = []
    if details:
        extra.append(f'details={details}')
    if documentation:
        extra.append(f'documentation={documentation}')
    extra_text = '; ' + '; '.join(extra) if extra else ''

    # Never include request headers or the configured token in diagnostics.
    raise RuntimeError(
        f'GitHub {operation} failed: HTTP {response.status_code}; '
        f'message={message}{extra_text}; '
        f'accepted_permissions={accepted}; rate_limit_remaining={remaining}; '
        f'retry_after={retry_after}'
    )


def _release(s, repo, tag):
    r = s.get(f'{API}/repos/{repo}/releases/tags/{tag}', timeout=TIMEOUT)
    if r.status_code == 200:
        return r.json()
    if r.status_code != 404:
        _github_error(r, 'checking the configured release')

    r = s.post(
        f'{API}/repos/{repo}/releases',
        json={
            'tag_name': tag,
            'name': 'Kenya Schools live data backup',
            'body': 'Automatically maintained full database and uploads snapshot. Do not edit manually.',
            'draft': False,
            'prerelease': False,
        },
        timeout=TIMEOUT,
    )
    if not r.ok:
        _github_error(r, 'creating the release')
    return r.json()

def _make_archive(db, uploads, destination):
    tmp_db = destination.with_suffix('.sqlite.tmp')
    src = sqlite3.connect(f'file:{db}?mode=ro', uri=True, timeout=60)
    dst = sqlite3.connect(tmp_db, timeout=60)
    try:
        src.backup(dst)
        dst.commit()
    finally:
        dst.close(); src.close()
    if _row_count(tmp_db) < 0: raise RuntimeError('Invalid database row count')
    digest = hashlib.sha256(tmp_db.read_bytes()).hexdigest()
    manifest = {'format':'kenya-schools-full-backup','version':1,'created_at':datetime.now(timezone.utc).isoformat(),
                'database_sha256':digest,'database_rows':_row_count(tmp_db)}
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
        z.write(tmp_db, 'database.sqlite')
        z.writestr('manifest.json', json.dumps(manifest, indent=2))
        if uploads.exists():
            for p in uploads.rglob('*'):
                if p.is_file(): z.write(p, Path('uploads') / p.relative_to(uploads))
    tmp_db.unlink(missing_ok=True)
    with zipfile.ZipFile(destination) as z:
        bad = z.testzip()
        if bad: raise RuntimeError(f'Backup ZIP integrity failure: {bad}')
    return manifest

def push_full_backup(db, uploads):
    cfg = _config()
    if not cfg: return False
    token, repo, tag = cfg; s = _session(token)
    with tempfile.TemporaryDirectory(prefix='schools-gh-backup-') as td:
        archive = Path(td) / f'kenya-schools-{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")}.zip'
        manifest = _make_archive(Path(db), Path(uploads), archive)
        rel = _release(s, repo, tag)
        upload_url = rel['upload_url'].split('{',1)[0] + '?name=' + archive.name
        with archive.open('rb') as f:
            r = s.post(upload_url, headers={'Content-Type':'application/zip'}, data=f, timeout=TIMEOUT)
        if not r.ok:
            _github_error(r, 'uploading the backup asset')
        asset = r.json()
        # Keep the latest three verified snapshots. Never delete before the new
        # asset has been accepted by GitHub.
        assets = s.get(rel['assets_url'], timeout=TIMEOUT)
        if not assets.ok:
            _github_error(assets, 'listing release assets')
        ordered = sorted(assets.json(), key=lambda a:a.get('created_at',''), reverse=True)
        for old in ordered[3:]:
            deleted = s.delete(old['url'], timeout=TIMEOUT)
            if not deleted.ok:
                _github_error(deleted, 'removing an old backup asset')
        return {'asset':asset.get('name'), 'database_rows':manifest['database_rows'], 'sha256':manifest['database_sha256']}

def restore_if_local_is_empty_or_smaller(db, uploads):
    """Verify local row count against GitHub and restore a larger remote snapshot.

    Before replacing a populated local database, create a SQLite-consistent
    rollback copy. GitHub is the recovery authority once a verified snapshot
    exists; the rollback copy protects local-only changes for reconciliation.
    """
    cfg = _config()
    if not cfg: return {'status':'disabled'}
    token, repo, tag = cfg; s = _session(token)
    rel = s.get(f'{API}/repos/{repo}/releases/tags/{tag}', timeout=TIMEOUT)
    if rel.status_code == 404: return {'status':'no_remote_backup'}
    rel.raise_for_status(); assets = rel.json().get('assets', [])
    assets = sorted([a for a in assets if a.get('name','').endswith('.zip')], key=lambda a:a.get('created_at',''), reverse=True)
    if not assets: return {'status':'no_remote_backup'}
    asset = assets[0]
    db = Path(db); uploads = Path(uploads)
    local_exists = db.exists() and db.stat().st_size > 0
    local_rows = _row_count(db) if local_exists else 0
    with tempfile.TemporaryDirectory(prefix='schools-gh-restore-') as td:
        zpath = Path(td)/'backup.zip'
        response = s.get(asset['url'], headers={'Accept':'application/octet-stream'}, timeout=TIMEOUT)
        response.raise_for_status(); zpath.write_bytes(response.content)
        with zipfile.ZipFile(zpath) as z:
            if z.testzip(): raise RuntimeError('Remote backup ZIP is corrupt')
            manifest = json.loads(z.read('manifest.json'))
            dbbytes = z.read('database.sqlite')
            if hashlib.sha256(dbbytes).hexdigest() != manifest['database_sha256']:
                raise RuntimeError('Remote database checksum mismatch')
            staged = Path(td)/'restored.sqlite'; staged.write_bytes(dbbytes)
            remote_rows = _row_count(staged)
            if remote_rows != int(manifest['database_rows']): raise RuntimeError('Remote database row-count mismatch')
            if local_rows >= remote_rows and local_rows > 0:
                return {'status':'local_at_least_as_complete','local_rows':local_rows,'github_rows':remote_rows,'asset':asset['name']}
            # Preserve the current DB before replacing it, including WAL contents.
            rollback_name = None
            if local_exists:
                backup_dir = db.parent/'backups'; backup_dir.mkdir(parents=True, exist_ok=True)
                rollback = backup_dir/f'pre-github-recovery-{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")}.sqlite'
                source = sqlite3.connect(db, timeout=60); target = sqlite3.connect(rollback, timeout=60)
                try: source.backup(target); target.commit()
                finally: target.close(); source.close()
                rollback_name = rollback.name
            replacement = db.with_suffix('.restore.tmp'); replacement.write_bytes(dbbytes)
            os.replace(replacement, db)
            uploads.mkdir(parents=True, exist_ok=True)
            for name in z.namelist():
                if name.startswith('uploads/') and not name.endswith('/'):
                    relpath = Path(name).relative_to('uploads')
                    target = uploads/relpath; target.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(name) as src, target.open('wb') as dst:
                        while True:
                            chunk = src.read(1024*1024)
                            if not chunk: break
                            dst.write(chunk)
            return {'status':'restored_from_github','local_rows_before':local_rows,'github_rows':remote_rows,
                    'asset':asset['name'],'local_rollback_copy':rollback_name}
