"""Portable paths, safe document mapping and the existing WinBoat connection."""
from dataclasses import dataclass
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import socket
import ssl
import struct
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request


class UserError(Exception):
    """An actionable error whose message is safe to display without secrets."""


APPLICATIONS = {
    'notepadpp': ('notepad++.exe', 'Notepad++', [
        'text/plain', 'text/markdown', 'application/json', 'application/xml', 'text/xml',
        'text/x-python', 'application/x-shellscript', 'text/x-shellscript',
        'application/x-yaml', 'text/yaml', 'text/x-csrc', 'text/x-c++src',
        'application/javascript', 'text/javascript', 'text/html', 'text/css',
        'text/x-sql', 'application/sql', 'application/x-zerosize',
        'text/csv', 'text/tab-separated-values']),
}


@dataclass(frozen=True)
class Paths:
    home: Path
    config: Path
    state: Path
    data: Path
    bin: Path
    applications: Path

    @classmethod
    def create(cls, home=None, environment=None):
        env = os.environ if environment is None else environment
        home = Path.home() if home is None else Path(home)
        home = home.resolve()
        config = Path(env.get('XDG_CONFIG_HOME', home / '.config'))
        state = Path(env.get('XDG_STATE_HOME', home / '.local/state'))
        data = Path(env.get('XDG_DATA_HOME', home / '.local/share'))
        if not all(p.is_absolute() for p in (config, state, data)):
            raise UserError('XDG directories must be absolute paths.')
        return cls(home, config / 'arcnotepadpp/config.json', state / 'arcnotepadpp',
                   data / 'arcnotepadpp', home / '.local/bin', data / 'applications')


def private_write(path, text):
    """Atomically replace a user-private UTF-8 file without changing other files."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    handle = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                                         dir=path.parent, delete=False)
    temporary = Path(handle.name)
    try:
        with handle:
            handle.write(text)
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def no_controls(value):
    if any(ord(c) < 32 or ord(c) == 127 for c in str(value)):
        raise UserError('Control characters are not supported in paths or connection settings.')
    return str(value)


def local_files(files, home):
    """Validate document paths and freeze their caller-relative meaning."""
    result = []
    home = Path(home).resolve()
    for value in files:
        value = str(value)
        if value.startswith('file:'):
            parsed = urllib.parse.urlparse(value)
            if parsed.netloc not in ('', 'localhost') or parsed.query or parsed.fragment:
                raise UserError('Only local file:// URIs are supported.')
            value = urllib.parse.unquote(parsed.path)
        elif '://' in value:
            raise UserError('Download the document first; remote URLs are not supported.')
        no_controls(value)
        try:
            path = Path(value).expanduser().resolve(strict=True)
            relative = path.relative_to(home)
        except (OSError, ValueError):
            raise UserError('The file must exist inside your Linux home directory.') from None
        if not path.is_file():
            raise UserError('Select a file, not a directory.')
        if any(any(c in part for c in '<>:"\\|?*') for part in relative.parts):
            raise UserError('The filename contains a character unsupported by Windows.')
        result.append(path)
    return result


def windows_files(files, home):
    """Resolve existing local files into the same, writable RDP home share."""
    home = Path(home).resolve()
    return ['\\\\tsclient\\Linux\\' + str(path.relative_to(home)).replace('/', '\\')
            for path in local_files(files, home)]


def loopback_port(ports, service):
    bindings = ports.get(service) or []
    if any(not isinstance(b, dict) or b.get('HostIp') != '127.0.0.1' for b in bindings):
        raise UserError(f'{service} has a non-loopback publication. Bind every mapping to 127.0.0.1.')
    for binding in bindings:
        if binding.get('HostIp') == '127.0.0.1':
            try:
                port = int(binding['HostPort'])
                if 1 <= port <= 65535:
                    return port
            except (ValueError, KeyError, TypeError):
                pass
    raise UserError(f'{service} must be published on 127.0.0.1 by your WinBoat configuration.')


def version_supported(output):
    version = re.search(r'\b(\d+)\.(\d+)\.(\d+)\b', output)
    return bool(version and tuple(map(int, version.groups())) >= (3, 33, 1))


def valid_pin(value):
    value = value.strip().lower()
    if not re.fullmatch('[0-9a-f]{64}', value):
        raise UserError('Invalid certificate fingerprint. Run arcnotepadpp setup.')
    return value


def accept_pin(path, fingerprint, *, trust_first=False, replace=False):
    fingerprint = valid_pin(fingerprint)
    path = Path(path)
    if path.exists():
        previous = valid_pin(path.read_text())
        if hmac.compare_digest(previous, fingerprint):
            return
        if not replace:
            raise UserError('The Windows certificate changed. Verify the VM, then explicitly '
                            'run arcnotepadpp setup --replace-certificate.')
    elif not trust_first:
        raise UserError('No trusted Windows certificate. Run arcnotepadpp setup first.')
    private_write(path, fingerprint + '\n')


def _receive_exact(connection, size):
    data = b''
    while len(data) < size:
        part = connection.recv(size - len(data))
        if not part:
            raise UserError('The Windows RDP connection ended during TLS negotiation.')
        data += part
    return data


def certificate_fingerprint(port, *, timeout=6):
    """Fetch the local RDP certificate without sending credentials.

    Initial trust is an explicit setup step; launches compare this value with the
    stored pin and FreeRDP independently enforces that same fingerprint.
    """
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=timeout) as connection:
            connection.sendall(bytes.fromhex('030000130ee000000000000100080003000000'))
            header = _receive_exact(connection, 4)
            size = struct.unpack('!H', header[2:])[0]
            if header[:2] != b'\x03\x00' or not 19 <= size <= 4096:
                raise UserError('Invalid Windows RDP negotiation response.')
            packet = header + _receive_exact(connection, size - 4)
            if packet[11] != 2 or int.from_bytes(packet[15:19], 'little') not in (1, 2):
                raise UserError('The Windows RDP endpoint did not accept TLS/NLA.')
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE  # Retrieval only; no credentials are sent.
            with context.wrap_socket(connection, server_hostname='127.0.0.1') as tls:
                return hashlib.sha256(tls.getpeercert(binary_form=True)).hexdigest()
    except OSError:
        raise UserError('Cannot read the local Windows RDP certificate. Start Windows in WinBoat.') from None


def wait_for_certificate(port, *, timeout=90):
    """Wait for a cold Windows guest without treating Docker's Running as RDP-ready."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        remaining = max(0.1, min(6, deadline - time.monotonic()))
        try:
            return certificate_fingerprint(port, timeout=remaining)
        except UserError:
            time.sleep(min(1, max(0, deadline - time.monotonic())))
    raise UserError('Windows RDP did not become ready within the startup deadline. Check WinBoat.')


