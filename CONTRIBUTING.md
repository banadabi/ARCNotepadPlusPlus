# Contributing

Report the distribution, desktop/session, SDL FreeRDP and Notepad++ versions plus reproduction steps. Use invented sample files, not private documents.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/check_docs.py
bash -n install.sh
```

Tests require `xdg-utils` and `desktop-file-utils`. Installer tests use a temporary HOME and preserve the live desktop. They do not require a VM or start a real RDP service.

With FreeRDP development headers, the native parser probe can independently verify RemoteApp mode:

```bash
cc scripts/rdp_parser_probe.c -o /tmp/arcnotepadpp-rdp-probe $(pkg-config --cflags --libs freerdp-client3)
/tmp/arcnotepadpp-rdp-probe /path/to/nonsecret-test.rdp
```

Expected: `parsed=1 populated=1 remoteapp=1 program_present=1`. Only feed a non-secret test file. The probe reports booleans, never credentials. UTF-8 BOM before the first RDP key was reproduced to yield `remoteapp=0` on FreeRDP 3.33.1; preserve this regression test.

For desktop verification, use a disposable text file and test both menu entry points, multiple tabs, selection/editing, save-back, reopen and close. Distinguish automated tests from actual interactive results. Retain certificate refusal, stdin credentials, safe absolute filenames and selective MIME rollback.

Use feature branches, Conventional Commits and passing CI. Update English and Turkish docs together. Original image sources are in [render_visuals.py](scripts/render_visuals.py) and need Pillow/DejaVu fonts to regenerate.

Türkçe katkılar da kabul edilir. Gerçek dosya veya parolalı yapılandırma paylaşmayın; ortam sürümlerini ve tekrar adımlarını yazın. İngilizce/Türkçe belgeleri birlikte güncelleyin.
