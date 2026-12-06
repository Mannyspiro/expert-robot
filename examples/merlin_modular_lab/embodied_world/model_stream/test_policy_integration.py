"""Real frozen-policy integration. Provider/auth boundaries are mocked; guard is not."""
import builtins
import copy
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch

from stream_to_drive import Runner, StreamError
from build_notebook import build_notebook

HERE = Path(__file__).resolve().parent
RAW = (HERE / "deepseek_manifest.json").read_bytes()
MANIFEST = json.loads(RAW)
PARENT = "synthetic_folder_123"
POLICY = json.loads((HERE.parent / "model_policy/policy.json").read_bytes())
ROW = next(m for m in POLICY["models"] if m["id"] == MANIFEST["model_id"])


class BoundaryReached(RuntimeError):
    pass


class Tests(unittest.TestCase):
    def runner(self, *, raw=RAW, parsed=None, **changes):
        drive = Mock()
        source = types.SimpleNamespace(get=Mock(), headers={})
        args = dict(manifest_bytes=raw, license_spdx=ROW["license_spdx"],
                    license_sha256=ROW["license_sha256"], estimated_external_usd=0, external_budget_usd=0)
        args.update(changes)
        return Runner(parsed if parsed is not None else MANIFEST, PARENT,
                      drive=drive, source=source, **args), drive, source

    def refused(self, runner, drive, source):
        with self.assertRaises(StreamError):
            runner.run(live=True)
        drive.request.assert_not_called()
        source.get.assert_not_called()

    def notebook(self):
        notebook, _, _ = build_notebook()
        code = [''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code']
        namespace = {}
        with contextlib.redirect_stdout(io.StringIO()):
            for cell in code[:-1]:
                exec(compile(cell, '<embedded-original-code>', 'exec'), namespace)
        namespace.update(RUN_LIVE=True, DESTINATION_FOLDER_ID=PARENT)
        return code[-1], namespace

    def test_missing_admission_info_and_unknown_cost_make_no_provider_request(self):
        drive, source = Mock(), types.SimpleNamespace(get=Mock(), headers={})
        self.refused(Runner(MANIFEST, PARENT, drive=drive, source=source), drive, source)
        for value in (None, 1, -1, True, float('nan')):
            self.refused(*self.runner(estimated_external_usd=value))
        self.refused(*self.runner(external_budget_usd=None))
        self.refused(*self.runner(external_budget_usd=1))

    def test_exact_raw_hash_and_parsed_manifest_both_bind_before_io(self):
        self.refused(*self.runner(raw=RAW + b'\n'))
        changed = copy.deepcopy(MANIFEST)
        changed['files'][0]['sha256'] = '0' * 64
        self.refused(*self.runner(parsed=changed))
        self.refused(*self.runner(license_spdx='Custom'))
        self.refused(*self.runner(license_sha256='0' * 64))
        runner, drive, source = self.runner()
        runner.files = runner.files[:-1]
        self.refused(runner, drive, source)

    def test_exact_zero_cost_reaches_only_first_mocked_drive_boundary(self):
        runner, drive, source = self.runner()
        self.assertEqual(hashlib.sha256(RAW).hexdigest(), ROW['archive_manifest_sha256'])
        receipt = runner.admit_live()
        self.assertTrue(receipt['allowed'])
        self.assertFalse(receipt['model_execution'])
        drive.request.side_effect = BoundaryReached('mock boundary; no network')
        with self.assertRaises(StreamError):
            runner.run(live=True)
        self.assertEqual(drive.request.call_count, 1)
        self.assertTrue(drive.request.call_args.args[1].endswith('/about'))
        source.get.assert_not_called()

    def test_notebook_default_is_offline_and_unknown_cost_blocks_even_auth_imports(self):
        live, ns = self.notebook()
        original_import = builtins.__import__
        def forbid_provider(name, *args, **kwargs):
            if name.startswith('google') or name == 'requests':
                self.fail('provider/auth import reached before admission')
            return original_import(name, *args, **kwargs)
        with patch('builtins.__import__', side_effect=forbid_provider):
            ns['RUN_LIVE'] = False
            with contextlib.redirect_stdout(io.StringIO()):
                exec(live, ns)
            ns['RUN_LIVE'] = True
            with self.assertRaises(ns['StreamError']):
                exec(live, ns)
        self.assertIsNone(ns['ESTIMATED_EXTERNAL_USD'])
        self.assertNotIn('live_runner', ns)

    def test_notebook_altered_raw_or_parsed_manifest_blocks_before_auth(self):
        for mode in ('raw', 'parsed'):
            live, ns = self.notebook()
            ns['ESTIMATED_EXTERNAL_USD'] = 0
            if mode == 'raw':
                ns['MANIFEST_BYTES'] += b'\n'
            else:
                ns['manifest']['files'][0]['sha256'] = '0' * 64
            original_import = builtins.__import__
            def forbid_provider(name, *args, **kwargs):
                if name.startswith('google') or name == 'requests':
                    self.fail('authentication reached for changed manifest')
                return original_import(name, *args, **kwargs)
            with patch('builtins.__import__', side_effect=forbid_provider):
                with self.assertRaises(ns['StreamError']):
                    exec(live, ns)

    def test_notebook_exact_zero_estimate_reaches_mock_authentication_only(self):
        live, ns = self.notebook()
        ns['ESTIMATED_EXTERNAL_USD'] = 0
        names = ['google', 'google.colab', 'google.auth', 'google.auth.transport',
                 'google.auth.transport.requests', 'requests']
        modules = {name: types.ModuleType(name) for name in names}
        authenticate = Mock(side_effect=BoundaryReached('mock auth; no real credentials'))
        modules['google.colab'].auth = types.SimpleNamespace(authenticate_user=authenticate)
        modules['google'].auth = modules['google.auth']
        modules['google.auth'].default = Mock()
        modules['google.auth.transport.requests'].AuthorizedSession = Mock()
        modules['requests'].Session = Mock()
        with patch.dict(sys.modules, modules):
            with self.assertRaises(BoundaryReached):
                exec(live, ns)
        authenticate.assert_called_once_with()
        modules['google.auth'].default.assert_not_called()
        modules['google.auth.transport.requests'].AuthorizedSession.assert_not_called()
        modules['requests'].Session.assert_not_called()
        self.assertNotIn('live_runner', ns)

    def test_previously_admitted_runner_rechecks_and_offline_plan_does_not_admit(self):
        runner, drive, source = self.runner()
        runner.admit_live()
        runner.estimated_external_usd = None
        self.assertTrue(runner.run()['dry_run'])
        self.refused(runner, drive, source)
        live, ns = self.notebook()
        ns['ESTIMATED_EXTERNAL_USD'] = 0
        ns['live_runner'] = ns['Runner'](ns['manifest'], PARENT, manifest_bytes=ns['MANIFEST_BYTES'],
            license_spdx=ns['LICENSE_SPDX'], license_sha256=ns['LICENSE_SHA256'],
            estimated_external_usd=0, drive=drive, source=source)
        ns['ESTIMATED_EXTERNAL_USD'] = None
        with self.assertRaises(ns['StreamError']):
            exec(live, ns)
        drive.request.assert_not_called()
        source.get.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
