# First-time setup

[English README](../README.md) · [Türkçe](INSTALL.tr.md)

## 1. Prepare the existing Windows environment

Use a Wayland desktop and a working Docker-backed [WinBoat](https://www.winboat.app/) VM. Follow [WinBoat's official prerequisites](https://github.com/winboat-org/winboat#prerequisites) for KVM, Docker Engine and Docker Compose. Complete Windows setup once inside WinBoat.

Download and install Notepad++ **inside Windows** from its [official download page](https://notepad-plus-plus.org/downloads/). Open it once in Windows to finish any initial dialogs. It should appear as Notepad++ in WinBoat's application list. ARCNotepad++ does not install Windows, Notepad++, Docker or OS services.

This release is verified on CachyOS / KDE Plasma 6.8.4 / Wayland / SDL FreeRDP 3.33.1. Other desktops/distributions are not verified. Notepad++'s exact version was not captured during the workflow test.

## 2. Linux prerequisites

On CachyOS/Arch:

```bash
sudo pacman -S --needed git python python-yaml freerdp xdg-utils desktop-file-utils
sdl-freerdp3 /version
```

Use SDL FreeRDP 3.33.1 or newer, Python 3.10+, PyYAML 6.x and a systemd user manager supporting `--expand-environment=no`. Do not substitute the previously problematic X11 client. The normal user session must provide `WAYLAND_DISPLAY` and `XDG_RUNTIME_DIR`.

## 3. Install the menu integration

```bash
git clone --depth 1 https://github.com/banadabi/ARCNotepadPlusPlus.git
cd ARCNotepadPlusPlus
./install.sh --setup
```

Run without sudo. The installer adds a user-local launcher, the **Open With → ARCNotepad++** entry and an executable Dolphin action. Default applications remain unchanged.

Setup reads your existing WinBoat compose file, discovers its local ports, displays the TLS fingerprint and asks whether you trust it. Confirm only after verifying the intended local VM. The normal compose path is `~/.winboat/docker-compose.yml`; a custom path can be selected with:

```bash
~/.local/bin/arcnotepadpp setup --compose "$HOME/VMs/WinBoat/docker-compose.yml"
```

An explicit noninteractive first-trust option is available as `setup --trust-local-certificate`. Unexpected later changes require `setup --replace-certificate` after verifying the VM. No certificate-ignore fallback is used.

## 4. Check the installation

```bash
~/.local/bin/arcnotepadpp doctor
```

`doctor` checks dependencies/configuration without starting Windows. Before first setup, a missing certificate pin is expected. The guest API and RDP ports must be published exclusively on `127.0.0.1`; see [configuration](CONFIGURATION.md).

If `arcnotepadpp` is not on PATH, use the full `~/.local/bin/arcnotepadpp` path. Reopen your normal shell/session if it already adds that directory.

## 5. Select and edit files

![Illustrated context menu and same-file save](images/workflow-en.png)

1. Open the repository's `examples` folder in Dolphin.
2. Select `Turkish-sample.txt` and `settings.json` together.
3. Right-click → **Open with ARCNotepad++**. You can also use **Open With → ARCNotepad++**.
4. Check that two tabs appear. Change a sample value and press **Ctrl+S**.
5. Reopen the same Linux file and confirm the changed content.

This exact kind of two-file selection, editing and original-file saving was verified by the user on CachyOS. The Turkish live sample retained its UTF-8 BOM and CRLF. The illustrations are original diagrams, not screenshots or evidence of additional platform testing.

The direct Dolphin action applies to selected files. Some KDE versions group service actions under **Actions**. If it is absent, reopen Dolphin and check **Configure Dolphin → Context Menu** for the action; wording varies by KDE version. Non-Dolphin file managers can use the generic Open With entry for registered text/source types.

## Optional text defaults

```bash
./install.sh --defaults
```

This opts into text/source-file defaults; **CSV and TSV defaults are excluded** to preserve spreadsheet workflows such as ARCMOffice. Normal installation does not change any default. Removing the integration restores only still-owned recorded preferences and preserves later choices.

## Recovery and removal

```bash
~/.local/bin/arcnotepadpp stop
~/.local/bin/arcnotepadpp uninstall
```

`stop` disconnects the Linux client without shutting down Windows or deliberately closing Windows documents. `uninstall` removes the menu integration while retaining VM/software/documents and local configuration/pin. For updates, pull the repo and run `./install.sh` again.
