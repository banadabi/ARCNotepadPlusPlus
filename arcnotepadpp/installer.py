"""User-local installation and ownership-aware MIME association rollback."""
import configparser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from .core import APPLICATIONS, UserError, private_write


def desktop_id(application):
    return 'arcnotepadpp.desktop'


def query_default(mime):
    result = subprocess.run(['xdg-mime', 'query', 'default', mime], capture_output=True,
                            text=True, timeout=10)
    if result.returncode:
        raise UserError('Cannot read file associations; install xdg-utils.')
    value = result.stdout.strip()
    if value and ('\n' in value or not value.endswith('.desktop')):
        raise UserError('xdg-mime returned an invalid application ID.')
    return value


def set_default(application_id, mimes):
    result = subprocess.run(['xdg-mime', 'default', application_id, *mimes],
                            capture_output=True, timeout=15)
    if result.returncode:
        raise UserError('Cannot update file associations with xdg-mime.')


def quote_exec(value):
    value = str(value).replace('%', '%%')
    for character in ('\\', '"', '`', '$'):
        value = value.replace(character, '\\' + character)
    return '"' + value + '"'


def service_menu_path(paths):
    return paths.data.parent / 'kio/servicemenus/arcnotepadpp.desktop'


def default_mimes(application):
    # A text-editor preference must not replace the user's spreadsheet choice.
    return [mime for mime in APPLICATIONS[application][2]
            if mime not in ('text/csv', 'text/tab-separated-values')]


def desktop_text(paths, application):
    return '\n'.join([
        '[Desktop Entry]', 'Type=Application', 'Name=ARCNotepad++',
        'Comment=Open selected local files in the existing Windows Notepad++',
        'Comment[tr]=Seçili yerel dosyaları mevcut Windows Notepad++ ile aç',
        'Exec=' + quote_exec(paths.bin / 'arcnotepadpp') + ' open %F',
        'TryExec=' + str(paths.bin / 'arcnotepadpp'), 'Icon=' + str(paths.data / 'icon.svg'),
        'Terminal=false', 'Categories=Utility;TextEditor;',
        'MimeType=' + ';'.join(APPLICATIONS[application][2]) + ';',
        'StartupNotify=false', '',
    ])


def service_menu_text(paths):
    return '\n'.join([
        '[Desktop Entry]', 'Type=Service', 'MimeType=all/allfiles;',
        'Actions=OpenInARCNotepadPP;', 'X-KDE-Priority=TopLevel',
        '[Desktop Action OpenInARCNotepadPP]', 'Name=Open with ARCNotepad++',
        'Name[tr]=ARCNotepad++ ile aç', 'Icon=' + str(paths.data / 'icon.svg'),
        'Exec=' + quote_exec(paths.bin / 'arcnotepadpp') + ' open %F', '',
    ])


def refresh(paths):
    command = shutil.which('update-desktop-database')
    if command:
        subprocess.run([command, str(paths.applications)], capture_output=True, timeout=20)


