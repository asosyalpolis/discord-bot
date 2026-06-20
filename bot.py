import os
import json
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict, deque

import discord
from discord import app_commands
from discord.ext import commands

TOKEN = os.getenv("DISCORD_BOT_TOKEN")

intents = discord.Intents.default()
intents.guilds = True
intents.members = True
intents.message_content = False

class ModerationBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="/", intents=intents)
        self.channel_delete_log: dict[int, deque[datetime]] = defaultdict(deque)
        self.role_delete_log: dict[int, deque[datetime]] = defaultdict(deque)
        self.log_channels_path = Path("log_channels.json")
        self.log_channels: dict[str, int] = self.load_log_channels()
        self.warnings_path = Path("warnings.json")
        self.warnings: dict[str, list] = self.load_warnings()
        self.mod_notes_path = Path("mod_notes.json")
        self.mod_notes: dict[str, list] = self.load_mod_notes()

    def load_log_channels(self) -> dict[str, int]:
        if self.log_channels_path.exists():
            try:
                with self.log_channels_path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                return {str(int(k)): int(v) for k, v in data.items()}
            except Exception:
                return {}
        return {}

    def save_log_channels(self) -> None:
        try:
            with self.log_channels_path.open("w", encoding="utf-8") as f:
                json.dump(self.log_channels, f, indent=2)
        except Exception as e:
            print(f"Log kanalı kaydedilemedi: {e}")

    def load_warnings(self) -> dict[str, list]:
        if self.warnings_path.exists():
            try:
                with self.warnings_path.open("r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def save_warnings(self) -> None:
        try:
            with self.warnings_path.open("w", encoding="utf-8") as f:
                json.dump(self.warnings, f, indent=2)
        except Exception as e:
            print(f"Uyarılar kaydedilemedi: {e}")

    def load_mod_notes(self) -> dict[str, list]:
        if self.mod_notes_path.exists():
            try:
                with self.mod_notes_path.open("r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def save_mod_notes(self) -> None:
        try:
            with self.mod_notes_path.open("w", encoding="utf-8") as f:
                json.dump(self.mod_notes, f, indent=2)
        except Exception as e:
            print(f"Moderasyon notları kaydedilemedi: {e}")

    async def log_action(self, guild: discord.Guild, title: str, description: str, fields: list[tuple[str, str, bool]] | None = None) -> None:
        channel_id = self.log_channels.get(str(guild.id))
        if not channel_id:
            return
        channel = guild.get_channel(channel_id)
        if channel is None:
            try:
                channel = await self.fetch_channel(channel_id)
            except Exception:
                return
        if not isinstance(channel, discord.TextChannel):
            return
        embed = discord.Embed(
            title=title,
            description=description,
            color=discord.Color.blurple(),
            timestamp=datetime.utcnow(),
        )
        if fields:
            for name, value, inline in fields:
                embed.add_field(name=name, value=value, inline=inline)
        try:
            await channel.send(embed=embed)
        except Exception:
            pass

    async def setup_hook(self) -> None:
        try:
            await self.tree.sync()
            print("Global komutlar senkronize edildi.")
        except Exception as e:
            print(f"Global komut sync hatası: {e}")

    async def on_ready(self) -> None:
        print(f"Bot hazır: {self.user} ({self.user.id})")
        print(f"Sunucular: {len(self.guilds)}")
        invite_url = (
            f"https://discord.com/oauth2/authorize?client_id={self.user.id}"
            "&permissions=8&scope=bot%20applications.commands"
        )
        print(f"Davet linki: {invite_url}")

        command_names = sorted(command.name for command in self.tree.walk_commands() if command.name)
        print(f"Yüklü komutlar: {', '.join(command_names)}")

        if not self.guilds:
            print("Bot şu anda herhangi bir sunucuya bağlı değil.")
            print("Bu linkle sunucuya davet edebilirsin.")
        else:
            print("Bağlı sunucular:")
            for guild in self.guilds:
                print(f"  - {guild.name} ({guild.id})")

        for guild in self.guilds:
            try:
                await self.tree.sync(guild=guild)
                print(f"Komutlar {guild.name} ({guild.id}) sunucusuna kaydedildi.")
            except Exception as e:
                print(f"{guild.name} için komut kaydı hatası: {e}")

    async def on_guild_join(self, guild: discord.Guild) -> None:
        try:
            await self.tree.sync(guild=guild)
            print(f"Yeni sunucuya komutlar kaydedildi: {guild.name} ({guild.id})")
        except Exception as e:
            print(f"{guild.name} için on_guild_join komut kaydı hatası: {e}")

    async def on_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
        print(f"App command error: {type(error).__name__}: {error}")
        if isinstance(error, app_commands.CheckFailure):
            await interaction.response.send_message(
                "🚫 Bu komutu kullanmak için yeterli iznin veya sunucuda yetkili bir role sahip olman gerekiyor.",
                ephemeral=True,
            )
            return
        if isinstance(error, app_commands.CommandOnCooldown):
            await interaction.response.send_message(
                f"⏳ Bu komutu tekrar kullanmadan önce biraz beklemelisin. ({error.retry_after:.1f}s)",
                ephemeral=True,
            )
            return
        try:
            await interaction.response.send_message(
                "⚠️ Bir hata oluştu. Lütfen bot sahibine bildir.",
                ephemeral=True,
            )
        except Exception:
            pass
        raise error

    async def alert_mass_delete(self, guild: discord.Guild, item_type: str) -> None:
        text = (
            f"⚠️ {guild.name} sunucusunda hızlı {item_type} silme tespit edildi."
            " Lütfen sunucu ayarlarını ve yönetici izinlerini kontrol edin."
        )
        if guild.system_channel and guild.system_channel.permissions_for(guild.me).send_messages:
            await guild.system_channel.send(text)
        elif guild.owner:
            try:
                await guild.owner.send(text)
            except discord.Forbidden:
                pass

    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel) -> None:
        now = datetime.utcnow()
        queue = self.channel_delete_log[channel.guild.id]
        queue.append(now)
        while queue and now - queue[0] > timedelta(seconds=15):
            queue.popleft()
        if len(queue) >= 3:
            await self.alert_mass_delete(channel.guild, "kanal")

    async def on_guild_role_delete(self, role: discord.Role) -> None:
        now = datetime.utcnow()
        queue = self.role_delete_log[role.guild.id]
        queue.append(now)
        while queue and now - queue[0] > timedelta(seconds=15):
            queue.popleft()
        if len(queue) >= 3:
            await self.alert_mass_delete(role.guild, "rol")

bot = ModerationBot()

async def is_authorized(interaction: discord.Interaction) -> bool:
    if interaction.guild is None:
        raise app_commands.CheckFailure("Bu komutlar sadece sunucuda kullanılabilir.")

    member = interaction.user
    if not isinstance(member, discord.Member):
        member = interaction.guild.get_member(member.id) or await interaction.guild.fetch_member(member.id)

    if len(member.roles) <= 1:
        raise app_commands.CheckFailure("Sunucuda yetkili bir role sahip değilsin.")

    if not (
        member.guild_permissions.administrator
        or member.guild_permissions.ban_members
        or member.guild_permissions.kick_members
        or member.guild_permissions.manage_messages
        or member.guild_permissions.moderate_members
    ):
        raise app_commands.CheckFailure("Bu komutu kullanmak için sunucuda yönetici ya da moderatör yetkisine ihtiyaç var.")

    return True

@bot.tree.command(name="yardim", description="Bot komutlarını gösterir.")
@app_commands.describe()
async def yardım(interaction: discord.Interaction) -> None:
    commands_text = (
        "**📋 SUNUCU MODERASYON BOTU KOMUTLARI**\n\n"
        "**🔨 MODERASYON KOMUTLARI**\n"
        "`/ban @üye [sebep]` - Kullanıcıyı sunucudan uzaklaştırır.\n"
        "`/kick @üye [sebep]` - Kullanıcıyı sunucudan atar.\n"
        "`/mute @üye [dakikalar] [sebep]` - Belirtilen dakika kadar timeout atar.\n"
        "`/susturma-kaldir @üye` - Kullanıcının susturmasını kaldırır.\n"
        "`/ban-kaldir kullanıcı_id [sebep]` - Banlı kullanıcıyı geri alır.\n"
        "`/warn @üye [sebep]` - Kullanıcıya uyarı verir.\n"
        "`/warns @üye` - Kullanıcının uyarılarını gösterir.\n"
        "`/unwarn @üye` - Kullanıcının tüm uyarılarını siler.\n"
        "`/modnot @üye [not]` - Kullanıcı hakkında moderasyon notu ekler.\n"
        "`/notlar @üye` - Kullanıcı hakkındaki moderasyon notlarını gösterir.\n"
        "`/kilitle` - Kanalı yazışmaya kapatır.\n"
        "`/kilit-ac` - Kilitli kanalın kilidini açar.\n"
        "`/rol-ekle @üye rol` - Kullanıcıya rol verir.\n\n"
        "**💬 DM VE GÜVENLİK KOMUTLARI**\n"
        "`/dm @üye [mesaj]` - Kullanıcıya bot aracılığıyla özel mesaj gönderir.\n"
        "`/dm-all [mesaj]` - Sunucudaki tüm üyelere toplu DM duyurusu atar.\n"
        "`/log-kur kanal` - Moderasyon loglarının gönderileceği kanalı belirler.\n"
        "`/rapor @üye [sebep]` - Yetkililere rapor gönderir.\n\n"
        "**👤 GENEL / KULLANICI KOMUTLARI**\n"
        "`/avatar @üye` - Seçilen kişinin avatarını gösterir.\n"
        "`/kullanici-bilgi @üye` - Kullanıcı bilgilerini gösterir.\n"
        "`/sunucu-bilgi` - Sunucu bilgilerini gösterir.\n"
        "`/bot-bilgi` - Botun bilgisini gösterir.\n"
        "`/ping` - Bot gecikmesini gösterir.\n"
        "`/yardim` - Bu yardım menüsünü ekrana yansıtır.\n\n"
        "**ℹ️ DİĞER KOMUTLAR**\n"
        "`/soyle mesaj` - Botun yerine mesaj gönderir.\n"
        "`/emoji emoji` - Bot emoji gönderir.\n"
        "`/emoji-yaz metin` - Emojili mesaj gönderir.\n"
        "`/sil sayı` - Kanal mesajlarını siler.\n"
        "`/takma-ad @üye yeni_isim` - Kullanıcının takma adını değiştirir.\n"
        "`/yavasmod saniye` - Kanalda yavaş mod ayarlar.\n"
        "`/davet` - Botun davet linkini gönderir.\n"
        "`/dm-yardim` - Komut bilgilerini Discord DM olarak gönderir.\n\n"
        "**⚠️ NOT:** Moderasyon komutlarını kullanmak için sunucuda yetkili role sahip olmalısın."
    )
    await interaction.response.send_message(commands_text)

@bot.tree.command(name="help", description="Bot komutlarını gösterir.")
@app_commands.describe()
async def help_cmd(interaction: discord.Interaction) -> None:
    await yardım(interaction)

@bot.tree.command(name="komut-sync", description="Sunucuda slash komutlarını tekrar senkronize eder.")
@app_commands.check(is_authorized)
async def komut_sync(interaction: discord.Interaction) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sadece sunucuda kullanılabilir.", ephemeral=True)
        return
    try:
        await bot.tree.sync(guild=interaction.guild)
        await interaction.response.send_message("✅ Komutlar bu sunucuda yeniden senkronize edildi.", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"⚠️ Komut senkronizasyonu başarısız: {e}", ephemeral=True)

@bot.tree.command(name="komut-yenile", description="Sunucuda slash komutlarını tekrar senkronize eder.")
@app_commands.check(is_authorized)
async def komut_yenile(interaction: discord.Interaction) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sadece sunucuda kullanılabilir.", ephemeral=True)
        return
    try:
        await bot.tree.sync(guild=interaction.guild)
        await interaction.response.send_message("✅ Komutlar bu sunucuda yeniden senkronize edildi.", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"⚠️ Komut senkronizasyonu başarısız: {e}", ephemeral=True)

@bot.tree.command(name="komut-liste", description="Botta kayıtlı slash komutlarını listeler.")
async def komut_liste(interaction: discord.Interaction) -> None:
    commands_list = [command.name for command in bot.tree.walk_commands() if command.name]
    commands_text = "\n".join(sorted(commands_list)) or "Komut bulunamadı."
    await interaction.response.send_message(
        f"📜 Kayıtlı komutlar:\n{commands_text}", ephemeral=True
    )

@bot.tree.command(name="davet", description="Botun davet linkini gönderir.")
async def davet(interaction: discord.Interaction) -> None:
    if bot.user is None:
        await interaction.response.send_message("⚠️ Bot bilgileri yüklenemedi.", ephemeral=True)
        return

    invite_url = (
        f"https://discord.com/oauth2/authorize?client_id={bot.user.id}"
        "&permissions=1099779203584&scope=bot%20applications.commands"
    )
    
    embed = discord.Embed(
        title="🤖 Bot Davet Linki",
        description="Aşağıdaki linke tıklayarak botu sunucunuza ekleyebilirsiniz.",
        color=discord.Color.blurple(),
    )
    embed.add_field(name="İzinler", value="Ban, Kick, Timeout, Mesaj Yönetimi ve Daha Fazla", inline=False)
    embed.add_field(name="Davet Linki", value=f"[Bota Tıkla ve Sunucu Seç]({invite_url})", inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="log-kur", description="Log kanalını ayarlar.")
@app_commands.describe(channel="Log mesajlarının gönderileceği kanal")
@app_commands.check(is_authorized)
async def log_kur(interaction: discord.Interaction, channel: discord.TextChannel) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sadece sunucuda kullanılabilir.", ephemeral=True)
        return

    bot.log_channels[str(interaction.guild.id)] = channel.id
    bot.save_log_channels()
    await interaction.response.send_message(
        f"✅ Log kanalı {channel.mention} olarak ayarlandı.",
        ephemeral=True,
    )

@bot.tree.command(name="bot-bilgi", description="Bot hakkında bilgi verir.")
async def botinfo(interaction: discord.Interaction) -> None:
    embed = discord.Embed(
        title="Bot Bilgisi",
        description="Sunucu moderasyon ve yardımcı komutlar.",
        color=discord.Color.blurple(),
    )
    embed.add_field(name="Bot", value=bot.user.mention, inline=False)
    embed.add_field(name="Sunucu Sayısı", value=str(len(bot.guilds)), inline=True)
    embed.add_field(name="Kullanıcı Sayısı", value=str(len(bot.users)), inline=True)
    embed.add_field(name="Prefix", value="Slash komutları (/)", inline=False)
    await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="sunucu-bilgi", description="Sunucu bilgilerini gösterir.")
