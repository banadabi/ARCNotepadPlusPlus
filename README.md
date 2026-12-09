![ARCNotepad++ — Linux files, real Windows Notepad++](docs/images/banner.png)

# ARCNotepad++

[English](README.md) · [Türkçe](README.tr.md) · [Setup guide](docs/INSTALL.en.md) · [Kurulum rehberi](docs/INSTALL.tr.md)

**Open selected Linux files in the real Windows Notepad++ through your existing WinBoat VM.** Use either Dolphin's **Open with ARCNotepad++** action or **Open With → ARCNotepad++**. Select multiple files to open them as tabs, edit and save to their original Linux paths.

**Tested and working on CachyOS + KDE Plasma 6.8.4 / Wayland + SDL FreeRDP 3.33.1.** On 9 December 2026 the user verified both right-click entry points, two files opening as tabs, editing and saving. The saved value was independently read from the original Linux file. The UTF-8 BOM and CRLF line endings of the Turkish test document were retained. Other encoding/desktop combinations are not claimed as verified.

This is a desktop integration, not a Notepad++ fork or a Windows installer. Windows and Notepad++ must already work in your **Docker-backed WinBoat** VM. No Windows/Notepad++ binaries or activation tools are included.

## Quick install

With the existing VM and Notepad++ ready:

```bash
git clone --depth 1 https://github.com/banadabi/ARCNotepadPlusPlus.git && cd ARCNotepadPlusPlus && ./install.sh --setup
```

Run as your normal desktop user, without sudo. Setup shows your local VM's TLS certificate fingerprint and asks you to trust it. Use the [first-time guide](docs/INSTALL.en.md) if you do not yet have WinBoat or Notepad++.

The default installation adds menu entries **without changing double-click defaults**. CSV/TSV spreadsheet associations are preserved even with the optional `--defaults` text-editor preference.

## Use it

![Illustrated right-click and save workflow](docs/images/workflow-en.png)

1. Select one or several local files in Dolphin.
2. Right-click → **Open with ARCNotepad++**, or **Open With → ARCNotepad++**.
3. Edit in Notepad++ and press **Ctrl+S**.
4. Reopen the same file to check your changes.

Each selection launches a separate Notepad++ instance with `-multiInst -nosession`; files in the same selection share tabs. Documents are opened through `\\tsclient\Linux` in place, without creating a substitute copy. Existing Notepad++ sessions are not restored into the new instance.

This is intended for text/source files such as TXT, LOG, CSV, JSON, XML, INI, SQL, Markdown and scripts. Binary Office/PDF files are not text documents. Notepad++ controls encoding and EOL choices; ARCNotepad++ passes paths and does not convert file content.

## Requirements

| Component | Requirement |
| --- | --- |
| Desktop | Wayland and a systemd user manager; `systemd-run --expand-environment=no` support |
| Client | `sdl-freerdp3` **3.33.1+**, with SDL RemoteApp support |
| Existing guest | Docker-backed [WinBoat](https://www.winboat.app/), Windows and [Notepad++](https://notepad-plus-plus.org/downloads/) |
| Python | Python 3.10+, PyYAML 6.x |
| Desktop integration | `xdg-utils`; `desktop-file-utils` recommended; Dolphin for the direct context action |

CachyOS/Arch Linux prerequisites:

```bash
sudo pacman -S --needed git python python-yaml freerdp xdg-utils desktop-file-utils
```

The installer does not run package managers, configure Docker/firewalls, install Notepad++, or change Windows accounts. Other distributions, X11, Podman and remote RDP hosts are not verified targets.

## Commands

```bash
arcnotepadpp doctor
arcnotepadpp setup
arcnotepadpp open "$HOME/Documents/notes.txt" "$HOME/Documents/settings.json"
arcnotepadpp stop
arcnotepadpp uninstall
```

If the command is not on PATH, use `~/.local/bin/arcnotepadpp`. To opt into text/source defaults, run `./install.sh --defaults`. CSV/TSV are excluded from that option.

Files must be inside your home directory, including resolved symlink targets. Spaces, Unicode, apostrophes, commas and literal `$` characters in filenames are supported. Windows-invalid filename characters are rejected; a comma in the home-root path itself is currently unsupported by drive redirection.

## Existing Office integration and recovery

Office and Notepad++ use the same existing Windows account. Windows generally permits one active RDP client connection for that account. Switching integration windows can replace the client connection; Windows applications and their unsaved documents are not deliberately closed by ARCNotepad++.

If a client hangs:

```bash
~/.local/bin/arcnotepadpp stop
```

The transient `arcnotepadpp-session.service` limits the Linux client to **1 GiB RAM / one CPU core**, with no time expiry. Windows VM resources are separate. See [configuration and troubleshooting](docs/CONFIGURATION.md).

## Removal and updates

```bash
~/.local/bin/arcnotepadpp uninstall
```

The launcher, desktop entry and Dolphin action are removed. Defaults are restored only if they still belong to ARCNotepad++; later user changes are preserved. Your VM, Notepad++, documents, config and certificate pin are kept.

To update: `git pull --ff-only`, then run `./install.sh` again. Use `--defaults` again only if you want the text-editor preference.

## Development

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/check_docs.py
bash -n install.sh
```

The connection/installer safety foundation is adapted from [ARCMOffice](https://github.com/banadabi/ARCMOffice), with MIT attribution retained. A native FreeRDP parser regression check is described in [contributing](CONTRIBUTING.md): UTF-8 BOM must not precede the first RDP settings key, or FreeRDP 3.33.1 silently drops RemoteApp mode.

See [security notes](SECURITY.md), [changelog](CHANGELOG.md), [credits](NOTICE) and [image sources](docs/images/README.md). Images are original illustrations, not private desktop screenshots. ARCNotepad++ is independent of Notepad++, WinBoat, FreeRDP and CachyOS. Original integration code/artwork is [MIT licensed](LICENSE); Notepad++ is separately distributed by its own project.