def write_rdp(path, application, executable, files):
    label = APPLICATIONS[application][1]
    executable = no_controls(executable)
    quoted = ' '.join('"' + no_controls(filename) + '"' for filename in files)
    command = '-multiInst -nosession ' + quoted
    lines = [
        'remoteapplicationmode:i:1',
        'remoteapplicationprogram:s:' + executable,
        'remoteapplicationname:s:' + label,
        'remoteapplicationcmdline:s:' + command,
    ]
    # FreeRDP 3.33.1 treats a UTF-8 BOM as part of the first key, silently
    # dropping remoteapplicationmode and opening a full desktop instead.
    private_write(path, '\n'.join(lines) + '\n')


@dataclass(frozen=True, repr=False)
class Invocation:
    argv: list
    stdin: bytes
    env: dict


def invocation(settings, username, password, port, fingerprint, home):
    fingerprint = valid_pin(fingerprint)
    home = str(home)
    if ',' in home:
        raise UserError('A comma in the home-directory path is not supported by FreeRDP drive redirection.')
    args = [str(settings), '/u:' + username, '/p:' + password,
            f'/v:127.0.0.1:{int(port)}', '/cert:fingerprint:sha256:' + fingerprint,
            '/auth-pkg-list:!kerberos,!u2u', '+clipboard', '/drive:Linux,' + home,
            '/compression', '/scale:100', '/scale-desktop:100', '-wallpaper',
            '/log-level:ERROR', '/gfx:AVC444:on,progressive:off',
            '-sdl-connection-dialog', '/app:hidef:on']
    for value in args:
        no_controls(value)
    env = os.environ.copy()
    env['SDL_VIDEODRIVER'] = 'wayland'
    return Invocation(['sdl-freerdp3', '/args-from:stdin'],
                      ('\n'.join(args) + '\n').encode('utf-8'), env)