async def serverinfo(interaction: discord.Interaction) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sadece sunucuda kullanılabilir.", ephemeral=True)
        return

    guild = interaction.guild
    embed = discord.Embed(
        title=f"{guild.name} Bilgisi",
        color=discord.Color.green(),
    )
    embed.add_field(name="Sunucu Sahibi", value=guild.owner.mention if guild.owner else "Bilinmiyor", inline=False)
    embed.add_field(name="Üye Sayısı", value=str(guild.member_count), inline=True)
    embed.add_field(name="Kanal Sayısı", value=str(len(guild.channels)), inline=True)
    embed.add_field(name="Rol Sayısı", value=str(len(guild.roles)), inline=True)
    embed.set_thumbnail(url=guild.icon.url if guild.icon else discord.Embed.Empty)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="kullanici-bilgi", description="Kullanıcı bilgilerini gösterir.")
@app_commands.describe(target="Bilgileri gösterilecek kullanıcı")
async def userinfo(interaction: discord.Interaction, target: discord.Member | None = None) -> None:
    member = target or interaction.user
    embed = discord.Embed(
        title=f"{member.display_name} Bilgileri",
        color=discord.Color.blue(),
    )
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="Sunucuya Katılma", value=member.joined_at.strftime("%Y-%m-%d %H:%M:%S") if member.joined_at else "Bilinmiyor", inline=False)
    embed.add_field(name="Hesap Oluşturma", value=member.created_at.strftime("%Y-%m-%d %H:%M:%S"), inline=False)
    embed.add_field(name="Roller", value=", ".join(role.name for role in member.roles if role.name != "@everyone") or "Yok", inline=False)
    embed.add_field(name="Yönetici mi?", value=str(member.guild_permissions.administrator), inline=True)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="avatar", description="Kullanıcının avatarını gösterir.")
