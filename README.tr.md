![ARCNotepad++ — Linux dosyaları, gerçek Windows Notepad++](docs/images/banner.png)

# ARCNotepad++

[English](README.md) · [Türkçe](README.tr.md) · [Kurulum rehberi](docs/INSTALL.tr.md) · [Setup guide](docs/INSTALL.en.md)

**Seçtiğiniz Linux dosyalarını mevcut WinBoat sanal makinenizdeki gerçek Notepad++ ile açın.** Dolphin'de doğrudan **ARCNotepad++ ile aç** veya **Birlikte Aç → ARCNotepad++** seçeneklerini kullanın. Birden fazla dosya seçip sekmelerde açabilir, düzenleyip aynı Linux dosyalarına kaydedebilirsiniz.

**CachyOS + KDE Plasma 6.8.4 / Wayland + SDL FreeRDP 3.33.1 üzerinde test edildi ve çalıştı.** 9 Aralık 2026 tarihinde iki sağ tık yolu, iki dosyanın sekmelerde açılması, düzenleme ve kaydetme kullanıcı tarafından doğrulandı. Kaydedilen değer özgün Linux dosyasından ayrıca okundu. Türkçe deneme dosyasının UTF-8 BOM kodlama işareti ve CRLF satır sonları korundu. Diğer kodlama/masaüstü birleşimleri doğrulanmış sayılmaz.

Bu proje masaüstü entegrasyonudur; Notepad++ çatalı veya Windows kurucusu değildir. Windows ve Notepad++, **Docker kullanan WinBoat** içinde önceden çalışır durumda olmalıdır. Windows/Notepad++ program dosyaları veya etkinleştirme araçları dağıtılmaz.

## Hızlı kurulum

Sanal makine ve Notepad++ hazırsa:

```bash
git clone --depth 1 https://github.com/banadabi/ARCNotepadPlusPlus.git && cd ARCNotepadPlusPlus && ./install.sh --setup
```

Normal masaüstü kullanıcınızla, sudo kullanmadan çalıştırın. Kurulum yerel sanal makinenin TLS sertifika parmak izini gösterip onay ister. WinBoat veya Notepad++ henüz hazır değilse [ilk kurulum rehberinden](docs/INSTALL.tr.md) başlayın.

Varsayılan kurulum menüleri ekler; **çift tıklama tercihlerini değiştirmez**. İsteğe bağlı `--defaults` metin düzenleyici tercihinde bile CSV/TSV'nin hesap tablosu ilişkileri korunur.

## Kullanım

![Temsili sağ tık ve kaydetme akışı](docs/images/workflow-tr.png)

1. Dolphin'de bir veya birkaç yerel dosya seçin.
2. Sağ tık → **ARCNotepad++ ile aç** veya **Birlikte Aç → ARCNotepad++** seçin.
3. Notepad++ içinde düzenleyip **Ctrl+S** ile kaydedin.
4. Aynı dosyayı yeniden açıp değişikliği kontrol edin.

Her seçim `-multiInst -nosession` ile ayrı bir Notepad++ örneğinde açılır; birlikte seçilen dosyalar aynı pencerede sekmelere yerleşir. Dosyalar `\\tsclient\Linux` üzerinden kendi konumlarında açılır, başka bir çalışma kopyasına taşınmaz. Önceki Notepad++ oturumu yeni örneğe yüklenmez.

TXT, LOG, CSV, JSON, XML, INI, SQL, Markdown ve betikler gibi metin/kaynak dosyaları içindir. İkili Office/PDF dosyaları metin belgesi değildir. Kodlama ve satır sonu kararlarını Notepad++ verir; ARCNotepad++ yalnızca dosya yollarını aktarır, içeriği dönüştürmez.

## Gereksinimler

