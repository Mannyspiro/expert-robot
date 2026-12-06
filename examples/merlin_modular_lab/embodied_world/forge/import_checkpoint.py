#!/usr/bin/env python3
"""Import a synthetic browser checkpoint into an isolated canonical Merlin Forge.

No network, execution queue, protected merge, check attestation or production DB.
The envelope hash checks exact UTF-8 payload bytes, not origin/authenticity.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from functools import lru_cache
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
from urllib.parse import quote


MAX_ENVELOPE_BYTES = 2_000_000
SEED_PATH = 'merlin-synthetic-lab.json'
SEED = {
    'schema': 'merlin-embodied-forge-lab/1', 'source': 'simulation',
    'contentClass': 'synthetic', 'purpose': 'isolated browser checkpoint archive',
    'productionExecutorConnected': False, 'promotionAuthorized': False,
}


class ImportRejected(ValueError):
    """The local checkpoint or destination does not meet this adapter's contract."""


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf-8')


SEED_BYTES = canonical_bytes(SEED) + b'\n'
SEED_TREE = {SEED_PATH: hashlib.sha256(SEED_BYTES).hexdigest()}


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ImportRejected('duplicate JSON object key')
        result[key] = value
    return result


def strict_json(raw):
    def constant(_):
        raise ImportRejected('non-finite JSON number')
    try:
        value = json.loads(raw, object_pairs_hook=_pairs, parse_constant=constant)
        pending = [(value, 0)]
        count = 0
        while pending:
            item, depth = pending.pop()
            count += 1
            if depth > 64 or count > 50_000:
                raise ImportRejected('JSON structure exceeds bounds')
            if isinstance(item, dict):
                pending.extend((v, depth + 1) for v in item.values())
            elif isinstance(item, list):
                pending.extend((v, depth + 1) for v in item)
        return value
    except ImportRejected:
        raise
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise ImportRejected('invalid bounded UTF-8 JSON') from exc


def _identifier(value, label):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', value):
        raise ImportRejected(label + ' must be a bounded safe identifier')
    return value