@app_commands.describe(target="Avatarı gösterilecek kullanıcı")
async def avatar(interaction: discord.Interaction, target: discord.Member | None = None) -> None:
    member = target or interaction.user
    embed = discord.Embed(title=f"{member.display_name} Avatar", color=discord.Color.dark_gold())
    embed.set_image(url=member.display_avatar.url)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="soyle", description="Botun yerine mesaj gönderir.")
@app_commands.check(is_authorized)
@app_commands.describe(message="Botun göndereceği mesaj")
async def say(interaction: discord.Interaction, message: str) -> None:
    await interaction.response.send_message(message)

@bot.tree.command(name="emoji", description="Bot emoji gönderir.")
@app_commands.describe(emoji="Gönderilecek emoji")
async def emoji(interaction: discord.Interaction, emoji: str) -> None:
    await interaction.response.send_message(f"{emoji}")

@bot.tree.command(name="ban", description="Kullanıcıyı sunucudan banlar.")
@app_commands.describe(target="Banlanacak kullanıcı", reason="Ban sebebi")
@app_commands.check(is_authorized)
async def ban(interaction: discord.Interaction, target: discord.Member, reason: str) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return

    if target == interaction.user:
        await interaction.response.send_message("🚫 Kendini banlayamazsın.", ephemeral=True)
        return

    if target.top_role >= interaction.user.top_role and interaction.guild.owner_id != interaction.user.id:
        await interaction.response.send_message("🚫 Bu kullanıcıyı banlamak için yeterli role sahip değilsin.", ephemeral=True)
        return

    await interaction.guild.ban(target, reason=reason)
    await interaction.response.send_message(f"✅ {target.mention} başarıyla banlandı. Sebep: {reason}")
    await bot.log_action(
        interaction.guild,
        title="Kullanıcı Banlandı",
        description=f"{target.mention} banlandı.",
        fields=[
            ("Yetkili", interaction.user.mention, True),
            ("Hedef", target.mention, True),
            ("Sebep", reason, False),
        ],
    )

