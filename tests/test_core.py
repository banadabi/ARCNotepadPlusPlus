"""Safety and portability requirements for the public integration."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

try:
    from arcnotepadpp import core
except ImportError:
    core = None


class CoreRequirements(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(core, 'The portable ARCNotepad++ core must exist')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)

    def test_xdg_paths_do_not_depend_on_the_original_author_home(self):
        paths = core.Paths.create(self.home, {'XDG_STATE_HOME': str(self.home / 'state')})
        self.assertEqual(paths.state, self.home / 'state/arcnotepadpp')
        self.assertEqual(paths.config, self.home / '.config/arcnotepadpp/config.json')

    def test_turkish_spaces_apostrophes_and_commas_reach_the_same_file(self):
        path = self.home / "Müşteri's, files" / 'Örnek dosya.csv'
        path.parent.mkdir()
        path.write_text('TEST;123\n')
        result = core.windows_files([str(path)], self.home)
        self.assertEqual(result, ["\\\\tsclient\\Linux\\Müşteri's, files\\Örnek dosya.csv"])
        self.assertEqual(path.read_text(), 'TEST;123\n')

    def test_local_file_uri_is_decoded(self):
        path = self.home / 'Örnek dosya.csv'
        path.touch()
        self.assertEqual(core.windows_files([path.as_uri()], self.home)[0],
                         '\\\\tsclient\\Linux\\Örnek dosya.csv')

    def test_remote_uris_and_non_files_are_rejected(self):
        for value in ['file://other-computer/share.csv', 'https://example.com/a.csv', str(self.home)]:
            with self.subTest(value=value), self.assertRaises(core.UserError):
                core.windows_files([value], self.home)

    def test_symlink_outside_shared_home_is_rejected(self):
        outside = self.home.parent / (self.home.name + '-outside.csv')
        outside.touch()
        self.addCleanup(outside.unlink)
        link = self.home / 'link.csv'
        link.symlink_to(outside)
        with self.assertRaises(core.UserError):
            core.windows_files([str(link)], self.home)

    def test_newlines_cannot_inject_rdp_settings(self):
        path = self.home / 'file\nremoteapplicationprogram:s:bad.csv'
        path.touch()
        with self.assertRaises(core.UserError):
            core.windows_files([str(path)], self.home)

    def test_docker_ports_must_be_explicitly_loopback_bound(self):
        ports = {'3389/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '47300'}]}
        self.assertEqual(core.loopback_port(ports, '3389/tcp'), 47300)
        for address in ['0.0.0.0', '::', '', '192.0.2.10']:
            with self.subTest(address=address), self.assertRaises(core.UserError):
                core.loopback_port({'3389/tcp': [{'HostIp': address, 'HostPort': '47300'}]}, '3389/tcp')

    def test_additional_public_binding_is_rejected_even_after_a_local_binding(self):
        local = {'HostIp': '127.0.0.1', 'HostPort': '47300'}
        public = {'HostIp': '0.0.0.0', 'HostPort': '47301'}
        for bindings in [[local, public], [public, local]]:
            with self.subTest(bindings=bindings), self.assertRaises(core.UserError):
                core.loopback_port({'3389/tcp': bindings}, '3389/tcp')

    def test_missing_pin_requires_explicit_first_trust(self):
        path = self.home / 'pin'
        with self.assertRaises(core.UserError):
            core.accept_pin(path, 'a' * 64)
        self.assertFalse(path.exists())
        core.accept_pin(path, 'a' * 64, trust_first=True)
        self.assertEqual(path.read_text().strip(), 'a' * 64)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_changed_certificate_is_not_silently_replaced(self):
        path = self.home / 'pin'
        core.accept_pin(path, 'a' * 64, trust_first=True)
        with self.assertRaises(core.UserError):
            core.accept_pin(path, 'b' * 64, trust_first=True)
        self.assertEqual(path.read_text().strip(), 'a' * 64)
        core.accept_pin(path, 'b' * 64, replace=True)
        self.assertEqual(path.read_text().strip(), 'b' * 64)

    def test_rdp_settings_preserve_quotes_commas_and_apostrophes(self):
        target = self.home / 'session.rdp'
        filename = "\\\\tsclient\\Linux\\O'Brien, Örnek.csv"
        core.write_rdp(target, 'notepadpp', 'C:\\Program Files\\Notepad++\\notepad++.exe', [filename])
        content = target.read_text(encoding='utf-8-sig')
        self.assertIn('remoteapplicationcmdline:s:-multiInst -nosession "' + filename + '"\n', content)
        self.assertIn('remoteapplicationprogram:s:C:\\Program Files\\Notepad++\\notepad++.exe\n', content)
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)

    def test_remoteapp_mode_is_the_first_raw_key_without_an_utf8_bom(self):
        target = self.home / 'session.rdp'
        core.write_rdp(target, 'notepadpp', 'C:\\Notepad++\\notepad++.exe', [])
        self.assertTrue(target.read_bytes().startswith(b'remoteapplicationmode:i:1\n'),
                        'FreeRDP 3.33.1 ignores the first setting when UTF-8 BOM precedes it')

    def test_password_is_stdin_only_and_native_wayland_is_selected(self):
        request = core.invocation(self.home / 'session.rdp', 'user', 'not-a-real-password',
                                  47300, 'a' * 64, self.home)
        self.assertEqual(request.argv, ['sdl-freerdp3', '/args-from:stdin'])
        self.assertNotIn('not-a-real-password', ' '.join(request.argv))
        self.assertIn(b'/p:not-a-real-password\n', request.stdin)
        self.assertNotIn(b'/cert:ignore', request.stdin)
        self.assertEqual(request.env['SDL_VIDEODRIVER'], 'wayland')
        self.assertIn(b'/app:hidef:on', request.stdin)

    def test_credentials_cannot_inject_another_stdin_argument(self):
        with self.assertRaises(core.UserError):
            core.invocation(self.home / 's.rdp', 'user', 'bad\n/cert:ignore',
                            47300, 'a' * 64, self.home)

    def test_supported_client_floor_matches_the_documented_sdl_remoteapp_path(self):
        self.assertTrue(core.version_supported('This is FreeRDP version 3.33.1 (abc)'))
        self.assertTrue(core.version_supported('FreeRDP version 3.34.1'))
        self.assertFalse(core.version_supported('FreeRDP version 3.22.0'))
        self.assertFalse(core.version_supported('unknown'))

    def test_cold_windows_start_retries_rdp_until_the_certificate_is_ready(self):
        self.assertTrue(hasattr(core, 'wait_for_certificate'), 'Cold Windows boots need an RDP readiness wait')
        with patch.object(core, 'certificate_fingerprint',
                          side_effect=[core.UserError('not ready'), core.UserError('not ready'), 'a' * 64]) as fetch:
            with patch.object(core.time, 'sleep') as sleep:
                self.assertEqual(core.wait_for_certificate(47300, timeout=30), 'a' * 64)
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_rdp_readiness_wait_has_a_deadline(self):
        self.assertTrue(hasattr(core, 'wait_for_certificate'), 'RDP readiness waits must be bounded')
        with patch.object(core, 'certificate_fingerprint') as fetch:
            with self.assertRaises(core.UserError):
                core.wait_for_certificate(47300, timeout=0)
        fetch.assert_not_called()


if __name__ == '__main__':
    unittest.main()