def install(paths, source, *, make_defaults=False):
    source = Path(source).resolve()
    manifest_path = paths.data / 'install-manifest.json'
    previous = {}
    if manifest_path.exists():
        try:
            previous = json.loads(manifest_path.read_text())['previous_defaults']
        except (ValueError, KeyError, OSError):
            raise UserError('Existing install manifest is invalid; refusing to overwrite it.') from None
    else:
        candidates = [paths.bin / 'arcnotepadpp', service_menu_path(paths)] + [paths.applications / desktop_id(a) for a in APPLICATIONS]
        if any(p.exists() or p.is_symlink() for p in candidates):
            raise UserError('An unmanaged ARCNotepad++ launcher already exists; move it aside first.')
        if (paths.data / 'lib').exists():
            raise UserError('An unmanaged ARCNotepad++ library directory already exists.')
    # Capture the original defaults before creating an app that could become a fallback.
    if make_defaults:
        for application, (_, _, mimes) in APPLICATIONS.items():
            for mime in default_mimes(application):
                if mime not in previous:
                    value = query_default(mime)
                    previous[mime] = '' if value == desktop_id(application) else value
    paths.data.mkdir(parents=True, exist_ok=True, mode=0o700)
    paths.bin.mkdir(parents=True, exist_ok=True)
    paths.applications.mkdir(parents=True, exist_ok=True)
    library = paths.data / 'lib'
    library.mkdir(exist_ok=True)
    shutil.copytree(source / 'arcnotepadpp', library / 'arcnotepadpp', dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    icon_source = source / 'assets/arcnotepadpp.svg'
    if icon_source.exists():
        shutil.copy2(icon_source, paths.data / 'icon.svg')
    launcher = paths.bin / 'arcnotepadpp'
    text = '#!' + sys.executable + '\nimport sys\nsys.path.insert(0, ' + repr(str(library)) + ')\n'
    text += 'from arcnotepadpp.cli import entrypoint\nentrypoint()\n'
    private_write(launcher, text)
    launcher.chmod(0o755)
    for application in APPLICATIONS:
        private_write(paths.applications / desktop_id(application), desktop_text(paths, application))
    menu = service_menu_path(paths)
    private_write(menu, service_menu_text(paths))
    menu.chmod(0o755)
    private_write(manifest_path, json.dumps({'previous_defaults': previous}, indent=2) + '\n')
    refresh(paths)
    if make_defaults:
        for application, (_, _, mimes) in APPLICATIONS.items():
            set_default(desktop_id(application), default_mimes(application))


def strip_our_associations(paths):
    ours = {desktop_id(a) for a in APPLICATIONS}
    directories = {paths.config.parent.parent, paths.applications}
    for directory in directories:
        for path in directory.glob('*mimeapps.list'):
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            parser.optionxform = str
            try:
                parser.read(path, encoding='utf-8')
            except configparser.Error:
                raise UserError('Cannot safely edit MIME preferences: ' + str(path)) from None
            changed = False
            for section in parser.sections():
                for key, value in list(parser.items(section)):
                    entries = [v for v in value.split(';') if v]
                    remaining = [v for v in entries if v not in ours]
                    if entries != remaining:
                        changed = True
                        if remaining:
                            parser.set(section, key, ';'.join(remaining) + ';')
                        else:
                            parser.remove_option(section, key)
            if changed:
                import io
                output = io.StringIO()
                parser.write(output, space_around_delimiters=False)
                private_write(path, output.getvalue())


def uninstall(paths):
    manifest_path = paths.data / 'install-manifest.json'
    if not manifest_path.exists():
        raise UserError('No managed ARCNotepad++ installation was found.')
    try:
        previous = json.loads(manifest_path.read_text())['previous_defaults']
    except (ValueError, KeyError, OSError):
        raise UserError('Install manifest is invalid; refusing unsafe removal.') from None
    for application, (_, _, mimes) in APPLICATIONS.items():
        for mime in mimes:
            old = previous.get(mime, '')
            if old and query_default(mime) == desktop_id(application):
                if not isinstance(old, str) or not old.endswith('.desktop') or '\n' in old:
                    raise UserError('The saved application ID is invalid.')
                set_default(old, [mime])
    strip_our_associations(paths)
    for application in APPLICATIONS:
        (paths.applications / desktop_id(application)).unlink(missing_ok=True)
    service_menu_path(paths).unlink(missing_ok=True)
    (paths.bin / 'arcnotepadpp').unlink(missing_ok=True)
    shutil.rmtree(paths.data / 'lib', ignore_errors=False)
    (paths.data / 'icon.svg').unlink(missing_ok=True)
    manifest_path.unlink()
    refresh(paths)


def main():
    import argparse
    from .core import Paths
    parser = argparse.ArgumentParser(description='Install ARCNotepad++ for the current user.')
    parser.add_argument('--defaults', action='store_true', help='make Notepad++ the text/source default; preserve CSV/TSV defaults')
    parser.add_argument('--setup', action='store_true', help='run certificate setup after installing')
    options = parser.parse_args()
    if os.geteuid() == 0:
        raise UserError('Run the installer as your desktop user, without sudo.')
    paths = Paths.create()
    install(paths, Path(__file__).resolve().parents[1], make_defaults=options.defaults)
    print('Installed: ' + str(paths.bin / 'arcnotepadpp'))
    print('Next: ' + str(paths.bin / 'arcnotepadpp') + ' setup')
    if options.setup:
        return subprocess.call([str(paths.bin / 'arcnotepadpp'), 'setup'])
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except UserError as error:
        print('ARCNotepad++: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