@bot.tree.command(name="kick", description="Kullanıcıyı sunucudan atar.")
@app_commands.describe(target="Atılacak kullanıcı", reason="Atılma sebebi")
@app_commands.check(is_authorized)
async def kick(interaction: discord.Interaction, target: discord.Member, reason: str) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return

    if target == interaction.user:
        await interaction.response.send_message("🚫 Kendini atamazsın.", ephemeral=True)
        return

    if target.top_role >= interaction.user.top_role and interaction.guild.owner_id != interaction.user.id:
        await interaction.response.send_message("🚫 Bu kullanıcıyı atmak için yeterli role sahip değilsin.", ephemeral=True)
        return

    await target.kick(reason=reason)
    await interaction.response.send_message(f"✅ {target.mention} sunucudan atıldı. Sebep: {reason}")
    await bot.log_action(
        interaction.guild,
        title="Kullanıcı Atıldı",
        description=f"{target.mention} sunucudan atıldı.",
        fields=[
            ("Yetkili", interaction.user.mention, True),
            ("Hedef", target.mention, True),
            ("Sebep", reason, False),
        ],
    )

@bot.tree.command(name="mute", description="Kullanıcıyı susturur.")
@app_commands.describe(target="Susturulacak kullanıcı", minutes="Süre (dakika)", reason="Susturma sebebi")
@app_commands.check(is_authorized)
async def mute(interaction: discord.Interaction, target: discord.Member, minutes: int = 10, reason: str = "Belirtilmedi") -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return

    if minutes < 1 or minutes > 1440:
        await interaction.response.send_message("⏱️ Susturma süresi 1 ile 1440 dakika arasında olmalıdır.", ephemeral=True)
        return

    if target == interaction.user:
        await interaction.response.send_message("🚫 Kendini susturamazsın.", ephemeral=True)
        return

    if target.top_role >= interaction.user.top_role and interaction.guild.owner_id != interaction.user.id:
        await interaction.response.send_message("🚫 Bu kullanıcıyı susturmak için yeterli role sahip değilsin.", ephemeral=True)
        return

    until = datetime.utcnow() + timedelta(minutes=minutes)
    await target.edit(timed_out_until=until, reason=reason)
    await interaction.response.send_message(f"✅ {target.mention} {minutes} dakika boyunca susturuldu. Sebep: {reason}")
    await bot.log_action(
        interaction.guild,
        title="Kullanıcı Susturuldu",
        description=f"{target.mention} {minutes} dakika susturuldu.",
        fields=[
            ("Yetkili", interaction.user.mention, True),
            ("Hedef", target.mention, True),
            ("Süre", f"{minutes} dakika", True),
            ("Sebep", reason, False),
        ],
    )

