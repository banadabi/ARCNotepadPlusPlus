#!/usr/bin/env bash
# User-local installation only. No sudo, package changes or Windows provisioning.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if ! command -v python3 >/dev/null 2>&1; then
    echo 'Python 3.10+ is required. On CachyOS: sudo pacman -S python' >&2
    exit 1
fi
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else "Python 3.10+ is required")'
exec python3 -m arcnotepadpp.installer "$@"