| Bileşen | Gereksinim |
| --- | --- |
| Masaüstü | Wayland, systemd kullanıcı yöneticisi ve `systemd-run --expand-environment=no` desteği |
| İstemci | SDL RemoteApp destekli **`sdl-freerdp3` 3.33.1+** |
| Mevcut konuk | Docker kullanan [WinBoat](https://www.winboat.app/), Windows ve [Notepad++](https://notepad-plus-plus.org/downloads/) |
| Python | Python 3.10+, PyYAML 6.x |
| Masaüstü araçları | `xdg-utils`; `desktop-file-utils` önerilir; doğrudan sağ tık eylemi için Dolphin |

CachyOS/Arch bağımlılıkları:

```bash
sudo pacman -S --needed git python python-yaml freerdp xdg-utils desktop-file-utils
```

Kurucu paket yöneticisi çalıştırmaz; Docker/güvenlik duvarı/Windows hesabı ayarlamaz ve Notepad++ kurmaz. Diğer dağıtımlar, X11, Podman ve uzak RDP sunucuları doğrulanmış hedefler değildir.

## Komutlar

```bash
arcnotepadpp doctor
arcnotepadpp setup
arcnotepadpp open "$HOME/Belgeler/notlar.txt" "$HOME/Belgeler/ayarlar.json"
arcnotepadpp stop
arcnotepadpp uninstall
```

Komut PATH içinde değilse `~/.local/bin/arcnotepadpp` kullanın. Metin/kaynak dosyalarının varsayılan uygulamasını da değiştirmek için `./install.sh --defaults` çalıştırabilirsiniz. CSV/TSV bu tercihin dışında tutulur.

Dosyalar, sembolik bağlantının gerçek hedefi dâhil, ev klasörünüzde olmalıdır. Dosya adında boşluk, Türkçe karakter, kesme işareti, virgül ve gerçek `$` karakteri desteklenir. Windows'un desteklemediği dosya adı karakterleri reddedilir; ev klasörünün kök yolunda virgül bulunması sürücü yönlendirmesinde şu anda desteklenmez.

## Office ile birlikte kullanım ve kurtarma

Office ve Notepad++ aynı mevcut Windows hesabını kullanır. Windows bu hesap için genellikle tek aktif RDP istemci bağlantısına izin verir. Entegrasyonlar arasında geçişte istemci bağlantısı yenilenebilir; ARCNotepad++ Windows uygulamalarını ve kaydedilmemiş belgelerini bilerek kapatmaz.

İstemci takılırsa:

```bash
~/.local/bin/arcnotepadpp stop
```

Geçici `arcnotepadpp-session.service` yalnızca Linux istemcisini **1 GiB RAM / bir çekirdek** ile sınırlar. Süre sonunda kapanma yoktur. Windows sanal makinesinin kaynakları ayrıdır. Ayrıntılar: [yapılandırma ve sorun giderme](docs/CONFIGURATION.md).

## Kaldırma ve güncelleme

```bash
~/.local/bin/arcnotepadpp uninstall
```

Başlatıcı, Birlikte Aç girdisi ve Dolphin eylemi kaldırılır. Dosya tercihleri yalnızca hâlâ ARCNotepad++'a aitse geri alınır; sonradan yaptığınız seçimler korunur. Sanal makine, Notepad++, belgeler, yapılandırma ve sertifika kaydı tutulur.

Güncellemek için `git pull --ff-only`, ardından `./install.sh` çalıştırın. Metin düzenleyici tercihini de istiyorsanız tekrar `--defaults` ekleyin.

## Geliştirme

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/check_docs.py
bash -n install.sh
```

Bağlantı/kurulum temeli MIT atfı korunarak [ARCMOffice](https://github.com/banadabi/ARCMOffice) projesinden uyarlandı. [Katkı rehberinde](CONTRIBUTING.md) yerel FreeRDP ayrıştırıcı testi de vardır: FreeRDP 3.33.1'de ilk RDP ayarının önüne UTF-8 BOM gelirse RemoteApp modu sessizce atlanır.

[Güvenlik notları](SECURITY.md), [değişiklik kaydı](CHANGELOG.md), [teşekkür/atıf](NOTICE) ve [görsel kaynakları](docs/images/README.md) bulunur. Görseller özgün temsili çizimlerdir; kişisel masaüstü görüntüsü içermez. ARCNotepad++ bağımsız bir projedir. Özgün entegrasyon kodu ve çizimler [MIT lisanslıdır](LICENSE); Notepad++ kendi projesi tarafından ayrıca dağıtılır.