@bot.tree.command(name="ban-kaldir", description="Banlanmış kullanıcıyı geri alır.")
@app_commands.describe(user_id="Banı kaldırılacak kullanıcı ID'si", reason="Sebep")
@app_commands.check(is_authorized)
async def unban(interaction: discord.Interaction, user_id: str, reason: str = "Belirtilmedi") -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return

    try:
        user = discord.Object(id=int(user_id))
    except ValueError:
        await interaction.response.send_message("Lütfen geçerli bir kullanıcı ID'si gir.", ephemeral=True)
        return

    await interaction.guild.unban(user, reason=reason)
    await interaction.response.send_message(f"✅ <@{user_id}> banı kaldırıldı. Sebep: {reason}")
    await bot.log_action(
        interaction.guild,
        title="Ban Kaldırıldı",
        description=f"<@{user_id}> banı kaldırıldı.",
        fields=[
            ("Yetkili", interaction.user.mention, True),
            ("Kullanıcı ID", user_id, True),
            ("Sebep", reason, False),
        ],
    )

@bot.tree.command(name="susturma-kaldir", description="Susturmayı kaldırır.")
@app_commands.describe(target="Susturması kaldırılacak kullanıcı")
@app_commands.check(is_authorized)
async def unmute(interaction: discord.Interaction, target: discord.Member) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return
    await target.edit(timed_out_until=None, reason="Unmute komutu kullanıldı")
    await interaction.response.send_message(f"✅ {target.mention} artık susturulmadı.")
    await bot.log_action(
        interaction.guild,
        title="Susturma Kaldırıldı",
        description=f"{target.mention} artık susturulmadı.",
        fields=[
            ("Yetkili", interaction.user.mention, True),
            ("Hedef", target.mention, True),
        ],
    )

@bot.tree.command(name="sil", description="Kanaldaki mesajları siler.")
@app_commands.describe(amount="Silinecek mesaj sayısı")
@app_commands.check(is_authorized)
async def clear(interaction: discord.Interaction, amount: int = 10) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return
    if amount < 1 or amount > 100:
        await interaction.response.send_message("Lütfen 1 ile 100 arasında bir sayı gir.", ephemeral=True)
        return
    deleted = await interaction.channel.purge(limit=amount)
    await interaction.response.send_message(f"🧹 {len(deleted)} mesaj silindi.", ephemeral=True)
    await bot.log_action(interaction.guild, f"🧹 {interaction.user.mention} {len(deleted)} mesaj sildi. Kanal: {interaction.channel.mention}")

@bot.tree.command(name="takma-ad", description="Kullanıcının takma adını değiştirir.")
@app_commands.describe(target="Takma adı değiştirilecek kullanıcı", nickname="Yeni takma ad")
@app_commands.check(is_authorized)
async def setnick(interaction: discord.Interaction, target: discord.Member, nickname: str) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return
    await target.edit(nick=nickname, reason="Setnick komutu kullanıldı")
    await interaction.response.send_message(f"✅ {target.mention} için yeni takma ad: {nickname}")
    await bot.log_action(interaction.guild, f"✅ {interaction.user.mention} takma adı değiştirdi {target.mention} -> {nickname}")

@bot.tree.command(name="kilitle", description="Kanalı kilitler.")
@app_commands.check(is_authorized)
async def lock(interaction: discord.Interaction) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return
    overwrite = interaction.channel.overwrites_for(interaction.guild.default_role)
    overwrite.send_messages = False
    await interaction.channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
    await interaction.response.send_message("🔒 Bu kanal kilitlendi.")
    await bot.log_action(interaction.guild, f"🔒 {interaction.user.mention} kanalı kilitledi: {interaction.channel.mention}")

@bot.tree.command(name="kilit-ac", description="Kanal kilidini açar.")
@app_commands.check(is_authorized)
async def unlock(interaction: discord.Interaction) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return
    overwrite = interaction.channel.overwrites_for(interaction.guild.default_role)
    overwrite.send_messages = None
    await interaction.channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
    await interaction.response.send_message("🔓 Bu kanal artık açık.")
    await bot.log_action(interaction.guild, f"🔓 {interaction.user.mention} kanalı açtı: {interaction.channel.mention}")

@bot.tree.command(name="yavasmod", description="Kanalda yavaş mod ayarlar.")
@app_commands.describe(delay="Bekleme süresi (saniye)")
@app_commands.check(is_authorized)
async def slowmode(interaction: discord.Interaction, delay: int) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return
    if delay < 0 or delay > 21600:
        await interaction.response.send_message("Lütfen 0 ile 21600 saniye arasında bir değer gir.", ephemeral=True)
        return
    await interaction.channel.edit(slowmode_delay=delay)
    await interaction.response.send_message(f"⏳ Bu kanal için slowmode {delay} saniye olarak ayarlandı.")
    await bot.log_action(interaction.guild, f"⏳ {interaction.user.mention} slowmode ayarladı {interaction.channel.mention} -> {delay} saniye")

