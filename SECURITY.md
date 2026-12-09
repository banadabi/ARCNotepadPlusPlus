# Security / Güvenlik

- Runs as the desktop user, using the existing local Docker/WinBoat account.
- Accepts only exclusively loopback-bound required VM publications.
- Uses explicit first certificate trust and rejects unexpected changes.
- Reads existing credentials locally and passes them through stdin, not argv.
- Opens files in the user's redirected home share; trust the Windows VM that can access it.
- Does not upload/convert documents or install/configure Windows software, firewall rules or accounts.
- Uses an authorized executable Dolphin action; selected paths are passed as separate arguments.

Review logs before sharing; metadata can be private. Do not publish passwords, tokens, compose files, certificate files, private desktop screenshots or real documents in issues. Report a vulnerability first with a minimal non-sensitive description, using GitHub private reporting if available.

Türkçe: Yalnızca güvendiğiniz yerel sanal makineyle kullanın. Loglarda özel dosya adları bulunabilir; paylaşmadan önce inceleyin. Parola, token, gerçek compose, ekran görüntüsü veya iş belgesi paylaşmayın.
