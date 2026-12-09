"""ARCNotepad++ command line and one resource-limited native Wayland session."""
import argparse
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from . import __version__
from .core import (APPLICATIONS, Paths, UserError, WinBoat, accept_pin,
                   invocation, local_files, private_write, run_command,
                   version_supported, wait_for_certificate, windows_files, write_rdp)

UNIT = 'arcnotepadpp-session.service'


def choose_application(application, files):
    if application not in ('auto', 'notepadpp'):
        raise UserError('Select the Notepad++ application.')
    return 'notepadpp'


def dependency_checks():
    checks = []
    for command in ['docker', 'sdl-freerdp3', 'systemctl', 'systemd-run', 'xdg-mime']:
        checks.append({'name': command, 'ok': bool(shutil.which(command)),
                       'detail': 'installed' if shutil.which(command) else 'missing'})
    checks.append({'name': 'PyYAML', 'ok': importlib.util.find_spec('yaml') is not None,
                   'detail': 'Python YAML reader'})
    native = bool(os.environ.get('WAYLAND_DISPLAY') and os.environ.get('XDG_RUNTIME_DIR'))
    checks.append({'name': 'Wayland session', 'ok': native,
                   'detail': 'native Wayland is the tested backend; no automatic X11 fallback'})
    if shutil.which('sdl-freerdp3'):
        try:
            result = subprocess.run(['sdl-freerdp3', '/version'], capture_output=True,
                                    text=True, timeout=5)
            checks.append({'name': 'FreeRDP >= 3.33.1',
                           'ok': result.returncode == 0 and version_supported(result.stdout + result.stderr),
                           'detail': 'SDL RemoteApp support is required'})
        except (OSError, subprocess.TimeoutExpired):
            checks.append({'name': 'FreeRDP >= 3.33.1', 'ok': False, 'detail': 'version check failed'})
    if shutil.which('systemctl'):
        try:
            result = subprocess.run(['systemctl', '--user', 'show-environment'],
                                    capture_output=True, timeout=5)
            checks.append({'name': 'systemd user manager', 'ok': result.returncode == 0,
                           'detail': 'needed for the bounded Notepad++ client session'})
        except (OSError, subprocess.TimeoutExpired):
            checks.append({'name': 'systemd user manager', 'ok': False, 'detail': 'unavailable'})
    if shutil.which('systemd-run'):
        try:
            result = subprocess.run(['systemd-run', '--help'], capture_output=True, text=True, timeout=5)
            checks.append({'name': 'literal systemd arguments', 'ok': '--expand-environment' in result.stdout,
                           'detail': 'systemd-run must support --expand-environment=no'})
        except (OSError, subprocess.TimeoutExpired):
            checks.append({'name': 'literal systemd arguments', 'ok': False, 'detail': 'feature check failed'})
    return checks


def require_dependencies():
    missing = [c['name'] for c in dependency_checks() if not c['ok']]
    if missing:
        raise UserError('Missing requirements: ' + ', '.join(missing) + '. Run arcnotepadpp doctor; see the setup guide.')


def doctor(paths, *, output_json=False):
    checks = dependency_checks()
    try:
        vm = WinBoat(paths)
        vm.credentials()
        checks.append({'name': 'WinBoat configuration', 'ok': True,
                       'detail': 'literal credentials found; values are not displayed'})
        rdp_port, api_port = vm.inspect(start=False)
        checks.append({'name': 'local VM ports', 'ok': True,
                       'detail': f'RDP 127.0.0.1:{rdp_port}; guest API 127.0.0.1:{api_port}'})
        checks.append({'name': 'certificate pin', 'ok': vm.pin_path.is_file(),
                       'detail': 'run arcnotepadpp setup to establish first trust'})
    except UserError as error:
        checks.append({'name': 'WinBoat configuration/VM', 'ok': False, 'detail': str(error)})
    report = {'version': __version__, 'ok': all(c['ok'] for c in checks), 'checks': checks}
    if output_json:
        print(json.dumps(report, indent=2))
    else:
        print('ARCNotepad++ ' + __version__ + ' — dependency and local VM checks')
        for check in checks:
            print(('OK   ' if check['ok'] else 'FAIL ') + check['name'] + ': ' + check['detail'])
        print('Tested: CachyOS + KDE Wayland + SDL FreeRDP 3.33.1; Notepad++ interactive verification is documented in the README.')
    return 0 if report['ok'] else 1


def setup(paths, options):
    require_dependencies()
    vm = WinBoat(paths, compose=options.compose, container=options.container)
    port, api = vm.inspect(start=True)
    fingerprint = wait_for_certificate(port, timeout=vm.timeout)
    known = vm.pin_path.read_text().strip() if vm.pin_path.exists() else None
    print('Local Windows SHA-256 certificate fingerprint:\n' + fingerprint)
    if known != fingerprint:
        if known and not options.replace_certificate:
            raise UserError('The certificate changed. Verify Windows first, then use --replace-certificate explicitly.')
        if not options.trust_local_certificate:
            if not sys.stdin.isatty() or input('Trust this certificate from your local WinBoat VM? [y/N] ').strip().lower() not in ('y', 'yes'):
                raise UserError('Certificate was not trusted; no pin was changed.')
    accept_pin(vm.pin_path, fingerprint, trust_first=True, replace=options.replace_certificate)
    values = {'compose': str(vm.compose_path)}
    if vm.container_override:
        values['container'] = vm.container_override
    private_write(paths.config, json.dumps(values, indent=2) + '\n')
    detected = []
    for name in APPLICATIONS:
        try:
            vm.application(name, api)
            detected.append(APPLICATIONS[name][1])
        except UserError:
            pass
    print('Setup complete. Detected: ' + (', '.join(detected) or 'Notepad++ not found; install it inside the existing Windows VM'))
    return 0