@bot.tree.command(name="ping", description="Botun gecikmesini gösterir.")
async def ping(interaction: discord.Interaction) -> None:
    await interaction.response.send_message(f"🏓 Pong! Gecikme: {round(bot.latency * 1000)} ms")

@bot.tree.command(name="emoji-yaz", description="Bot emoji içerikli mesaj gönderir.")
@app_commands.describe(text="Emojili mesaj")
async def emoji_yaz(interaction: discord.Interaction, text: str) -> None:
    await interaction.response.send_message(f"✨ {text} ✨")

@bot.tree.command(name="tempmute", description="Kullanıcıyı belirtilen süre kadar susturur.")
@app_commands.describe(target="Susturulacak kullanıcı", minutes="Süre (dakika)", reason="Sebep")
@app_commands.check(is_authorized)
async def tempmute(interaction: discord.Interaction, target: discord.Member, minutes: int = 10, reason: str = "Belirtilmedi") -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return
    if minutes < 1 or minutes > 1440:
        await interaction.response.send_message("⏱️ Susturma süresi 1 ile 1440 dakika arasında olmalıdır.", ephemeral=True)
        return
    until = datetime.utcnow() + timedelta(minutes=minutes)
    await target.edit(timed_out_until=until, reason=reason)
    await interaction.response.send_message(f"✅ {target.mention} {minutes} dakika susturuldu. Sebep: {reason}")

@bot.tree.command(name="dm-yardim", description="Bot komut bilgilerini DM ile gösterir.")
async def dm_yardim(interaction: discord.Interaction) -> None:
    commands_text = (
        "**📋 SUNUCU MODERASYON BOTU KOMUTLARI**\n\n"
        "**🔨 MODERASYON KOMUTLARI**\n"
        "`/ban @üye [sebep]` - Kullanıcıyı sunucudan uzaklaştırır.\n"
        "`/kick @üye [sebep]` - Kullanıcıyı sunucudan atar.\n"
        "`/mute @üye [dakikalar] [sebep]` - Belirtilen dakika kadar timeout atar.\n"
        "`/susturma-kaldir @üye` - Kullanıcının susturmasını kaldırır.\n"
        "`/ban-kaldir kullanıcı_id [sebep]` - Banlı kullanıcıyı geri alır.\n"
        "`/warn @üye [sebep]` - Kullanıcıya uyarı verir.\n"
        "`/warns @üye` - Kullanıcının uyarılarını gösterir.\n"
        "`/unwarn @üye` - Kullanıcının tüm uyarılarını siler.\n"
        "`/modnot @üye [not]` - Kullanıcı hakkında moderasyon notu ekler.\n"
        "`/notlar @üye` - Kullanıcı hakkındaki moderasyon notlarını gösterir.\n"
        "`/kilitle` - Kanalı yazışmaya kapatır.\n"
        "`/kilit-ac` - Kilitli kanalın kilidini açar.\n"
        "`/rol-ekle @üye rol` - Kullanıcıya rol verir.\n\n"
        "**💬 DM VE GÜVENLİK KOMUTLARI**\n"
        "`/dm @üye [mesaj]` - Kullanıcıya bot aracılığıyla özel mesaj gönderir.\n"
        "`/dm-all [mesaj]` - Sunucudaki tüm üyelere toplu DM duyurusu atar.\n"
        "`/log-kur kanal` - Moderasyon loglarının gönderileceği kanalı belirler.\n"
        "`/rapor @üye [sebep]` - Yetkililere rapor gönderir.\n\n"
        "**👤 GENEL / KULLANICI KOMUTLARI**\n"
        "`/avatar @üye` - Seçilen kişinin avatarını gösterir.\n"
        "`/kullanici-bilgi @üye` - Kullanıcı bilgilerini gösterir.\n"
        "`/sunucu-bilgi` - Sunucu bilgilerini gösterir.\n"
        "`/bot-bilgi` - Botun bilgisini gösterir.\n"
        "`/ping` - Bot gecikmesini gösterir.\n"
        "`/yardim` - Bu yardım menüsünü ekrana yansıtır.\n\n"
        "**ℹ️ DİĞER KOMUTLAR**\n"
        "`/soyle mesaj` - Botun yerine mesaj gönderir.\n"
        "`/emoji emoji` - Bot emoji gönderir.\n"
        "`/emoji-yaz metin` - Emojili mesaj gönderir.\n"
        "`/sil sayı` - Kanal mesajlarını siler.\n"
        "`/takma-ad @üye yeni_isim` - Kullanıcının takma adını değiştirir.\n"
        "`/yavasmod saniye` - Kanalda yavaş mod ayarlar.\n"
        "`/davet` - Botun davet linkini gönderir.\n"
        "`/dm-yardim` - Komut bilgilerini Discord DM olarak gönderir.\n\n"
        "**⚠️ NOT:** Moderasyon komutlarını kullanmak için sunucuda yetkili role sahip olmalısın."
    )
    try:
        await interaction.user.send(commands_text)
        await interaction.response.send_message(
            "📩 Yardım DM olarak gönderildi. Lütfen DM kutunu kontrol et.",
        )
    except discord.Forbidden:
        await interaction.response.send_message(
            "⚠️ DM göndermeye izin yok. Lütfen DM isteğini açın veya `/yardim` kullanın.",
        )



