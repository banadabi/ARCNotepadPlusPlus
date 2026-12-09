# Changelog

## [Unreleased]

### Added

- Existing Windows Notepad++ integration using native Wayland SDL FreeRDP and WinBoat.
- Executable Dolphin right-click action and generic Open With entry; multiple selected files open as tabs.
- User-local install, setup, doctor, stop and ownership-aware uninstall.
- Safe paths, certificate pinning, stdin credentials, startup waits and client resource limits.
- English/Turkish guides, original illustrations, MIT attribution and automated CI tests.

### Fixed

- RDP settings are written without UTF-8 BOM so FreeRDP does not ignore the first RemoteApp-mode key.

### Verified

- CachyOS / KDE Plasma 6.8.4 / Wayland / SDL FreeRDP 3.33.1: both right-click paths, two tabs, editing and save-back to the original Linux file.
- Turkish test file's UTF-8 BOM and CRLF retained; existing text/CSV defaults unchanged.