def run_command(args, *, timeout=15):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        raise UserError(f'Cannot run {Path(args[0]).name}; check dependencies and service access.') from None
    if result.returncode:
        # Do not forward Docker/compose output: it can contain host-specific secrets.
        raise UserError(f'{Path(args[0]).name} failed. Check Docker access and your WinBoat container.')
    return result.stdout


class WinBoat:
    def __init__(self, paths, *, compose=None, container=None):
        self.paths = paths
        try:
            values = json.loads(paths.config.read_text()) if paths.config.exists() else {}
        except (ValueError, OSError):
            raise UserError('Cannot read ARCNotepad++ config.json. See the configuration guide.') from None
        if not isinstance(values, dict):
            raise UserError('ARCNotepad++ config.json must contain a JSON object.')
        compose_value = compose or values.get('compose', str(paths.home / '.winboat/docker-compose.yml'))
        container_value = container or values.get('container')
        if not isinstance(compose_value, str) or (container_value is not None and not isinstance(container_value, str)):
            raise UserError('The compose and container configuration values must be strings.')
        self.compose_path = Path(no_controls(compose_value)).expanduser().resolve()
        self.container_override = container_value
        self.timeout = 90
        self.pin_path = paths.state / 'certificate.sha256'

    def credentials(self):
        try:
            import yaml
        except ImportError:
            raise UserError('PyYAML is missing. On CachyOS: sudo pacman -S python-yaml') from None
        try:
            compose = yaml.safe_load(self.compose_path.read_text())
            service = compose['services']['windows']
            environment = service['environment']
            if isinstance(environment, list):
                environment = dict(item.split('=', 1) for item in environment if '=' in item)
            username, password = environment['USERNAME'], environment['PASSWORD']
            name = self.container_override or service.get('container_name', 'WinBoat')
            if not all(isinstance(v, str) and v for v in (username, password, name)):
                raise ValueError
            for value in (username, password, name):
                no_controls(value)
            if any('${' in value for value in (username, password, name)):
                raise ValueError
            return name, username, password
        except (OSError, ValueError, TypeError, KeyError, yaml.YAMLError):
            raise UserError('WinBoat compose must contain services.windows and literal '
                            'USERNAME/PASSWORD values. Open WinBoat first or set --compose in setup.') from None

    def inspect(self, *, start=False):
        name, _, _ = self.credentials()
        try:
            data = json.loads(run_command(['docker', 'inspect', name]))[0]
            if not data['State']['Running']:
                if not start:
                    raise UserError('The WinBoat container is stopped. Start Windows in WinBoat.')
                run_command(['docker', 'start', name], timeout=30)
                data = json.loads(run_command(['docker', 'inspect', name]))[0]
            ports = data['NetworkSettings']['Ports']
            return loopback_port(ports, '3389/tcp'), loopback_port(ports, '7148/tcp')
        except (ValueError, IndexError, TypeError, KeyError):
            raise UserError('Docker did not return the expected WinBoat port mappings.') from None

    def application(self, application, api_port):
        deadline = time.monotonic() + self.timeout
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        while time.monotonic() < deadline:
            try:
                remaining = max(0.1, min(5, deadline - time.monotonic()))
                with opener.open(f'http://127.0.0.1:{api_port}/apps', timeout=remaining) as response:
                    payload = response.read(16 * 1024 * 1024 + 1)
                if len(payload) > 16 * 1024 * 1024:
                    raise UserError('The WinBoat application response is unexpectedly large.')
                applications = json.loads(payload)
                if not isinstance(applications, list):
                    raise UserError('The WinBoat application response is invalid.')
                suffix = APPLICATIONS[application][0].lower()
                for app in applications:
                    if not isinstance(app, dict) or not isinstance(app.get('Path'), str):
                        continue
                    path = app['Path']
                    if path.lower().endswith(suffix):
                        path = no_controls(path)
                        while '\\\\' in path:
                            path = path.replace('\\\\', '\\')
                        if not re.match(r'^[A-Za-z]:\\', path):
                            raise UserError('Notepad++ must be installed on a local Windows drive.')
                        return path
                raise UserError(APPLICATIONS[application][1] + ' is not installed or not detected in WinBoat.')
            except (OSError, ValueError):
                time.sleep(min(1, max(0, deadline - time.monotonic())))
        raise UserError('The Windows guest API did not become ready within 90 seconds. Check WinBoat.')
