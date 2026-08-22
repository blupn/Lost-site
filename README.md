# LostSite

LostSite, internetten saklamak istediğin sayfaların ekran görüntülerini kendi
bilgisayarında sergileyen mahremiyet odaklı bir masaüstü uygulamasıdır.

Uygulama hiçbir siteyi otomatik açmaz, ekran görüntüsü almaz veya veri göndermez.
Yalnızca senin manuel olarak seçtiğin görsel ve bilgileri yerel SQLite
veritabanında saklar.

## Kurulum (Linux)

1. Arşivi çıkart.
2. `LostSite` klasöründe terminal aç.
3. `chmod +x install.sh run.sh` komutunu çalıştır.
4. `./install.sh` komutunu çalıştır.
5. Kurulumdan sonra uygulama menüsünde **LostSite** yazıp aç.

Kurulum sırasında PySide6 paketi internetten indirilir. Kayıtların ise hiçbir
zaman internete gönderilmez.

Kurulum yapmadan denemek için `chmod +x run.sh && ./run.sh` kullanabilirsin.

## Veriler nerede?

Kayıtlar `~/.local/share/lostsite/` klasöründe tutulur. Yedek almak için bu
klasörü kopyalaman yeterlidir.
