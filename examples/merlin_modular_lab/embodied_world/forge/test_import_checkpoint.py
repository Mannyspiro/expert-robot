"""Bounded, offline integration tests against the actual Forge class and core."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
from unittest import mock

import import_checkpoint as adapter


class ForgeCheckpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = adapter.find_merlin_source() if any(
            (p / 'python/merlin/virtual_repository.py').is_file()
            for p in Path(__file__).resolve().parents
        ) else Path(__file__).resolve().parents[2] / 'expert-robot'
        cls.Repository = adapter.load_repository_class(str(cls.source))
        core = Path(__file__).resolve().parent.parent / 'core' / 'world.mjs'
        script = """
          const m = await import(CORE);
          const state = m.createWorld({sessionId:'archive-demo'});
          m.requestProject(state,{requestId:'power-module-1',kind:'power_module'});
          for(let i=0;i<3000 && state.project.status==='running';i++) m.stepWorld(state,{},0.1);
          if(state.project.status!=='completed'||state.artifacts.length!==1) throw new Error('fixture project did not complete');
          process.stdout.write(JSON.stringify(await m.exportWorld(state))+'\\n');
        """.replace('CORE', json.dumps(core.as_uri()))
        run = subprocess.run(['node', '--input-type=module', '-e', script],
                             capture_output=True, timeout=15, check=True)
        cls.raw = run.stdout
        cls.envelope = json.loads(cls.raw)
        cls.state = json.loads(cls.envelope['payload'])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.checkpoint = self.root / 'checkpoint.json'
        self.checkpoint.write_bytes(self.raw)
        self.database = self.root / 'lab.sqlite'
        self.backup = self.root / 'backup.sqlite'

    def tearDown(self):
        self.tmp.cleanup()

    def run_import(self, **kwargs):
        return adapter.import_checkpoint(self.checkpoint, database=self.database,
                                         backup=self.backup, merlin_source=self.source, **kwargs)

    def write_changed_state(self, change):
        state = copy.deepcopy(self.state)
        change(state)
        envelope = dict(self.envelope)
        envelope['payload'] = adapter.canonical_bytes(state).decode('utf-8')
        envelope['sha256'] = hashlib.sha256(envelope['payload'].encode('utf-8')).hexdigest()
        self.checkpoint.write_bytes(adapter.canonical_bytes(envelope))

    def assert_no_destination(self):
        self.assertFalse(self.database.exists())
        self.assertFalse(self.backup.exists())

    def test_real_artifact_exact_checkpoint_and_idempotent_replay(self):
        first = self.run_import()
        self.assertFalse(first['idempotent_replay'])
        self.assertEqual(first['internal_pr']['status'], 'open')
        self.assertTrue(first['integrity']['ok'])
        self.assertTrue(first['main_unchanged'])
        self.assertEqual(first['main_commit_before'], first['main_commit_after'])
        self.assertEqual(first['jobs_enqueued'], 0)
        self.assertEqual(first['check_results_recorded'], 0)
        self.assertEqual(first['verification_status'], 'UNVERIFIED')
        self.assertFalse(first['promotion_authorized'])
        repo = self.Repository(self.database)
        self.assertEqual(repo.read_file(first['branch'], 'world/checkpoint.json'), self.raw)
        self.assertEqual(repo.read_file(first['branch'], 'world/state.json'), self.envelope['payload'].encode('utf-8'))
        artifact = json.loads(repo.read_file(first['branch'], first['artifacts'][0]['path']))
        self.assertEqual(artifact, self.state['artifacts'][0])
        backup_bytes = self.backup.read_bytes()
        event_count = len(repo.events())
        second = self.run_import()
        self.assertTrue(second['idempotent_replay'])
        self.assertTrue(second['backup']['reused'])
        self.assertEqual(second['commit_id'], first['commit_id'])
        self.assertEqual(second['internal_pr'], first['internal_pr'])
        self.assertEqual(second['integrity']['counts'], first['integrity']['counts'])
        self.assertEqual(len(repo.events()), event_count)
        self.assertEqual(self.backup.read_bytes(), backup_bytes)
        self.assertEqual(repo.integrity_report()['counts'],
                         {'blobs': 5, 'commits': 2, 'branches': 2, 'pull_requests': 1, 'jobs': 0})

    def test_hash_mismatch_rejected_before_database_creation(self):
        envelope = dict(self.envelope, sha256='0' * 64)
        self.checkpoint.write_bytes(adapter.canonical_bytes(envelope))
        with self.assertRaisesRegex(adapter.ImportRejected, 'SHA-256 mismatch'):
            self.run_import()
        self.assert_no_destination()

    def test_size_limit_is_enforced_before_json_parse(self):
        self.checkpoint.write_bytes(b' ' * (adapter.MAX_ENVELOPE_BYTES + 1))
        with self.assertRaisesRegex(adapter.ImportRejected, '2,000,000'):
            self.run_import()
        self.assert_no_destination()

    def test_path_traversal_session_and_artifact_paths_rejected(self):
        changes = [
            lambda s: s.update(sessionId='../outside'),
            lambda s: s['artifacts'][0].update(name='../../outside.json'),
            lambda s: s['artifacts'][0].update(path='../../outside.json'),
            lambda s: s['artifacts'][0].update(id='../../outside'),
        ]
        for change in changes:
            with self.subTest(change=changes.index(change)):
                self.write_changed_state(change)
                with self.assertRaises(adapter.ImportRejected):
                    self.run_import()
                self.assert_no_destination()
        self.assertFalse((self.root.parent / 'outside.json').exists())

    def test_private_or_hardware_sources_rejected(self):
        changes = [
            lambda s: s.update(contentClass='private'),
            lambda s: s.update(source='production'),
            lambda s: s['artifacts'][0].update(source='production'),
            lambda s: s['externalSensorSamples'].append({'source':'hardware_unverified'}),
        ]
        for change in changes:
            with self.subTest(change=changes.index(change)):
                self.write_changed_state(change)
                with self.assertRaises(adapter.ImportRejected):
                    self.run_import()
                self.assert_no_destination()

    def test_duplicate_keys_rejected_even_with_matching_payload_hash(self):
        envelope = dict(self.envelope)
        envelope['payload'] = self.envelope['payload'].replace('"sessionId":', '"sessionId":"ignored","sessionId":', 1)
        envelope['sha256'] = hashlib.sha256(envelope['payload'].encode('utf-8')).hexdigest()
        self.checkpoint.write_bytes(adapter.canonical_bytes(envelope))
        with self.assertRaisesRegex(adapter.ImportRejected, 'duplicate'):
            self.run_import()
        self.assert_no_destination()

    def test_invalid_energy_state_rejected_by_actual_shared_core(self):
        self.write_changed_state(lambda s: s['player'].update(energyJ=s['player']['energyJ'] + 100))
        with self.assertRaisesRegex(adapter.ImportRejected, 'shared core'):
            self.run_import()
        self.assert_no_destination()

    def test_foreign_database_is_unchanged(self):
        with sqlite3.connect(self.database) as db:
            db.execute('CREATE TABLE unrelated(value TEXT)')
            db.execute("INSERT INTO unrelated VALUES('synthetic foreign fixture')")
        before = self.database.read_bytes()
        with self.assertRaisesRegex(adapter.ImportRejected, 'not an importer-owned'):
            self.run_import()
        self.assertEqual(self.database.read_bytes(), before)
        self.assertFalse(self.backup.exists())

    def test_canonical_empty_repository_can_be_initialized(self):
        self.Repository(self.database)
        result = self.run_import()
        self.assertTrue(result['main_unchanged'])
        self.assertEqual(result['internal_pr']['status'], 'open')

    def test_actual_protected_main_refuses_direct_commit_and_unverified_merge(self):
        result = self.run_import()
        repo = self.Repository(self.database)
        with self.assertRaisesRegex(ValueError, 'protected branch'):
            repo.commit('main', 'not permitted', {'wrong.json':'{}'})
        blocked = repo.merge_pull_request(result['internal_pr']['pr_id'])
        self.assertEqual(blocked['status'], 'blocked')
        self.assertEqual(set(blocked['missing_checks']), set(repo.CHECK_NAMES))
        self.assertEqual(next(x['commit_id'] for x in repo.branches() if x['name']=='main'), result['main_commit_before'])
        self.assertEqual(repo.required_checks('main'), ['python.compile', 'python.unified_tests', 'hud.javascript_syntax'])

    def test_retry_recovers_commit_written_before_pull_request_failure(self):
        with mock.patch.object(self.Repository, 'open_pull_request', side_effect=RuntimeError('synthetic interruption')):
            with self.assertRaisesRegex(RuntimeError, 'synthetic interruption'):
                self.run_import()
        self.assertFalse(self.backup.exists())
        result = self.run_import()
        self.assertTrue(result['idempotent_replay'])
        self.assertEqual(result['integrity']['counts']['commits'], 2)
        self.assertEqual(result['integrity']['counts']['pull_requests'], 1)
        self.assertTrue(result['main_unchanged'])

    def test_corrupt_backup_is_rejected_without_overwrite(self):
        self.run_import()
        self.backup.write_bytes(b'not a SQLite snapshot')
        damaged = self.backup.read_bytes()
        with self.assertRaises(adapter.ImportRejected):
            self.run_import()
        self.assertEqual(self.backup.read_bytes(), damaged)

    def test_same_database_and_backup_path_is_rejected(self):
        with self.assertRaisesRegex(adapter.ImportRejected, 'backup must differ'):
            adapter.import_checkpoint(self.checkpoint, database=self.database,
                                      backup=self.database, merlin_source=self.source)
        self.assert_no_destination()


if __name__ == '__main__':
    unittest.main()