def service_command(paths, application, files):
    command = ['systemd-run', '--user', '--collect', '--expand-environment=no', '--unit=' + UNIT,
               '--property=MemoryMax=1G', '--property=CPUQuota=100%']
    for name in ['DISPLAY', 'WAYLAND_DISPLAY', 'XDG_RUNTIME_DIR', 'DBUS_SESSION_BUS_ADDRESS',
                 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_STATE_HOME', 'HOME']:
        if name in os.environ:
            command.append('--setenv=' + name + '=' + os.environ[name])
    # Works both from a source checkout and from the user-local copied package.
    script = 'import sys;sys.path.insert(0,' + repr(str(Path(__file__).resolve().parents[1])) + ');'
    script += 'from arcnotepadpp.cli import entrypoint;entrypoint()'
    command += [sys.executable, '-c', script, 'open', '--session', '--app', application, '--', *files]
    return command


def open_files(paths, options):
    host_files = [str(path) for path in local_files(options.files, paths.home)]
    application = choose_application(options.app, host_files)
    files = windows_files(host_files, paths.home)
    require_dependencies()
    vm = WinBoat(paths)
    vm.credentials()
    if not vm.pin_path.exists():
        raise UserError('First run arcnotepadpp setup to trust the local Windows certificate.')
    paths.state.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not options.session:
        with (paths.state / 'launch.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            subprocess.run(['systemctl', '--user', 'stop', UNIT], capture_output=True, timeout=20)
            run_command(service_command(paths, application, host_files), timeout=20)
        return 0
    port, api = vm.inspect(start=True)
    fingerprint = wait_for_certificate(port, timeout=vm.timeout)
    accept_pin(vm.pin_path, fingerprint)
    executable = vm.application(application, api)
    settings = paths.state / 'session.rdp'
    write_rdp(settings, application, executable, files)
    _, username, password = vm.credentials()
    request = invocation(settings, username, password, port, fingerprint, paths.home)
    log = paths.state / 'connection.log'
    descriptor = os.open(log, os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
    try:
        with os.fdopen(descriptor, 'ab') as output:
            result = subprocess.run(request.argv, input=request.stdin, env=request.env,
                                    stdout=output, stderr=output)
    finally:
        settings.unlink(missing_ok=True)
    if result.returncode not in (0, 1, 12, 145):
        raise UserError(f'Notepad++ connection ended with status {result.returncode}. See {log}')
    return 0


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    commands = {'open', 'setup', 'doctor', 'stop', 'uninstall'}
    if arguments and arguments[0] not in commands and arguments[0] not in ('--help', '-h', '--version'):
        arguments.insert(0, 'open')
    parser = argparse.ArgumentParser(prog='arcnotepadpp', description='Open local files in the existing Windows Notepad++ from your Linux file manager.')
    parser.add_argument('--version', action='version', version='ARCNotepad++ ' + __version__)
    sub = parser.add_subparsers(dest='command', required=True)
    launch = sub.add_parser('open', help='open local documents in Notepad++')
    launch.add_argument('--app', choices=['auto', *APPLICATIONS], default='auto')
    launch.add_argument('--session', action='store_true', help=argparse.SUPPRESS)
    launch.add_argument('files', nargs='*')
    configure = sub.add_parser('setup', help='discover the local WinBoat VM and pin its certificate')
    configure.add_argument('--compose', help='custom WinBoat Docker Compose path')
    configure.add_argument('--container', help='custom existing Docker container name')
    configure.add_argument('--trust-local-certificate', action='store_true', help='explicitly trust the first local VM certificate without a prompt')
    configure.add_argument('--replace-certificate', action='store_true', help='allow replacement after verifying a changed Windows certificate')
    diagnose = sub.add_parser('doctor', help='check requirements without starting or changing the VM')
    diagnose.add_argument('--json', action='store_true')
    sub.add_parser('stop', help='disconnect the client; leave Windows and documents running')
    sub.add_parser('uninstall', help='remove the user-local integration and restore owned defaults')
    options = parser.parse_args(arguments)
    paths = Paths.create()
    if options.command == 'doctor':
        return doctor(paths, output_json=options.json)
    if options.command == 'setup':
        return setup(paths, options)
    if options.command in ('stop', 'uninstall'):
        subprocess.run(['systemctl', '--user', 'stop', UNIT], capture_output=True, timeout=20)
        if options.command == 'uninstall':
            from .installer import uninstall
            uninstall(paths)
            print('ARCNotepad++ removed. Configuration/pins and the existing Windows VM were kept.')
        return 0
    return open_files(paths, options)


def entrypoint():
    try:
        raise SystemExit(main())
    except UserError as error:
        message = str(error)
        print('ARCNotepad++: ' + message, file=sys.stderr)
        if '--session' in sys.argv and shutil.which('kdialog'):
            subprocess.run(['kdialog', '--title', 'ARCNotepad++', '--error', message], timeout=120)
        raise SystemExit(1)
    except (OSError, subprocess.TimeoutExpired):
        print('ARCNotepad++: a local command or file operation failed. Run arcnotepadpp doctor.', file=sys.stderr)
        raise SystemExit(1)