@bot.tree.command(name="dm", description="Seçilen kullanıcıya DM gönderir.")
@app_commands.describe(target="Mesaj gönderilecek kullanıcı", message="Gönderilecek mesaj")
@app_commands.check(is_authorized)
async def dm(interaction: discord.Interaction, target: discord.Member, message: str) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sadece sunucuda kullanılabilir.", ephemeral=True)
        return

    try:
        await target.send(message)
        await interaction.response.send_message(
            f"📩 Mesaj {target.mention} kullanıcısına gönderildi.",
            ephemeral=True,
        )
    except discord.Forbidden:
        await interaction.response.send_message(
            "⚠️ Bu kullanıcı DM almıyor veya engelledi.",
            ephemeral=True,
        )

@bot.tree.command(name="dm-all", description="Sunucudaki tüm üyelere DM gönderir.")
@app_commands.describe(message="Gönderilecek mesaj")
@app_commands.check(is_authorized)
async def dm_all(interaction: discord.Interaction, message: str) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sadece sunucuda kullanılabilir.", ephemeral=True)
        return

    sent = 0
    failed = 0
    for member in interaction.guild.members:
        if member.bot:
            continue
        try:
            await member.send(message)
            sent += 1
        except discord.Forbidden:
            failed += 1
    await interaction.response.send_message(
        f"📩 Mesaj gönderildi: {sent} üyeye. DM engelli: {failed} üye.",
        ephemeral=True,
    )

@bot.tree.command(name="rol-ekle", description="Kullanıcıya rol verir.")
@app_commands.describe(target="Rol verilecek kullanıcı", role="Verilecek rol")
@app_commands.check(is_authorized)
async def rol_ekle(interaction: discord.Interaction, target: discord.Member, role: discord.Role) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return
    await target.add_roles(role, reason="Rol ekleme komutu kullanıldı")
    await interaction.response.send_message(f"✅ {target.mention} kullanıcısına {role.mention} role verildi.")
    await bot.log_action(
        interaction.guild,
        title="Rol Verildi",
        description=f"{target.mention} kullanıcısına rol verildi.",
        fields=[
            ("Yetkili", interaction.user.mention, True),
            ("Hedef", target.mention, True),
            ("Rol", role.mention, True),
        ],
    )

@bot.tree.command(name="rapor", description="Yetkililere şikayet göndermek için kullanılır.")
@app_commands.describe(target="Şikayet edilecek kullanıcı", reason="Şikayet sebebi")
async def report(interaction: discord.Interaction, target: discord.Member, reason: str) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sadece sunucuda kullanılabilir.", ephemeral=True)
        return

    report_message = (
        f"📩 **Rapor bildirimi**\n"
        f"Gönderen: {interaction.user.mention}\n"
        f"Hedef: {target.mention}\n"
        f"Sebep: {reason}"
    )

    staff_members = set()
    if interaction.guild.owner:
        staff_members.add(interaction.guild.owner)

    for member in interaction.guild.members:
        if member == interaction.user:
            continue
        if member.guild_permissions.administrator or member.guild_permissions.manage_guild or member.guild_permissions.manage_messages:
            staff_members.add(member)

    if not staff_members:
        await interaction.response.send_message(
            "⚠️ Bu sunucuda raporu alabilecek bir yetkili bulunamadı.",
            ephemeral=True,
        )
        return

    delivered = 0
    for staff in staff_members:
        try:
            await staff.send(report_message)
            delivered += 1
        except discord.Forbidden:
            continue

    await interaction.response.send_message(
        f"📩 Rapor {delivered} yetkiliye iletildi."
        if delivered > 0
        else "⚠️ Rapor gönderilemedi, yetkililer DM alınmıyor.",
        ephemeral=True,
    )
    await bot.log_action(
        interaction.guild,
        title="Rapor Gönderildi",
        description=f"{interaction.user.mention} tarafından rapor gönderildi.",
        fields=[
            ("Yetkili", interaction.user.mention, True),
            ("Hedef", target.mention, True),
            ("Sebep", reason, False),
        ],
    )

@bot.tree.command(name="warn", description="Kullanıcıya uyarı verir.")
@app_commands.describe(target="Uyarı verilecek kullanıcı", reason="Uyarı sebebi")
@app_commands.check(is_authorized)
async def warn(interaction: discord.Interaction, target: discord.Member, reason: str = "Belirtilmedi") -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return

    if target == interaction.user:
        await interaction.response.send_message("🚫 Kendine uyarı veremezsin.", ephemeral=True)
        return

    user_key = f"{interaction.guild.id}_{target.id}"
    if user_key not in bot.warnings:
        bot.warnings[user_key] = []

    warning = {
        "reason": reason,
        "moderator": str(interaction.user),
        "timestamp": datetime.utcnow().isoformat()
    }
    bot.warnings[user_key].append(warning)
    bot.save_warnings()

    await interaction.response.send_message(f"⚠️ {target.mention} kullanıcısına uyarı verildi. Sebep: {reason}")
    
    try:
        await target.send(f"⚠️ {interaction.guild.name} sunucusunda uyarı aldın!\nSebep: {reason}\nYetkiliye: {interaction.user.mention}")
    except discord.Forbidden:
        pass

    await bot.log_action(
        interaction.guild,
        title="Uyarı Verildi",
        description=f"{target.mention} kullanıcısına uyarı verildi.",
        fields=[
            ("Yetkili", interaction.user.mention, True),
            ("Hedef", target.mention, True),
            ("Sebep", reason, False),
            ("Toplam Uyarı", str(len(bot.warnings[user_key])), True),
        ],
    )

