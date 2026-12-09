# Configuration and troubleshooting / Yapılandırma ve sorun giderme

[English](../README.md) · [Türkçe](../README.tr.md)

## Paths

| Default location | Purpose |
| --- | --- |
| `~/.local/bin/arcnotepadpp` | Launcher |
| `~/.local/share/arcnotepadpp/` | Package, icon and installation manifest |
| `~/.local/share/applications/arcnotepadpp.desktop` | Open With application |
| `~/.local/share/kio/servicemenus/arcnotepadpp.desktop` | Executable Dolphin context action |
| `~/.config/arcnotepadpp/config.json` | Non-secret compose/container discovery settings |
| `~/.local/state/arcnotepadpp/` | Private pin, temporary RDP settings and client log |

Standard `XDG_CONFIG_HOME`, `XDG_DATA_HOME` and `XDG_STATE_HOME` are honored. Credentials remain in the existing WinBoat compose file. The launcher does not read a project `.env` file. The child uses native Wayland with `SDL_VIDEODRIVER=wayland`.

Türkçe: XDG klasörleri desteklenir. Parola yerel yapılandırmaya kopyalanmaz; mevcut WinBoat compose dosyasından okunur.

## Existing VM and certificate

The supported compose layout is `services.windows`, with literal `USERNAME` and `PASSWORD` in the environment mapping or `KEY=value` list. `${VARIABLE}` interpolation and external `env_file` secrets are not resolved. A custom path/name can be configured:

```bash
arcnotepadpp setup --compose "$HOME/VMs/WinBoat/docker-compose.yml" --container WinBoat
```

Both required Docker publications (`3389/tcp` RDP and `7148/tcp` guest API) must be **exclusively** on `127.0.0.1`. Mixed loopback/public bindings are rejected. Host port numbers are discovered automatically.

If necessary, back up your compose file and follow WinBoat's normal configuration procedure to restrict existing host ports to loopback. For example only: `127.0.0.1:47300:3389/tcp`. This restricts LAN access to that publication. Save all Windows documents before a container recreation/restart, preserve its volumes, and restore your backup to roll back. ARCNotepad++ does not perform that change for you.

Initial trust is explicit; launches reject a changed TLS certificate. After independently verifying an intentional VM/certificate replacement:

```bash
arcnotepadpp setup --replace-certificate
```

Türkçe: Compose dosyasında doğrudan kullanıcı/parola değerleri gerekir. Portların yalnızca yerel makineye açık olması zorunludur. Gerekli WinBoat ayarını yedek alarak, belgeleri kaydedip kendi normal yeniden başlatma yöntemiyle uygulayın; volume silmeyin. Sertifika değiştiğinde önce sebebini doğrulayıp açık yenileme komutunu kullanın.

## Full Windows desktop appears instead of Notepad++

Private RDP settings are deliberately UTF-8 **without BOM**. The native FreeRDP 3.33.1 parser treats a UTF-8 BOM as part of the first key, silently ignoring `remoteapplicationmode:i:1`. This caused the initial development attempt to open the full Windows desktop and trigger session-takeover prompts. A regression test and native parser probe now cover the issue.

This setting concerns the connection file only. It does **not** remove a document's BOM or convert its encoding. The Turkish user test document retained its BOM and CRLF after saving.

Türkçe: Bağlantı dosyasının ilk anahtarı BOM olmadan yazılır. Bu, tam Windows masaüstünün yanlışlıkla açılmasını önler. Belgenin kodlamasına veya BOM'una müdahale edilmez.

## Stop, inspect and retry

```bash
arcnotepadpp stop
arcnotepadpp doctor --json
journalctl --user-unit=arcnotepadpp-session.service -n 60 --no-pager
```

The client log is in the state directory above. `stop` leaves Windows apps running. There is no automatic time expiry. Client limits are 1 GiB RAM / one CPU core, separate from Windows VM resources. Cold RDP startup and guest API lookups each have a bounded 90-second wait.

Office and Notepad++ can share the existing Windows account, but Windows generally allows one active RDP client for it. Opening another integration can replace the client connection. Save important work and do not force Windows shutdown to clear a client window. Blocking Windows/Notepad++ dialogs must be handled normally in the VM.

Türkçe: `stop` istemciyi ayırır, Windows belgelerini kapatmaz. Office ile aynı hesabı kullanırken istemci bağlantısı yenilenebilir. İstemci penceresini temizlemek için Windows'u zorla kapatmayın; iletişim kutularını okuyarak normal şekilde kapatın.

## Filenames, encodings and defaults

Local paths are resolved before the user service starts, so relative paths retain their caller-directory meaning. systemd argument expansion is disabled to preserve `$` characters. Newlines and Windows-invalid filename characters are rejected; files and symlink targets must remain inside the Linux home share. A comma in the home-root path is unsupported by current drive redirection.

Notepad++ decides how to decode and save text. Use its encoding/EOL controls deliberately; the wrapper does not enforce UTF-8, Turkish ANSI or CRLF. Test the desired format with a disposable file before editing important data.

Default installation changes no file defaults. Optional `--defaults` applies to text/source types while skipping CSV/TSV. Removal restores recorded choices only while still owned by ARCNotepad++; it does not overwrite subsequently selected applications.

Türkçe: Göreli yollar ve `$` karakteri korunur. Ev klasörü dışı dosyalar ve geçersiz Windows dosya adları reddedilir. Metin kodlaması ve satır sonları Notepad++'ın kontrolündedir; önemli dosyalarda önce örnekle deneyin. Normal kurulum varsayılanları değiştirmez; isteğe bağlı metin tercihi de CSV/TSV'yi değiştirmez.
