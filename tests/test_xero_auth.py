import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
import urllib.parse

spec = importlib.util.spec_from_file_location('auth', Path(__file__).parents[1] / 'scripts/xero/xero_auth.py')
auth = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auth)


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'credentials'
        self.patch = patch.object(auth, 'ROOT', self.root)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.legacy = Path(self.tmp.name) / 'shared'
        legacy = patch.object(auth, 'LEGACY', self.legacy)
        legacy.start()
        self.addCleanup(legacy.stop)

    def test_reuses_shared_app_but_never_its_tokens(self):
        self.legacy.mkdir()
        (self.legacy / 'state.json').write_text(json.dumps(
            {'XERO_CLIENT_ID': 'app', 'XERO_CLIENT_SECRET': 's', 'refresh_token': 'theirs'}))
        (self.legacy / 'refresh_token').write_text('theirs')
        self.assertEqual(auth.load(), {'XERO_CLIENT_ID': 'app', 'XERO_CLIENT_SECRET': 's'})
        self.assertFalse(auth.connected())
        auth.save({'XERO_CLIENT_ID': 'app', 'refresh_token': 'ours'})
        self.assertEqual(auth.load()['refresh_token'], 'ours')
        self.assertEqual((self.legacy / 'refresh_token').read_text(), 'theirs')

    def test_reads_old_config_file_as_data(self):
        self.legacy.mkdir()
        (self.legacy / 'config').write_text('XERO_CLIENT_ID="app"\nOTHER=$(rm -rf ~)\n')
        self.assertEqual(auth.load(), {'XERO_CLIENT_ID': 'app'})

    def test_default_scopes_allow_sending_books_to_xero(self):
        scopes = auth.SCOPES.split()
        for scope in ('offline_access', 'accounting.banktransactions', 'accounting.contacts',
                      'accounting.settings.read'):
            self.assertIn(scope, scopes)
        self.assertNotIn('accounting.transactions', scopes)

    def test_atomic_failure_preserves_previous_credentials(self):
        auth.save({'refresh_token': 'old'})
        with patch.object(auth.os, 'replace', side_effect=OSError('disk failure')):
            with self.assertRaises(OSError):
                auth.save({'refresh_token': 'new'})
        self.assertEqual(auth.load()['refresh_token'], 'old')
        self.assertEqual(list(self.root.glob('.state-*')), [])
        if auth.os.name != 'nt':
            self.assertEqual((self.root / 'state.json').stat().st_mode & 0o777, 0o600)
            self.assertEqual(self.root.stat().st_mode & 0o777, 0o700)

    def test_incomplete_rotation_does_not_overwrite_token(self):
        cfg = {'XERO_CLIENT_ID': 'client', 'refresh_token': 'old'}
        auth.save(cfg)
        with patch.object(auth, 'request', return_value={'access_token': 'access'}):
            with self.assertRaises(RuntimeError):
                auth.exchange(cfg, {'grant_type': 'refresh_token'})
        self.assertEqual(auth.load()['refresh_token'], 'old')

    def test_rotation_persisted_before_access_returned(self):
        cfg = {'XERO_CLIENT_ID': 'client', 'refresh_token': 'old'}
        with patch.object(auth, 'request', return_value={'access_token': 'access', 'refresh_token': 'new'}):
            self.assertEqual(auth.exchange(cfg, {}), 'access')
        self.assertEqual(auth.load()['refresh_token'], 'new')

    def test_callback_rejects_wrong_state_and_path_then_accepts_pkce(self):
        output = io.StringIO()
        errors = []
        handler_checks = []
        class Server:
            timeout = 0
            def __init__(self, address, handler):
                self.handler = handler
            def __enter__(self):
                return self
            def __exit__(self, *_):
                pass
            def handle_request(self):
                link = output.getvalue().splitlines()[0].removeprefix('Open Xero consent: ')
                local = urllib.parse.urlparse(link)
                self_test.assertEqual(local.netloc, '127.0.0.1:8000')
                self_test.assertFalse(local.query)
                headers = {}
                h = self.handler.__new__(self.handler)
                h.path = local.path
                h.send_response = lambda code: self_test.assertEqual(code, 302)
                h.send_header = lambda name, value: headers.update({name: value})
                h.end_headers = lambda: None
                h.do_GET()
                self_test.assertEqual(headers['Cache-Control'], 'no-store')
                remote = urllib.parse.urlparse(headers['Location'])
                self_test.assertEqual(remote.netloc, 'login.xero.com')
                query = urllib.parse.parse_qs(remote.query)
                for path in ['/callback?code=bad&state=wrong', '/other?code=bad&state=' + query['state'][0], '/callback?code=good&state=' + query['state'][0]]:
                    h = self.handler.__new__(self.handler)
                    h.path = path
                    h.wfile = io.BytesIO()
                    h.send_error = lambda code, message: errors.append(code)
                    h.send_response = lambda *_: None
                    h.send_header = lambda *_: None
                    h.end_headers = lambda: None
                    h.do_GET()
                handler_checks.append(query)
        self_test = self
        with redirect_stdout(output), patch.object(auth.http.server, 'HTTPServer', Server), \
                patch.object(auth, 'open_consent_page'), \
                patch.object(auth, 'exchange', return_value='access') as exchange, \
                patch.object(auth, 'request', return_value=[{'tenantName': 'Demo', 'tenantId': 't1'}]):
            auth.setup(type('Args', (), {'web_app': False, 'scopes': auth.SCOPES, 'client_id': 'client'})())
        self.assertEqual(errors, [400, 400])
        form = exchange.call_args.args[1]
        self.assertEqual(form['code'], 'good')
        self.assertGreaterEqual(len(form['code_verifier']), 43)
        self.assertEqual(handler_checks[0]['code_challenge_method'], ['S256'])
        self.assertNotEqual(handler_checks[0]['state'], ['123'])

    def test_network_failure_preserves_saved_token(self):
        import urllib.error
        auth.save({'XERO_CLIENT_ID': 'client', 'refresh_token': 'old'})
        with patch.object(auth.urllib.request, 'urlopen', side_effect=urllib.error.URLError('private details')):
            with self.assertRaisesRegex(RuntimeError, 'network request failed'):
                auth.exchange(auth.load(), {'grant_type': 'refresh_token', 'refresh_token': 'old'})
        self.assertEqual(auth.load()['refresh_token'], 'old')

    def test_first_setup_preserves_app_id_if_browser_does_not_open(self):
        with patch.object(auth.http.server, 'HTTPServer'), \
                patch.object(auth, 'open_consent_page'), \
                patch.object(auth.time, 'monotonic', side_effect=[0, 301]):
            with self.assertRaisesRegex(RuntimeError, 'Authorization timed out'):
                auth.setup(type('Args', (), {'web_app': False, 'scopes': auth.SCOPES, 'client_id': 'first-app'})())
        self.assertTrue(auth.status()['app_configured'])
        self.assertFalse(auth.status()['signed_in'])

    def test_mac_native_browser_opener_receives_local_link(self):
        link = 'http://127.0.0.1:8000/start/synthetic'
        with patch.object(auth.sys, 'platform', 'darwin'), \
                patch.object(auth.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)) as opener, \
                patch.object(auth.webbrowser, 'open') as fallback:
            auth.open_consent_page(link)
        self.assertEqual(['/usr/bin/open', link], opener.call_args.args[0])
        fallback.assert_not_called()

    @unittest.skipUnless(Path('/bin/sh').exists(), 'Unix Xero shell launcher')
    def test_shell_launcher_dispatches_explicit_modes_with_a_minimal_path(self):
        plugin = Path(self.tmp.name) / 'plugin with spaces'
        (plugin / 'scripts/xero').mkdir(parents=True)
        shutil.copy(Path(__file__).parents[1] / 'xero-mcp.sh', plugin)
        (plugin / 'scripts/xero/xero_auth.py').write_text('import json, sys\nprint(json.dumps(sys.argv[1:]))\n')
        using_path = str(Path(auth.sys.executable).parent) + ':/usr/bin:/bin'
        for arguments in ([], ['status'], ['verify'], ['setup', '--client-id', 'synthetic app']):
            with self.subTest(arguments=arguments):
                result = subprocess.check_output(
                    ['/bin/sh', str(plugin / 'xero-mcp.sh'), *arguments],
                    env={**auth.os.environ, 'PATH': using_path}, text=True,
                )
                self.assertEqual(arguments or ['serve'], json.loads(result))

    def test_nested_lock_rejects_concurrent_rotation(self):
        with auth.locked():
            with self.assertRaises(RuntimeError):
                with auth.locked():
                    self.fail('Lock acquired twice')


if __name__ == '__main__':
    unittest.main()
