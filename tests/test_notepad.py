import tempfile
from pathlib import Path
import unittest

try:
    from arcnotepadpp import core, cli
except ImportError:
    core = cli = None


class NotepadRequirements(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(core, 'Standalone Notepad++ core must exist')
        self.assertIsNotNone(cli, 'Standalone Notepad++ CLI must exist')

    def test_selected_files_share_one_new_notepad_instance_without_restoring_old_tabs(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'session.rdp'
            files = ["\\\\tsclient\\Linux\\Örnek biri.txt", "\\\\tsclient\\Linux\\O'Brien, ikinci.txt"]
            core.write_rdp(target, 'notepadpp', 'C:\\Program Files\\Notepad++\\notepad++.exe', files)
            content = target.read_text(encoding='utf-8-sig')
            self.assertIn('remoteapplicationcmdline:s:-multiInst -nosession "' + files[0] + '" "' + files[1] + '"', content)
            self.assertNotIn('/x ', content)
            self.assertNotIn('EXCEL.EXE', content)

    def test_text_formats_and_unknown_selected_files_use_notepad(self):
        for name in ['readme.txt', 'settings.json', 'query.sql', 'arbitrary.custom']:
            self.assertEqual(cli.choose_application('auto', [name]), 'notepadpp')

    def test_service_does_not_expand_dollar_names_or_expose_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report${USER}.txt'
            command = cli.service_command(core.Paths.create(Path(directory), {}), 'notepadpp', [str(path)])
        self.assertIn('--expand-environment=no', command)
        self.assertIn('--unit=arcnotepadpp-session.service', command)
        self.assertEqual(command[-1], str(path))
        self.assertFalse(any(arg.startswith('/p:') for arg in command))


if __name__ == '__main__':
    unittest.main()
