# İlk kurulum rehberi

[Türkçe README](../README.tr.md) · [English](INSTALL.en.md)

## 1. Mevcut Windows ortamını hazırlayın

Wayland masaüstü ve Docker kullanan, çalışan bir [WinBoat](https://www.winboat.app/) ortamı gerekir. KVM, Docker Engine ve Docker Compose için [WinBoat'un resmî ön koşullarını](https://github.com/winboat-org/winboat#prerequisites) uygulayın. Windows'un ilk hazırlığını WinBoat içinde tamamlayın.

Notepad++'ı **Windows içinde**, [resmî indirme sayfasından](https://notepad-plus-plus.org/downloads/) kurun. İlk pencerelerini tamamlamak için en az bir kez Windows'ta açın. WinBoat uygulama listesinde Notepad++ görünmelidir. ARCNotepad++ Windows, Notepad++, Docker veya sistem servisi kurmaz.

Doğrulanan ortam CachyOS / KDE Plasma 6.8.4 / Wayland / SDL FreeRDP 3.33.1'dir. Diğer masaüstü/dağıtımlar doğrulanmadı. Akış testinde Notepad++'ın tam sürüm numarası ayrıca kaydedilmedi.

## 2. Linux bağımlılıkları

CachyOS/Arch üzerinde:

```bash
sudo pacman -S --needed git python python-yaml freerdp xdg-utils desktop-file-utils
sdl-freerdp3 /version
```

SDL FreeRDP 3.33.1+, Python 3.10+, PyYAML 6.x ve `--expand-environment=no` destekli systemd kullanıcı yöneticisi gerekir. Önceki sorunlu X11 istemcisini kullanmayın. Normal masaüstü oturumunuzda `WAYLAND_DISPLAY` ve `XDG_RUNTIME_DIR` bulunmalıdır.

## 3. Menü entegrasyonunu kurun

```bash
git clone --depth 1 https://github.com/banadabi/ARCNotepadPlusPlus.git
cd ARCNotepadPlusPlus
./install.sh --setup
```

Sudo kullanmayın. Kullanıcıya özel başlatıcı, **Birlikte Aç → ARCNotepad++** girdisi ve çalıştırılabilir Dolphin eylemi kurulur. Varsayılan uygulamalar değişmez.

Setup mevcut WinBoat compose dosyasını okur, yerel portları bulur, TLS parmak izini gösterip güven onayı ister. Bunun amaçladığınız yerel sanal makine olduğunu doğruladıktan sonra onaylayın. Normal compose yolu `~/.winboat/docker-compose.yml` dosyasıdır. Özel yol için:

```bash
~/.local/bin/arcnotepadpp setup --compose "$HOME/VMler/WinBoat/docker-compose.yml"
```

İlk güven kararını etkileşimsiz vermek için `setup --trust-local-certificate` kullanılabilir. Sonraki beklenmeyen değişikliklerde önce sanal makineyi doğrulayıp `setup --replace-certificate` çalıştırın. Sertifika kontrolü atlanmaz.

## 4. Kurulumu kontrol edin

```bash
~/.local/bin/arcnotepadpp doctor
```

`doctor` Windows'u başlatmadan bağımlılıkları/yapılandırmayı kontrol eder. İlk setup öncesinde sertifika kaydının eksik olması normaldir. Konuk API ve RDP portları yalnızca `127.0.0.1` üzerinde yayınlanmış olmalıdır; [yapılandırma](CONFIGURATION.md) bölümüne bakın.

Kısa komut bulunamıyorsa `~/.local/bin/arcnotepadpp` tam yolunu kullanın. Normal kabuğunuz bu dizini zaten PATH'e ekliyorsa yeni kabuk/oturum açmanız yeterli olabilir.

## 5. Dosyaları seçip düzenleyin

![Temsili sağ tık ve aynı dosyaya kaydetme](images/workflow-tr.png)

1. Dolphin'de reponun `examples` klasörünü açın.
2. `Turkish-sample.txt` ve `settings.json` dosyalarını birlikte seçin.
3. Sağ tık → **ARCNotepad++ ile aç** seçin. **Birlikte Aç → ARCNotepad++** yolu da kullanılabilir.
4. İki sekmenin açıldığını kontrol edin. Örnek bir değeri değiştirip **Ctrl+S** ile kaydedin.
5. Aynı Linux dosyasını yeniden açarak değişikliği kontrol edin.

Bu tür iki dosyalı seçim, düzenleme ve aynı dosyaya kaydetme CachyOS'ta kullanıcıyla doğrulandı. Canlı Türkçe örneğinde UTF-8 BOM ve CRLF korundu. Rehber resimleri özgün temsili çizimlerdir; gerçek ekran görüntüsü veya ek platform testi kanıtı değildir.

Doğrudan Dolphin eylemi seçili dosyalarda çalışır. Bazı KDE sürümleri eylemleri **Eylemler** altına koyabilir. Görünmüyorsa Dolphin'i yeniden açın ve **Dolphin'i Yapılandır → Bağlam Menüsü** içinde eylemi kontrol edin; adlar sürüme göre değişebilir. Diğer dosya yöneticilerinde kayıtlı metin/kaynak türleri için Birlikte Aç girdisi kullanılabilir.

## İsteğe bağlı metin varsayılanları

```bash
./install.sh --defaults
```

Metin/kaynak dosyalarının varsayılan uygulamasını da seçer. ARCMOffice gibi hesap tablosu akışlarını korumak için **CSV ve TSV kapsam dışında tutulur**. Normal kurulum hiçbir varsayılanı değiştirmez. Kaldırmada yalnızca hâlâ uygulamaya ait olan kayıtlı tercihler geri alınır; sonradan seçtiğiniz uygulamalar korunur.

## Kurtarma ve kaldırma

```bash
~/.local/bin/arcnotepadpp stop
~/.local/bin/arcnotepadpp uninstall
```

`stop`, Windows'u veya belgelerini bilerek kapatmadan Linux istemcisini ayırır. `uninstall`, VM/programlar/belgeler ile yerel yapılandırma/sertifikayı koruyarak entegrasyonu kaldırır. Güncellemek için repoyu çekip `./install.sh` çalıştırın.