@bot.tree.command(name="warns", description="Kullanıcının uyarılarını gösterir.")
@app_commands.describe(target="Uyarıları gösterilecek kullanıcı")
@app_commands.check(is_authorized)
async def warns(interaction: discord.Interaction, target: discord.Member) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return

    user_key = f"{interaction.guild.id}_{target.id}"
    warnings_list = bot.warnings.get(user_key, [])

    if not warnings_list:
        await interaction.response.send_message(f"✅ {target.mention} kullanıcısının uyarısı yok.", ephemeral=True)
        return

    embed = discord.Embed(
        title=f"{target.display_name} - Uyarılar",
        color=discord.Color.orange(),
    )
    
    for idx, w in enumerate(warnings_list, 1):
        embed.add_field(
            name=f"Uyarı #{idx}",
            value=f"**Sebep:** {w['reason']}\n**Yetkili:** {w['moderator']}\n**Zaman:** {w['timestamp'][:10]}",
            inline=False
        )

    embed.set_footer(text=f"Toplam Uyarı: {len(warnings_list)}")
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="unwarn", description="Kullanıcının uyarılarını siler.")
@app_commands.describe(target="Uyarıları silinecek kullanıcı")
@app_commands.check(is_authorized)
async def unwarn(interaction: discord.Interaction, target: discord.Member) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return

    user_key = f"{interaction.guild.id}_{target.id}"
    
    if user_key not in bot.warnings or not bot.warnings[user_key]:
        await interaction.response.send_message(f"✅ {target.mention} kullanıcısının uyarısı zaten yok.", ephemeral=True)
        return

    bot.warnings[user_key] = []
    bot.save_warnings()

    await interaction.response.send_message(f"✅ {target.mention} kullanıcısının tüm uyarıları silindi.")
    await bot.log_action(
        interaction.guild,
        title="Uyarılar Silindi",
        description=f"{target.mention} kullanıcısının tüm uyarıları silindi.",
        fields=[
            ("Yetkili", interaction.user.mention, True),
            ("Hedef", target.mention, True),
        ],
    )

@bot.tree.command(name="modnot", description="Kullanıcı hakkında moderasyon notu ekler.")
@app_commands.describe(target="Not eklenecek kullanıcı", not_="Moderasyon notu")
@app_commands.check(is_authorized)
async def modnot(interaction: discord.Interaction, target: discord.Member, not_: str) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return

    user_key = f"{interaction.guild.id}_{target.id}"
    if user_key not in bot.mod_notes:
        bot.mod_notes[user_key] = []

    note = {
        "content": not_,
        "moderator": str(interaction.user),
        "timestamp": datetime.utcnow().isoformat()
    }
    bot.mod_notes[user_key].append(note)
    bot.save_mod_notes()

    await interaction.response.send_message(f"📝 {target.mention} hakkında not eklendi.")
    await bot.log_action(
        interaction.guild,
        title="Moderasyon Notu Eklendi",
        description=f"{target.mention} hakkında not eklendi.",
        fields=[
            ("Yetkili", interaction.user.mention, True),
            ("Hedef", target.mention, True),
            ("Not", not_, False),
        ],
    )

@bot.tree.command(name="notlar", description="Kullanıcı hakkındaki moderasyon notlarını gösterir.")
@app_commands.describe(target="Notları gösterilecek kullanıcı")
@app_commands.check(is_authorized)
async def notlar(interaction: discord.Interaction, target: discord.Member) -> None:
    if interaction.guild is None:
        await interaction.response.send_message("Bu komut sunucu içinde kullanılabilir.", ephemeral=True)
        return

    user_key = f"{interaction.guild.id}_{target.id}"
    notes_list = bot.mod_notes.get(user_key, [])

    if not notes_list:
        await interaction.response.send_message(f"✅ {target.mention} hakkında not yok.", ephemeral=True)
        return

    embed = discord.Embed(
        title=f"{target.display_name} - Moderasyon Notları",
        color=discord.Color.blue(),
    )
    
    for idx, n in enumerate(notes_list, 1):
        embed.add_field(
            name=f"Not #{idx}",
            value=f"**İçerik:** {n['content']}\n**Yetkili:** {n['moderator']}\n**Zaman:** {n['timestamp'][:10]}",
            inline=False
        )

    embed.set_footer(text=f"Toplam Not: {len(notes_list)}")
    await interaction.response.send_message(embed=embed)

if __name__ == "__main__":
    token = os.getenv("DISCORD_BOT_TOKEN", TOKEN)
    if token == "YOUR_BOT_TOKEN_HERE" or not token:
        print("Lütfen bot tokeninizi `DISCORD_BOT_TOKEN` ortam değişkenine veya bot.py içindeki TOKEN değişkenine ekleyin.")
    else:
        bot.run(token)
