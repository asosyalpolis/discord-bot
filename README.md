# Discord Moderasyon Botu

Bu klasörde Python tabanlı bir Discord moderasyon botu bulunmaktadır. Bot, slash komutları kullanır ve yetkili kişiler için ban, kick ve mute komutları sağlar.

## Kurulum

1. Python 3.10 veya üzeri kurun.
2. Sanal ortam oluşturun (önerilir):

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

3. Bağımlılıkları yükleyin:

```powershell
pip install -r requirements.txt
```

4. `bot.py` içindeki `TOKEN` değerini kendi bot tokeninizle değiştirin veya ortam değişkeni kullanın:

```powershell
$env:DISCORD_BOT_TOKEN = "BOT_TOKENİNİZ"
```

> Güvenlik: Bot tokenini kimseyle paylaşmayın. Tokeni tamamen sildiğinizden emin olun ve kodu ortak bir yerde paylaşmadan önce ortam değişkeni kullanın.

## Çalıştırma

```powershell
python bot.py
```

## Botu Sunucuya Davet Etme

Botun sunucuya doğru şekilde katılması için aşağıdaki adımları takip edin:

1. Discord Geliştirici Portalı'na gidin ve bot uygulamanızı seçin.
2. Sol menüden `OAuth2` -> `URL Generator` bölümüne gidin.
3. `SCOPES` altında `bot` ve `applications.commands` seçeneklerini işaretleyin.
4. `BOT PERMISSIONS` altında botun ihtiyacı olan izinleri seçin:
   - `Send Messages`
   - `Manage Messages`
   - `Ban Members`
   - `Kick Members`
   - `Moderate Members`
   - `Manage Roles`
   - `Read Messages/View Channels`
   - `Send Messages`
5. Oluşan URL'yi kopyalayın ve tarayıcıya yapıştırarak botu sunucuya davet edin.

> Not: Discord’un `ilk uygulamanı ekle` ya da sunucu entegrasyonu ekranı, botu sunucuya davet etmek için yeterli olmayabilir. Botu sunucuya eklemek için mutlaka `bot` scope’u içeren OAuth2 davet linkini kullanın.

## Kullanılabilir komutlar

- `/yardım` - Komut listesini gösterir.
- `/bot-bilgi` - Bot hakkında bilgi verir.
- `/sunucu-bilgi` - Sunucu bilgilerini gösterir.
- `/kullanici-bilgi @kullanıcı` - Kullanıcı bilgilerini gösterir.
- `/avatar @kullanıcı` - Kullanıcının avatarını gösterir.
- `/ping` - Bot gecikmesini gösterir.
- `/ban @kullanıcı sebep` - Kullanıcıyı banlar. (Kullanıcı ve sebep zorunludur)
- `/ban-kaldir kullanıcı_id sebep` - Banlı kullanıcıyı geri alır.
- `/kick @kullanıcı sebep` - Kullanıcıyı sunucudan atar.
- `/mute @kullanıcı dakikalar sebep` - Kullanıcıyı susturur.
- `/susturma-kaldir @kullanıcı` - Susturmayı kaldırır.
- `/tempmute @kullanıcı dakikalar sebep` - Süreli susturma atar.
- `/sil sayı` - Kanal mesajlarını siler.
- `/takma-ad @kullanıcı yeni_isim` - Kullanıcının takma adını değiştirir.
- `/rol-ekle @kullanıcı rol` - Kullanıcıya rol verir.
- `/kilitle` - Kanalı kilitler.
- `/kilit-ac` - Kanal kilidini açar.
- `/yavasmod saniye` - Kanalda yavaş mod ayarlar.
- `/soyle mesaj` - Botun yerine mesaj gönderir.
- `/emoji emoji` - Bot emoji gönderir.
- `/emoji-yaz metin` - Emojili mesaj gönderir.

## Notlar

- Moderasyon komutları sadece sunucuda yetkili role sahip kullanıcılar tarafından kullanılabilir.
- Botun çalışması için `Ban Members`, `Kick Members`, `Moderate Members` ve gerekli rol izinleri verilmelidir.
- Slash komutları sunuculara kaydolması birkaç dakika sürebilir.
"# discord-bot"  