def read_checkpoint(path, *, node='node'):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ImportRejected('checkpoint must be a regular non-symlink file')
    with path.open('rb') as stream:
        raw = stream.read(MAX_ENVELOPE_BYTES + 1)
    if len(raw) > MAX_ENVELOPE_BYTES:
        raise ImportRejected('checkpoint envelope exceeds 2,000,000 bytes')
    try:
        envelope = strict_json(raw.decode('utf-8'))
        if not isinstance(envelope, dict) or set(envelope) != {'schema', 'encoding', 'payload', 'sha256'}:
            raise ImportRejected('unsupported envelope fields')
        if envelope['schema'] != 'merlin-embodied-export/1' or envelope['encoding'] != 'utf-8':
            raise ImportRejected('unsupported envelope schema or encoding')
        if not isinstance(envelope['payload'], str) or not isinstance(envelope['sha256'], str):
            raise ImportRejected('payload and SHA-256 must be strings')
        payload = envelope['payload'].encode('utf-8')
        digest = hashlib.sha256(payload).hexdigest()
        if not re.fullmatch(r'[0-9a-f]{64}', envelope['sha256']) or digest != envelope['sha256']:
            raise ImportRejected('payload SHA-256 mismatch')
        state = strict_json(envelope['payload'])
    except UnicodeError as exc:
        raise ImportRejected('checkpoint must contain valid UTF-8 text') from exc
    if not isinstance(state, dict) or state.get('schema') != 'merlin-embodied-world/1' or state.get('source') != 'simulation' or state.get('contentClass') != 'synthetic':
        raise ImportRejected('only a declared synthetic simulation world may be imported')
    session = _identifier(state.get('sessionId'), 'sessionId')
    artifacts = state.get('artifacts')
    if not isinstance(artifacts, list) or len(artifacts) > 8:
        raise ImportRejected('artifact count exceeds the bounded world contract')
    seen = set()
    for artifact in artifacts:
        fields = {'id', 'schema', 'source', 'contentClass', 'name', 'mediaType', 'content'}
        if not isinstance(artifact, dict) or set(artifact) != fields:
            raise ImportRejected('unsupported artifact fields; custom archive paths are forbidden')
        if artifact['schema'] != 'merlin-sim-project-artifact/1' or artifact['source'] != 'simulation' or artifact['contentClass'] != 'synthetic' or artifact['mediaType'] != 'application/json':
            raise ImportRejected('only synthetic JSON project artifacts may be imported')
        if not isinstance(artifact['id'], str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}', artifact['id']) or artifact['id'] in seen:
            raise ImportRejected('invalid or duplicate artifact identity')
        seen.add(artifact['id'])
        if not isinstance(artifact['name'], str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\.json', artifact['name']):
            raise ImportRejected('artifact name must be a bounded filename without traversal')
    samples = state.get('externalSensorSamples')
    if not isinstance(samples, list) or any(not isinstance(x, dict) or x.get('source') != 'simulation' for x in samples):
        raise ImportRejected('only synthetic sensor samples may enter this archive')
    executable = shutil.which(node)
    if not executable:
        raise ImportRejected('Node.js is required for the shared world import validator')
    validator = Path(__file__).with_name('validate_checkpoint.mjs')
    try:
        process = subprocess.run([executable, '--max-old-space-size=64', str(validator)],
                                 input=raw, capture_output=True, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ImportRejected('local world validation could not complete') from exc
    if process.returncode != 0:
        raise ImportRejected('checkpoint failed the shared core importWorld validator')
    proof = strict_json(process.stdout)
    if proof != {'schema': 'merlin-world-validation/1', 'valid': True,
                 'sessionId': session, 'artifactCount': len(artifacts)}:
        raise ImportRejected('invalid local validator response')
    return raw, envelope, state


def find_merlin_source(explicit=None):
    candidates = [Path(explicit)] if explicit is not None else list(Path(__file__).resolve().parents)
    for root in candidates:
        module = root / 'python' / 'merlin' / 'virtual_repository.py'
        if module.is_file():
            return root.resolve()
    raise ImportRejected('canonical Merlin source not found; pass --merlin-source REPOSITORY_ROOT')


@lru_cache(maxsize=4)
def load_repository_class(source):
    path = Path(source) / 'python' / 'merlin' / 'virtual_repository.py'
    spec = importlib.util.spec_from_file_location('merlin_canonical_virtual_repository', path)
    if spec is None or spec.loader is None:
        raise ImportRejected('canonical Merlin module could not be loaded')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.VirtualRepository


def _destination(path):
    result = Path(path).absolute()
    # Resolve normal '..' in an explicitly supplied CLI path, but reject symlink
    # destinations/parents. A checkpoint never supplies a filesystem path.
    normalized = Path(os.path.abspath(result))
    if normalized.resolve() != normalized:
        raise ImportRejected('database and backup paths must not contain symlinks')
    if normalized.exists() and not normalized.is_file():
        raise ImportRejected('destination must be a regular file or a new file path')
    return normalized


@contextmanager
def _read_db(path):
    db = sqlite3.connect('file:' + quote(str(path), safe='/') + '?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    try:
        db.execute('PRAGMA query_only=ON')
        yield db
    finally:
        db.close()


def _tree(db, ref):
    row = db.execute('SELECT c.* FROM branches b JOIN commits c ON c.commit_id=b.commit_id WHERE b.name=?', (ref,)).fetchone()
    if row is None:
        return None, None
    return dict(row), strict_json(row['tree_json'])


def _check_lab(path, *, allow_empty):
    if not path.exists():
        if allow_empty:
            return None
        raise ImportRejected('expected isolated lab database is missing')
    try:
        with _read_db(path) as db:
            tables = {x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not tables and allow_empty:
                return None
            if not {'branches', 'commits', 'blobs', 'pull_requests', 'branch_policies'} <= tables:
                raise ImportRejected('database is not an importer-owned synthetic Forge lab')
            main, tree = _tree(db, 'main')
            empty_tables = {'blobs', 'commits', 'branches', 'pull_requests', 'events',
                            'branch_policies', 'check_results', 'check_verifications',
                            'virtual_jobs', 'sqlite_sequence'}
            if main is None and allow_empty and tables <= empty_tables and all(
                db.execute('SELECT COUNT(*) FROM "' + name + '"').fetchone()[0] == 0
                for name in tables
            ):
                return None
            if not main or tree != SEED_TREE or main['parent1'] is not None or main['parent2'] is not None:
                raise ImportRejected('lab main is not the unchanged synthetic seed')
            blob = db.execute('SELECT content FROM blobs WHERE digest=?', (SEED_TREE[SEED_PATH],)).fetchone()
            if blob is None or bytes(blob[0]) != SEED_BYTES:
                raise ImportRejected('synthetic lab seed does not match')
            policy = db.execute("SELECT required_checks_json FROM branch_policies WHERE branch='main'").fetchone()
            if policy is None or set(strict_json(policy[0])) != {'python.compile', 'python.unified_tests', 'hud.javascript_syntax'}:
                raise ImportRejected('protected main baseline checks must remain intact')
            return main['commit_id']
    except sqlite3.Error as exc:
        raise ImportRejected('destination is not a valid isolated Forge lab database') from exc


@contextmanager
def _exclusive_import(database):
    database.parent.mkdir(parents=True, exist_ok=True)
    lock = database.with_name(database.name + '.import.lock')
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ImportRejected('an import lock exists; do not run concurrent imports') from exc
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write((str(os.getpid()) + '\n').encode('ascii'))
        yield
    finally:
        lock.unlink(missing_ok=True)


def _archive_files(raw, envelope, state):
    files = {'world/checkpoint.json': raw, 'world/state.json': envelope['payload'].encode('utf-8')}
    artifacts = []
    for index, artifact in enumerate(state['artifacts'], 1):
        content = canonical_bytes(artifact) + b'\n'
        digest = hashlib.sha256(content).hexdigest()
        path = f'world/artifacts/{index:03d}-{digest[:16]}.json'
        files[path] = content
        artifacts.append({'id': artifact['id'], 'path': path, 'sha256': digest, 'size_bytes': len(content)})
    manifest = {'schema': 'merlin-world-forge-import/1', 'source': 'simulation',
                'contentClass': 'synthetic', 'sessionId': state['sessionId'],
                'payload_sha256': envelope['sha256'],
                'checkpoint_sha256': hashlib.sha256(raw).hexdigest(),
                'verification_status': 'UNVERIFIED', 'promotion_authorized': False,
                'production_executor_connected': False, 'artifacts': artifacts}
    files['world/import_manifest.json'] = canonical_bytes(manifest) + b'\n'
    return files, manifest


def _snapshot_matches(path, branch, expected_tree):
    _check_lab(path, allow_empty=False)
    with _read_db(path) as db:
        commit, tree = _tree(db, branch)
        if not commit or tree != expected_tree:
            raise ImportRejected('existing import or backup has different checkpoint files')
        pull = db.execute("SELECT * FROM pull_requests WHERE source_branch=? AND target_branch='main' ORDER BY pr_id DESC LIMIT 1", (branch,)).fetchone()
        if pull is None or pull['head_commit'] != commit['commit_id']:
            raise ImportRejected('existing snapshot has no matching internal pull request')
        # Read-only backup verification; do not invoke a constructor that might
        # migrate or alter a previously published SQLite snapshot.
        if [x[0] for x in db.execute('PRAGMA integrity_check')] != ['ok'] or list(db.execute('PRAGMA foreign_key_check')):
            raise ImportRejected('existing snapshot failed SQLite integrity checks')
        for blob in db.execute('SELECT digest,content,size_bytes FROM blobs'):
            raw = bytes(blob['content'])
            if len(raw) != blob['size_bytes'] or hashlib.sha256(raw).hexdigest() != blob['digest']:
                raise ImportRejected('existing snapshot contains a corrupt blob')
        for row in db.execute('SELECT * FROM commits'):
            tree_value = strict_json(row['tree_json'])
            body = {'tree': tree_value, 'message': row['message'], 'parent1': row['parent1'], 'parent2': row['parent2']}
            if hashlib.sha256(canonical_bytes(body)).hexdigest() != row['commit_id']:
                raise ImportRejected('existing snapshot contains a corrupt commit')
            if not isinstance(tree_value, dict) or any(db.execute('SELECT 1 FROM blobs WHERE digest=?', (digest,)).fetchone() is None for digest in tree_value.values()):
                raise ImportRejected('existing snapshot references a missing blob')
        return {'commit_id': commit['commit_id'], 'pr_id': pull['pr_id'], 'status': pull['status']}


def _file_sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(131072), b''):
            digest.update(chunk)
    return digest.hexdigest()


def import_checkpoint(checkpoint, *, database, backup, merlin_source=None, node='node'):
    raw, envelope, state = read_checkpoint(checkpoint, node=node)
    source = find_merlin_source(merlin_source)
    Repository = load_repository_class(str(source))
    database, backup = _destination(database), _destination(backup)
    if database == backup or (database.exists() and backup.exists() and os.path.samefile(database, backup)):
        raise ImportRejected('backup must differ from the live database')
    input_path = Path(checkpoint).resolve()
    if input_path in {database, backup}:
        raise ImportRejected('checkpoint input must differ from both destinations')
    files, manifest = _archive_files(raw, envelope, state)
    session = re.sub(r'[^a-z0-9-]+', '-', state['sessionId'].lower()).strip('-')[:48] or 'session'
    branch = f'world/{session}-{envelope["sha256"][:16]}'
    expected_tree = {**SEED_TREE, **{path: hashlib.sha256(data).hexdigest() for path, data in files.items()}}
    _check_lab(database, allow_empty=True)  # Refuse foreign databases before any write.
    if backup.exists():
        live = _snapshot_matches(database, branch, expected_tree)
        prior = _snapshot_matches(backup, branch, expected_tree)
        if live['commit_id'] != prior['commit_id'] or live['pr_id'] != prior['pr_id']:
            raise ImportRejected('backup does not match this lab import')
    with _exclusive_import(database):
        _check_lab(database, allow_empty=True)
        repository = Repository(database)
        if not repository.branches():
            repository.initialize({SEED_PATH: SEED_BYTES})
        main_before = _check_lab(database, allow_empty=False)
        before = repository.integrity_report()
        if not before['ok']:
            raise ImportRejected('live lab failed canonical integrity_report')
        branches = {item['name']: item['commit_id'] for item in repository.branches()}
        replay = branch in branches and branches[branch] != main_before
        if branch not in branches:
            repository.create_branch(branch, 'main')
        else:
            with _read_db(database) as db:
                _, existing_tree = _tree(db, branch)
            if existing_tree not in (SEED_TREE, expected_tree):
                raise ImportRejected('digest branch already contains different data; it will not be changed')
        commit = repository.commit(branch, 'Import synthetic world checkpoint ' + envelope['sha256'], files)
        pulls = [p for p in repository.pull_requests() if p['source_branch'] == branch and p['target_branch'] == 'main']
        pull = pulls[0] if pulls else repository.open_pull_request(branch, 'main', 'Review synthetic world ' + state['sessionId'])
        if pull['head_commit'] != commit['commit_id']:
            raise ImportRejected('internal PR is not bound to this checkpoint commit')
        after = repository.integrity_report()
        if not after['ok'] or _check_lab(database, allow_empty=False) != main_before:
            raise ImportRejected('post-import integrity or protected-main check failed')
        backup_reused = backup.exists()
        if not backup_reused:
            repository.backup_to(backup)
        snapshot = _snapshot_matches(backup, branch, expected_tree)
        if snapshot['commit_id'] != commit['commit_id'] or snapshot['pr_id'] != pull['pr_id']:
            raise ImportRejected('backup readback is not bound to the imported PR')
        return {
            'schema': 'merlin-world-forge-receipt/1', 'source': 'simulation', 'contentClass': 'synthetic',
            'sessionId': state['sessionId'], 'payload_sha256': envelope['sha256'],
            'database': str(database), 'branch': branch, 'commit_id': commit['commit_id'],
            'internal_pr': {'pr_id': pull['pr_id'], 'status': pull['status'], 'target': 'main'},
            'main_commit_before': main_before, 'main_commit_after': main_before,
            'main_unchanged': True, 'idempotent_replay': replay,
            'artifacts': manifest['artifacts'], 'integrity': after,
            'backup': {'path': str(backup), 'sha256': _file_sha(backup), 'verified_readback': True,
                       'reused': backup_reused, 'scope': 'snapshot containing this checkpoint import'},
            'validation': {'shared_core_importWorld': True, 'core_sha256': _file_sha(Path(__file__).parent.parent / 'core' / 'world.mjs'),
                           'canonical_repository_sha256': _file_sha(source / 'python' / 'merlin' / 'virtual_repository.py')},
            'verification_status': 'UNVERIFIED', 'promotion_authorized': False,
            'production_executor_connected': False, 'jobs_enqueued': 0, 'check_results_recorded': 0,
        }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoint', type=Path)
    parser.add_argument('--database', type=Path, required=True, help='New or importer-owned synthetic SQLite lab only')
    parser.add_argument('--backup', type=Path, required=True, help='Create-only snapshot; a matching prior import snapshot may be reused')
    parser.add_argument('--merlin-source', type=Path, help='Repository root containing python/merlin/virtual_repository.py; otherwise find an ancestor')
    parser.add_argument('--node', default='node', help='Local Node.js executable for the shared core validator')
    args = parser.parse_args(argv)
    try:
        receipt = import_checkpoint(args.checkpoint, database=args.database, backup=args.backup,
                                    merlin_source=args.merlin_source, node=args.node)
    except (ImportRejected, OSError, sqlite3.Error) as exc:
        parser.exit(2, 'Import rejected: ' + str(exc) + '\n')
    print(json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
