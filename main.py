# ============================================================
# EMILIA RP - 1/6 - BAN-WARN - LUNGO
# ============================================================
import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiohttp
import os, json, time
from datetime import datetime
import pytz

TOKEN = os.getenv("DISCORD_TOKEN")
ITALIA = pytz.timezone("Europe/Rome")

intents = discord.Intents.default()
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

# --- PERMESSI ---
def is_admin(interaction):
    return interaction.user.guild_permissions.administrator

def can_use_app(interaction):
    p = interaction.user.guild_permissions
    return p.administrator or p.use_application_commands

def carica():
    try:
        with open("config6.json") as f: return json.load(f)
    except: return {}
def salva(d):
    with open("config6.json","w") as f: json.dump(d,f)
def get_cfg(guild_id, nome):
    return carica().get(str(guild_id), {}).get(nome, {})
def set_cfg(guild_id, nome, log_id, pannello_id):
    d = carica()
    g = d.get(str(guild_id), {})
    g[nome] = {"log": log_id, "pannello": pannello_id}
    d[str(guild_id)] = g
    salva(d)

def load_db():
    try:
        with open("db.json") as f: return json.load(f)
    except: return {}
def save_db(d):
    with open("db.json","w") as f: json.dump(d,f)

async def get_roblox_data(username):
    async with aiohttp.ClientSession() as session:
        async with session.post("https://users.roblox.com/v1/usernames/users", json={"usernames":[username],"excludeBannedUsers":False}) as r:
            data = await r.json()
            if not data.get("data"): return None, None
            uid = data["data"][0]["id"]
        async with session.get(f"https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds={uid}&size=420x420&format=Png&isCircular=false") as r2:
            d2 = await r2.json()
            return uid, d2["data"][0]["imageUrl"]
    return None, None

# ============================================================
# 1) BAN-WARN - DESCRIPTION LUNGA
# ============================================================
class RevocaBanView(discord.ui.View):
    def __init__(self, nome):
        super().__init__(timeout=None); self.nome_giocatore=nome
    @discord.ui.button(label="✅ REVOCA BAN", style=discord.ButtonStyle.green, custom_id="revoca_ban_btn")
    async def revoca_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        # REVOCA SOLO ADMIN
        if not is_admin(interaction):
            return await interaction.response.send_message("❌ Solo chi ha Amministratore può revocare un ban!", ephemeral=True)
        button.disabled=True; button.label="✅ BAN REVOCATO"
        await interaction.response.edit_message(view=self)
        e=discord.Embed(title="✅ BAN REVOCATO", description=f"{interaction.user.mention} ha revocato il ban di **{self.nome_giocatore}**\n\nIl giocatore **{self.nome_giocatore}** è stato **SBANNATO** e può tornare in città.", color=0x00FF00)
        e.set_footer(text=f"Revocato da: {interaction.user.display_name}")
        e.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        await interaction.channel.send(content=f"{interaction.user.mention} ha revocato il ban di **{self.nome_giocatore}** - SBANNATO ✅", embed=e)

class BanModal(discord.ui.Modal, title="BAN - Cittadino"):
    nome=discord.ui.TextInput(label="Nome Roblox", placeholder="Es. Gigitopo17", required=True)
    motivo=discord.ui.TextInput(label="MOTIVO", placeholder="Es. Raid", required=True)
    giorni=discord.ui.TextInput(label="Giorni", placeholder="Es. 7 o perma", required=True)
    descrizione=discord.ui.TextInput(label="Cosa è successo? Spiega", placeholder="Es. Il cittadino è entrato in città e ha iniziato a...", style=discord.TextStyle.paragraph, required=True, max_length=1000)
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        cfg=get_cfg(interaction.guild.id,"banwarn")
        if not cfg.get("log"): return await interaction.followup.send("❌ Prima fai /pannello_banwarn!", ephemeral=True)
        uid, avatar = await get_roblox_data(self.nome.value)
        e=discord.Embed(title="🔨 BAN - CITTADINO ESPULSO DALLA CITTÀ", description=f"Si comunica ufficialmente che il cittadino **{self.nome.value}** è stato **BANNATO** dalla città.\n\nLa decisione è stata presa dallo staff dopo aver valutato la gravità di quanto accaduto.", color=0xFF0000)
        if avatar: e.set_thumbnail(url=avatar); e.set_image(url=avatar)
        e.add_field(name="👤 Nome Roblox", value=f"`{self.nome.value}`", inline=False)
        e.add_field(name="📅 Durata Ban", value=f"**{self.giorni.value} giorni** - Se c'è scritto perma è PERMANENTE.", inline=False)
        e.add_field(name="📝 MOTIVO UFFICIALE", value=f"**{self.motivo.value}**", inline=False)
        e.add_field(name="📖 COSA È SUCCESSO - SPIEGAZIONE COMPLETA", value=f"{self.descrizione.value}", inline=False)
        e.add_field(name="⚖️ DECISIONE DELLO STAFF", value="Dopo aver controllato prove, clip e testimonianze, lo staff ha deciso di applicare il ban per mantenere la città pulita e rispettosa per tutti i cittadini.", inline=False)
        e.set_footer(text=f"Firmato da: {interaction.user.display_name} | {interaction.user.name} | Staff Città")
        e.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        forum=bot.get_channel(cfg["log"]) or await bot.fetch_channel(cfg["log"])
        if isinstance(forum, discord.ForumChannel): await forum.create_thread(name=f"BAN - {self.nome.value} - {self.giorni.value} giorni", embed=e, view=RevocaBanView(self.nome.value))
        else: await forum.send(embed=e, view=RevocaBanView(self.nome.value))
        await interaction.followup.send(f"✅ Ban pubblicato in {forum.mention}!", ephemeral=True)

class WarnModal(discord.ui.Modal, title="WARN - Cittadino"):
    nome=discord.ui.TextInput(label="Nome Roblox", placeholder="Es. Gigitopo17", required=True)
    numero=discord.ui.TextInput(label="Numero Warn", placeholder="Es. 1 / 2 / 3", required=True)
    motivo=discord.ui.TextInput(label="Motivo", placeholder="Es. Fail RP", required=True)
    descrizione=discord.ui.TextInput(label="Cosa è successo? Spiega", placeholder="Es. Il cittadino durante l'RP ha...", style=discord.TextStyle.paragraph, required=True, max_length=1000)
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        cfg=get_cfg(interaction.guild.id,"banwarn")
        if not cfg.get("log"): return await interaction.followup.send("❌ Prima fai /pannello_banwarn!", ephemeral=True)
        uid, avatar = await get_roblox_data(self.nome.value)
        e=discord.Embed(title="⚠️ WARN - AVVISO UFFICIALE", description=f"Si comunica ufficialmente che il cittadino **{self.nome.value}** ha ricevuto un **WARN**.\n\nQuesto è un avviso ufficiale dello staff. Il cittadino è invitato a leggere attentamente cosa è successo e a non ripetere più questo comportamento.", color=0xFFA500)
        if avatar: e.set_thumbnail(url=avatar); e.set_image(url=avatar)
        e.add_field(name="👤 Nome Roblox", value=f"`{self.nome.value}`", inline=False)
        e.add_field(name="🔢 Numero Warn", value=f"Questo è il **Warn numero {self.numero.value}**", inline=False)
        e.add_field(name="📝 MOTIVO UFFICIALE", value=f"**{self.motivo.value}**", inline=False)
        e.add_field(name="📖 COSA È SUCCESSO - SPIEGAZIONE COMPLETA", value=f"{self.descrizione.value}", inline=False)
        e.add_field(name="⚖️ COSA SUCCEDE ORA?", value="Al raggiungimento di 3 warn verrà bannato dalla città. Si consiglia di rileggere il regolamento e comportarsi correttamente in RP.", inline=False)
        e.set_footer(text=f"Firmato da: {interaction.user.display_name} | {interaction.user.name} | Staff Città")
        e.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)
        forum=bot.get_channel(cfg["log"]) or await bot.fetch_channel(cfg["log"])
        if isinstance(forum, discord.ForumChannel): await forum.create_thread(name=f"WARN {self.numero.value} - {self.nome.value}", embed=e)
        else: await forum.send(embed=e)
        await interaction.followup.send(f"✅ Warn pubblicato in {forum.mention}!", ephemeral=True)

class BanWarnView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="🔨 BAN", style=discord.ButtonStyle.red, custom_id="ban_btn")
    async def ban_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not can_use_app(interaction): return await interaction.response.send_message("❌ Non hai il permesso di utilizzare le app!", ephemeral=True)
        await interaction.response.send_modal(BanModal())
    @discord.ui.button(label="⚠️ WARN", style=discord.ButtonStyle.primary, custom_id="warn_btn")
    async def warn_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not can_use_app(interaction): return await interaction.response.send_message("❌ Non hai il permesso di utilizzare le app!", ephemeral=True)
        await interaction.response.send_modal(WarnModal())

@bot.tree.command(name="pannello_banwarn", description="Ban-Warn: scegli LOG e PANNELLO")
async def pannello_banwarn(interaction: discord.Interaction, log: discord.abc.GuildChannel, pannello_canale: discord.abc.GuildChannel):
    if not can_use_app(interaction): return await interaction.response.send_message("❌ Non hai il permesso di utilizzare le app o Amministratore!", ephemeral=True)
    set_cfg(interaction.guild.id,"banwarn",log.id,pannello_canale.id)
    e=discord.Embed(title="🛡️ Pannello Moderazione", description="Clicca un bottone per bannare o warnare un cittadino.", color=0x2b2d31)
    await pannello_canale.send(embed=e, view=BanWarnView())
    await interaction.response.send_message(f"✅ BAN-WARN\n📝 LOG -> {log.mention}\n🛡️ PANNELLO -> {pannello_canale.mention}", ephemeral=True)

# ============================================================
# 2/6 - NATALE
# ============================================================
IMG_TOP="https://images.unsplash.com/photo-1512389142860-9c449e58a543?w=800"
IMG_MARE="https://images.unsplash.com/photo-1519681393784-d120267933ba?w=800"
IMG_SHOP="https://images.unsplash.com/photo-1544277519-3a6fa21a3e2f?w=800"
PREMI_SHOP={1:("1000 Pacchetti","🚗 Macchina Preferita"),2:("2000 Pacchetti","🎟️ Ticket Giveaway Natale"),3:("3000 Pacchetti","🏠 Casa di Natale"),4:("4000 Pacchetti","💰 500k Soldi RP"),5:("5000 Pacchetti","🎅 Ruolo Babbo Natale"),6:("6000 Pacchetti","🏎️ Auto Sportiva Esclusiva"),7:("7000 Pacchetti","👑 VIP 30 Giorni"),8:("8000 Pacchetti","🔫 Arma Esclusiva Natale"),9:("9000 Pacchetti","🎨 Skin Natalizia"),10:("10000 Pacchetti","🎁 Mystery Box Grande"),11:("11000 Pacchetti","🚁 Elicottero Natale"),12:("12000 Pacchetti","💎 Diamanti RP"),13:("13000 Pacchetti","🏰 Villa di Natale"),14:("14000 Pacchetti","🎮 Pass Battaglia"),15:("15000 Pacchetti","🦸 Super Potere RP"),16:("16000 Pacchetti","🚤 Barca di Natale"),17:("17000 Pacchetti","📱 Telefono D'oro"),18:("18000 Pacchetti","🎰 10 Ticket Giveaway"),19:("19000 Pacchetti","👔 Outfit Boss"),20:("20000 Pacchetti","🏆 Titolo Leggenda"),21:("21000 Pacchetti","🐉 Pet Drago Natale"),22:("22000 Pacchetti","🌟 Ruolo Stella Natale"),23:("23000 Pacchetti","🚀 Boost x3"),24:("24000 Pacchetti","🎅 TUTTO il Pacchetto Natale"),25:("25000 Pacchetti","👑 BOSS FINALE - TUTTO + 1M RP")}
def get_oggi(): return datetime.now(ITALIA)

class CalendarioSelect(discord.ui.Select):
    def __init__(self):
        opts=[discord.SelectOption(label=f"Giorno {i}", description=f"Apri {i}/12 - 1000 Pacchetti", emoji="🎁", value=str(i)) for i in range(1,26)]
        super().__init__(placeholder="🎄 Scegli la casella...", options=opts, min_values=1, max_values=1, custom_id="cal_select")
    async def callback(self, interaction):
        await interaction.response.defer(ephemeral=True)
        giorno=int(self.values[0]); uid=str(interaction.user.id); db=load_db(); oggi=get_oggi()
        if oggi.month!=12: return await interaction.followup.send("❌ Solo a Dicembre!", ephemeral=True)
        if giorno>oggi.day: return await interaction.followup.send(f"❌ Oggi è il {oggi.day}/12!", ephemeral=True)
        u=db.get(uid,{"pacchetti":0,"aperti":[],"ultimo_giorno":"","comprati":[]})
        if giorno in u["aperti"]: return await interaction.followup.send(f"❌ Hai già aperto la {giorno}!", ephemeral=True)
        u["pacchetti"]+=1000; u["aperti"].append(giorno); db[uid]=u; save_db(db)
        e=discord.Embed(title=f"🎁 CASELLA {giorno} CLAIMATA!", description=f"**Hai vinto +1000 Pacchetti!**\nOra hai: **{u['pacchetti']} 📦**", color=0xFF0000); e.set_image(url=IMG_MARE)
        await interaction.followup.send(embed=e, ephemeral=True)
class CalendarioView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None); self.add_item(CalendarioSelect())
class ShopSelect(discord.ui.Select):
    def __init__(self):
        opts=[discord.SelectOption(label=f"Casella {i} - {PREMI_SHOP[i][0]}", description=f"Premio: {PREMI_SHOP[i][1]}", emoji="🎁", value=str(i)) for i in range(1,26)]
        super().__init__(placeholder="🛒 Scegli cosa comprare...", options=opts, min_values=1, max_values=1, custom_id="shop_select")
    async def callback(self, interaction):
        await interaction.response.defer(ephemeral=True)
        scelta=int(self.values[0]); costo= scelta*1000; premio=PREMI_SHOP[scelta][1]; uid=str(interaction.user.id); db=load_db()
        u=db.get(uid,{"pacchetti":0,"aperti":[],"comprati":[]})
        if scelta in u.get("comprati",[]): return await interaction.followup.send("❌ Hai già comprato!", ephemeral=True)
        if u["pacchetti"]<costo: return await interaction.followup.send(f"❌ Ti servono {costo}! Hai {u['pacchetti']} 📦", ephemeral=True)
        u["pacchetti"]-=costo; u["comprati"].append(scelta); db[uid]=u; save_db(db)
        e=discord.Embed(title=f"✅ COMPRATO! Casella {scelta}", description=f"**Hai comprato:** {premio}\n**Ti restano:** {u['pacchetti']} 📦", color=0x00FF00); e.set_image(url=IMG_SHOP)
        await interaction.followup.send(embed=e, ephemeral=True)
class ShopView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None); self.add_item(ShopSelect())
class PannelloNataleView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="🎄 CALENDARIO DI NATALE", style=discord.ButtonStyle.red, custom_id="cal_pers")
    async def cal_btn(self, interaction, button):
        await interaction.response.defer(ephemeral=True); oggi=get_oggi()
        e=discord.Embed(title="🎄 CALENDARIO - EMILIA RP", description=f"**Oggi è il {oggi.day}/12!**\nOgni casella = **1000 Pacchetti**", color=0xFF0000); e.set_image(url=IMG_MARE)
        await interaction.followup.send(embed=e, view=CalendarioView(), ephemeral=True)
    @discord.ui.button(label="🎁 SHOP NATALE", style=discord.ButtonStyle.green, custom_id="shop_pers")
    async def shop_btn(self, interaction, button):
        await interaction.response.defer(ephemeral=True); uid=str(interaction.user.id); db=load_db(); u=db.get(uid,{"pacchetti":0})
        e=discord.Embed(title="🎁 SHOP NATALE - EMILIA RP", description=f"**Hai: {u['pacchetti']} 📦 Pacchetti**", color=0x00FF00); e.set_image(url=IMG_SHOP)
        await interaction.followup.send(embed=e, view=ShopView(), ephemeral=True)

@bot.tree.command(name="pannello_natale", description="Natale: LOG=Shop, PANNELLO=Pannello Natale")
async def pannello_natale(interaction: discord.Interaction, log: discord.abc.GuildChannel, pannello_canale: discord.abc.GuildChannel):
    if not can_use_app(interaction): return await interaction.response.send_message("❌ Non hai il permesso di utilizzare le app o Amministratore!", ephemeral=True)
    set_cfg(interaction.guild.id,"natale",log.id,pannello_canale.id)
    e=discord.Embed(title="🎄 NATALIZZIO - EMILIA RP 🎄", description="**Benvenuto!**\n\n🎁 Calendario: 1 al giorno = 1000 Pacchetti\n🛒 Shop: Compra automatico!", color=0xFF0000); e.set_image(url=IMG_TOP); e.set_thumbnail(url=IMG_MARE); e.set_footer(text="EMILIA RP • NATALIZZIO")
    await pannello_canale.send(embed=e, view=PannelloNataleView())
    se=discord.Embed(title="🎁 SHOP NATALE - EMILIA RP", description="Compra! 25 Caselle, 25 Premi!", color=0x00FF00); se.set_image(url=IMG_SHOP)
    await log.send(embed=se, view=ShopView())
    await interaction.response.send_message(f"✅ NATALE\n🛒 LOG/SHOP -> {log.mention}\n🎄 PANNELLO -> {pannello_canale.mention}", ephemeral=True)

# ============================================================
# 3/6 - BAN APPEAL
# ============================================================
GIF_PANNELLO="https://cdn.discordapp.com/attachments/1580845588814233680/1580865943184216114/image0.gif?ex=6b1d07a3&is=6b1bb623&hm=965638699f5283b794e4f5da0ffd716da91fcb7a6ff14168af61627ec4cfedcd&"
GIF_ACCETTA="https://cdn.discordapp.com/attachments/1580845588814233680/1580865943914029157/image2.gif?ex=6b1d07a4&is=6b1bb624&hm=a4647be8a2d8996f7b4cfd594e1024dc755350b9b651b2e7abe875fe665d0f5c&"
GIF_RIFIUTA="https://cdn.discordapp.com/attachments/1580845588814233680/1580865943540600832/image1.gif?ex=6b1d07a4&is=6b1bb624&hm=20023d79ee64b098ec920df11fe754d780e7da574e9754b3eda942296f661167&"
def embed_pannello_appeal():
    e=discord.Embed(title="📌・BAN APPEAL - EMILIA RP 🐉", description="Sei stato bannato da **Emilia RP**? 📌\n\nPuoi chiedere una seconda possibilità! 💖\n\n📌 Premi **FAI APPELLO** qui sotto\n📌 Scrivi Nome Discord, Nome Roblox, Perche vuoi essere sbannato?\n📌 Premi Invia!\n\n👮 Lo staff leggerà la tua richiesta!\n⏰ Risposta in 24-48 ore!", color=0xFF00FF)
    e.set_author(name="📌 Emilia RP • Ban Appeal", icon_url=GIF_PANNELLO); e.set_image(url=GIF_PANNELLO); e.set_thumbnail(url=GIF_PANNELLO); e.set_footer(text="📌 Emilia RP", icon_url=GIF_PANNELLO); return e
class AppealModal(discord.ui.Modal, title="📌 Ban Appeal"):
    nome_discord=discord.ui.TextInput(label="Nome Discord", placeholder="Es: wise...", required=True, max_length=50)
    nome_roblox=discord.ui.TextInput(label="Nome Roblox", placeholder="Es: wise_roblox...", required=True, max_length=50)
    perche_sban=discord.ui.TextInput(label="Perche vuoi essere sbannato?", placeholder="Perché?", style=discord.TextStyle.paragraph, required=True)
    async def on_submit(self, interaction: discord.Interaction):
        cfg=get_cfg(interaction.guild.id,"appeal")
        if not cfg.get("log"): return await interaction.response.send_message("❌ Prima fai /pannello_appeal!", ephemeral=True)
        canale=bot.get_channel(cfg["log"]) or await bot.fetch_channel(cfg["log"])
        e=discord.Embed(title="📌・NUOVA RICHIESTA", color=0xFFFF00)
        e.add_field(name="Nome Discord", value=self.nome_discord.value, inline=False)
        e.add_field(name="Nome Roblox", value=self.nome_roblox.value, inline=False)
        e.add_field(name="Perche vuoi essere sbannato?", value=self.perche_sban.value, inline=False)
        e.add_field(name="Utente", value=f"<@{interaction.user.id}>", inline=False)
        e.add_field(name="Stato", value="⏳ In attesa...", inline=False)
        e.set_author(name="📌 Nuova Richiesta", icon_url=GIF_PANNELLO); e.set_image(url=GIF_PANNELLO); e.set_thumbnail(url=GIF_PANNELLO); e.set_footer(text="📌 Emilia RP", icon_url=GIF_PANNELLO)
        await canale.send(embed=e, view=StaffAppealView(interaction.user.id, self.nome_discord.value, self.nome_roblox.value, self.perche_sban.value))
        await interaction.response.send_message("✅ Inviato!", ephemeral=True)
class StaffAppealView(discord.ui.View):
    def __init__(self, user_id, nd, nr, perche):
        super().__init__(timeout=None); self.user_id=user_id; self.nome_discord=nd; self.nome_roblox=nr; self.perche=perche
    @discord.ui.button(label="Accetta", style=discord.ButtonStyle.green, emoji="✅", custom_id="appeal_accetta")
    async def accetta(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not can_use_app(interaction): return await interaction.response.send_message("❌ Solo chi ha Amministratore o Utilizza App!", ephemeral=True)
        e=discord.Embed(title="✅・ACCETTATO - EMILIA RP 📌", color=0x00FF00)
        e.add_field(name="Nome Discord", value=self.nome_discord, inline=False); e.add_field(name="Nome Roblox", value=self.nome_roblox, inline=False); e.add_field(name="Perche vuoi essere sbannato?", value=self.perche, inline=False); e.add_field(name="Utente", value=f"<@{self.user_id}>", inline=False); e.add_field(name="Stato", value=f"✅ Accettato da {interaction.user.mention}", inline=False)
        e.set_author(name="✅ Accettato", icon_url=GIF_ACCETTA); e.set_image(url=GIF_ACCETTA); e.set_thumbnail(url=GIF_ACCETTA); e.set_footer(text="📌 Emilia RP • Accettato", icon_url=GIF_ACCETTA)
        await interaction.message.edit(embed=e, view=None)
        try:
            u = await bot.fetch_user(self.user_id)
            dm = discord.Embed(title="✅ ACCETTATO", description="Ciao! Accettato!", color=0x00FF00)
            await u.send(embed=dm)
        except: pass
        await interaction.response.send_message("✅ Accettato! Bottoni tolti!", ephemeral=True)
    @discord.ui.button(label="Rifiuta", style=discord.ButtonStyle.red, emoji="❌", custom_id="appeal_rifiuta")
    async def rifiuta(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not can_use_app(interaction): return await interaction.response.send_message("❌ Solo chi ha Amministratore o Utilizza App!", ephemeral=True)
        e=discord.Embed(title="❌・RIFIUTATO - EMILIA RP 📌", color=0xFF0000)
        e.add_field(name="Nome Discord", value=self.nome_discord, inline=False); e.add_field(name="Nome Roblox", value=self.nome_roblox, inline=False); e.add_field(name="Perche vuoi essere sbannato?", value=self.perche, inline=False); e.add_field(name="Utente", value=f"<@{self.user_id}>", inline=False); e.add_field(name="Stato", value=f"❌ Rifiutato da {interaction.user.mention}", inline=False)
        e.set_author(name="❌ Rifiutato", icon_url=GIF_RIFIUTA); e.set_image(url=GIF_RIFIUTA); e.set_thumbnail(url=GIF_RIFIUTA); e.set_footer(text="📌 Emilia RP • Rifiutato", icon_url=GIF_RIFIUTA)
        await interaction.message.edit(embed=e, view=None)
        try:
            u=await bot.fetch_user(self.user_id)
            dm=discord.Embed(title="❌・APPEAL RIFIUTATO - EMILIA RP 📌", description=f"Ciao <@{self.user_id}>... 😔\n\nIl tuo Ban Appeal è stato **RIFIUTATO**. ❌\n\nResti bannato per ora. Riprova tra 30 giorni. ⏰", color=0xFF0000)
            dm.set_author(name="❌ Rifiutato", icon_url=GIF_RIFIUTA); dm.set_image(url=GIF_RIFIUTA); dm.set_thumbnail(url=GIF_RIFIUTA); dm.set_footer(text="📌 Emilia RP", icon_url=GIF_RIFIUTA)
            await u.send(embed=dm)
        except: pass
        await interaction.response.send_message("❌ Rifiutato! Bottoni tolti!", ephemeral=True)
class PanelAppealView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="📌 FAI APPELLO", style=discord.ButtonStyle.blurple, emoji="📌", custom_id="appeal_btn")
    async def apello(self, interaction: discord.Interaction, button: discord.ui.Button): await interaction.response.send_modal(AppealModal())

@bot.tree.command(name="pannello_appeal", description="Appeal: LOG=Richieste, PANNELLO=Fai Appello")
async def pannello_appeal(interaction: discord.Interaction, log: discord.abc.GuildChannel, pannello_canale: discord.abc.GuildChannel):
    if not can_use_app(interaction): return await interaction.response.send_message("❌ Solo chi ha Amministratore o Utilizza App!", ephemeral=True)
    set_cfg(interaction.guild.id,"appeal",log.id,pannello_canale.id)
    await pannello_canale.send(embed=embed_pannello_appeal(), view=PanelAppealView())
    await interaction.response.send_message(f"✅ APPEAL\n📝 LOG -> {log.mention}\n📌 PANNELLO -> {pannello_canale.mention}", ephemeral=True)

# ============================================================
# 4/6 - SHIFT - ADMIN o UTILIZZA APP
# ============================================================
try:
    with open("shifts.json") as f: shifts_data=json.load(f)
except: shifts_data={}
def salva_shifts():
    with open("shifts.json","w") as f: json.dump(shifts_data,f)
def format_tempo(s): s=int(s); return f"{s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}"
def format_totale(s):
    s=int(s); return s//86400, (s%86400)//3600, (s%3600)//60, (s//86400)//30, ((s//86400)//30)//12
in_shift={}
def embed_shift(uid):
    s=in_shift[uid]; ping=f"<@{uid}>"
    if s["in_pausa"]:
        el=s["pausa_inizio"]-s["inizio"]-s["totale_pausa"]
        e=discord.Embed(title="⏸️ STAFF IN PAUSA - EMILIA RP", color=0xFFAA00)
        e.add_field(name="👮 Staff", value=f"{ping} è in pausa", inline=False); e.add_field(name="⏱️ Tempo", value=f"**{format_tempo(el)}**", inline=False); e.add_field(name="📝 Nota", value="Timer fermo. Torna presto!", inline=False); e.add_field(name="📅 Data", value=datetime.now().strftime("%d/%m/%Y"), inline=False)
    else:
        el=time.time()-s["inizio"]-s["totale_pausa"]
        e=discord.Embed(title="🟢 STAFF IN SERVIZIO - EMILIA RP", color=0x00FF00)
        e.add_field(name="👮 Staff", value=f"{ping} è in servizio", inline=False); e.add_field(name="⏱️ Tempo", value=f"# **{format_tempo(el)}**", inline=False); e.add_field(name="📝 Nota", value="Se hai bisogno di aiuto, contattalo!", inline=False); e.add_field(name="📅 Data", value=datetime.now().strftime("%d/%m/%Y"), inline=False)
    return e
class PausaView(discord.ui.View):
    def __init__(self, owner): super().__init__(timeout=None); self.owner_id=owner
    @discord.ui.button(label="▶️ RITORNA IN SERVIZIO", style=discord.ButtonStyle.green, custom_id="shift_ritorna")
    async def ritorna(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id!=self.owner_id: return await interaction.response.send_message("❌ Solo chi ha avviato!", ephemeral=True)
        s=in_shift.get(self.owner_id)
        if not s: return
        s["totale_pausa"]+=time.time()-s["pausa_inizio"]; s["in_pausa"]=False
        await interaction.response.defer(); await s["message"].edit(embed=embed_shift(self.owner_id), view=ShiftView(self.owner_id))
class ShiftView(discord.ui.View):
    def __init__(self, owner): super().__init__(timeout=None); self.owner_id=owner
    @discord.ui.button(label="⏸️ PAUSA", style=discord.ButtonStyle.blurple, custom_id="shift_pausa")
    async def pausa(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id!=self.owner_id: return await interaction.response.send_message("❌ Solo chi ha avviato!", ephemeral=True)
        s=in_shift.get(self.owner_id)
        if not s: return
        s["in_pausa"]=True; s["pausa_inizio"]=time.time()
        await interaction.response.defer(); await s["message"].edit(embed=embed_shift(self.owner_id), view=PausaView(self.owner_id))
    @discord.ui.button(label="⏹️ SPEGNI SERVIZIO", style=discord.ButtonStyle.red, custom_id="shift_spegni")
    async def spegni(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id!=self.owner_id: return await interaction.response.send_message("❌ Solo chi ha avviato!", ephemeral=True)
        s=in_shift.pop(self.owner_id,None)
        if not s: return
        if s["in_pausa"]: s["totale_pausa"]+=time.time()-s["pausa_inizio"]
        durata=time.time()-s["inizio"]-s["totale_pausa"]; uid=str(self.owner_id)
        if uid not in shifts_data: shifts_data[uid]={"totale_secondi":0,"shifts":[]}
        shifts_data[uid]["totale_secondi"]+=durata; shifts_data[uid]["shifts"].append({"data":datetime.now().strftime("%d/%m/%Y %H:%M"),"durata":int(durata)}); salva_shifts()
        e=discord.Embed(title="⏹️ SHIFT FINITO - EMILIA RP", color=0xFF0000)
        e.add_field(name="👮 Staff", value=f"<@{self.owner_id}> ha finito", inline=False); e.add_field(name="⏱️ Questo shift", value=f"**{format_tempo(durata)}**", inline=False); e.add_field(name="📅 Data", value=datetime.now().strftime("%d/%m/%Y"), inline=False)
        await interaction.response.defer(); await s["message"].edit(embed=e, view=None)
class MenuShiftView(discord.ui.View):
    def __init__(self): super().__init__(timeout=180)
    @discord.ui.button(label="👁️ VISUALIZZA LE TUE ORE", style=discord.ButtonStyle.grey, custom_id="shift_ore")
    async def visualizza(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not can_use_app(interaction): return await interaction.response.send_message("❌ Non hai il permesso di utilizzare le app!", ephemeral=True)
        uid=str(interaction.user.id); tot=shifts_data.get(uid,{}).get("totale_secondi",0); g,o,m,me,a=format_totale(tot)
        e=discord.Embed(title="📊 LE TUE ORE - EMILIA RP", color=0x0099FF)
        e.add_field(name="👮 Staff", value=f"<@{interaction.user.id}>", inline=False); e.add_field(name="⏱️ TOTALE", value=f"# **{int(tot//3600)} ore {int((tot%3600)//60)} min {int(tot%60)} sec**", inline=False); e.add_field(name="📅 Giorni / Mesi / Anni", value=f"{g} giorni | {me} mesi | {a} anni", inline=False); e.add_field(name="Shift fatti", value=f"**{len(shifts_data.get(uid,{}).get('shifts',[]))}**", inline=False)
        await interaction.response.send_message(embed=e, ephemeral=True)
    @discord.ui.button(label="▶️ AVVIA SHIFT", style=discord.ButtonStyle.green, custom_id="shift_avvia")
    async def avvia(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not can_use_app(interaction): return await interaction.response.send_message("❌ Non hai il permesso di utilizzare le app!", ephemeral=True)
        if interaction.user.id in in_shift: return await interaction.response.send_message("⚠️ Hai già uno shift!", ephemeral=True)
        await interaction.response.defer()
        cfg=get_cfg(interaction.guild.id,"shift")
        log_ch=bot.get_channel(cfg["log"]) if cfg.get("log") else interaction.channel
        in_shift[interaction.user.id]={"inizio":time.time(),"pausa_inizio":0,"totale_pausa":0,"in_pausa":False,"message":None}
        msg=await log_ch.send(embed=embed_shift(interaction.user.id), view=ShiftView(interaction.user.id))
        in_shift[interaction.user.id]["message"]=msg
        await interaction.followup.send(f"✅ Shift avviato! Log in {log_ch.mention}!", ephemeral=True)
@tasks.loop(seconds=5)
async def update_shift_loop():
    for uid,s in list(in_shift.items()):
        if s["in_pausa"] or not s.get("message"): continue
        try: await s["message"].edit(embed=embed_shift(uid), view=ShiftView(uid))
        except: pass
@bot.tree.command(name="pannello_shift", description="Shift: LOG=Shift attivi, PANNELLO=Menu Shift")
async def pannello_shift(interaction: discord.Interaction, log: discord.abc.GuildChannel, pannello_canale: discord.abc.GuildChannel):
    if not can_use_app(interaction): return await interaction.response.send_message("❌ Solo chi ha Amministratore o Utilizza App!", ephemeral=True)
    set_cfg(interaction.guild.id,"shift",log.id,pannello_canale.id)
    e=discord.Embed(title="👮 SHIFT STAFF - EMILIA RP", color=0x0099FF); e.add_field(name="Cosa vuoi fare?", value="👁️ Visualizza le tue ore\n▶️ Avvia shift", inline=False)
    await pannello_canale.send(embed=e, view=MenuShiftView())
    await interaction.response.send_message(f"✅ SHIFT\n📝 LOG -> {log.mention}\n👮 PANNELLO -> {pannello_canale.mention}", ephemeral=True)
@bot.tree.command(name="shift", description="Shift Staff Emilia RP - menu veloce")
async def shift_cmd(interaction: discord.Interaction):
    if not can_use_app(interaction): return await interaction.response.send_message("❌ Solo chi ha Amministratore o Utilizza App!", ephemeral=True)
    e=discord.Embed(title="👮 SHIFT STAFF - EMILIA RP", color=0x0099FF); e.add_field(name="Cosa vuoi fare?", value="👁️ Visualizza le tue ore\n▶️ Avvia shift", inline=False)
    await interaction.response.send_message(embed=e, view=MenuShiftView(), ephemeral=True)

# ============================================================
# 5/6 - LIVE - SOLO ADMIN
# ============================================================
PLACE_ID=7711635737
try:
    with open("linked.json") as f: linked=json.load(f); linked={int(k):v for k,v in linked.items()}
except: linked={}
def save_linked():
    with open("linked.json","w") as f: json.dump({str(k):v for k,v in linked.items()}, f)
live_message=None; live_proprietario=""; live_codice=""
async def get_roblox_id(username):
    async with aiohttp.ClientSession() as session:
        async with session.post("https://users.roblox.com/v1/usernames/users", json={"usernames":[username],"excludeBannedUsers":True}) as r:
            d=await r.json()
            if d.get("data"): return d["data"][0]["id"], d["data"][0]["name"]
    return None, None
async def check_presenze():
    if not linked: return [],0,[]
    ids=[v["roblox_id"] for v in linked.values()]
    async with aiohttp.ClientSession() as session:
        async with session.post("https://presence.roblox.com/v1/presence/users", json={"userIds":ids}) as r:
            d=await r.json(); dentro=[]; debug=[]
            for p in d.get("userPresences",[]):
                nome=next((v["roblox_name"] for v in linked.values() if v["roblox_id"]==p["userId"]), "?")
                last=(p.get("lastLocation") or "").lower(); place=p.get("placeId"); ptype=p.get("userPresenceType")
                debug.append(f"{nome}: tipo={ptype} place={place} dove={p.get('lastLocation')}")
                if ptype==2 and (place==PLACE_ID or "emergency hamburg" in last or "hamburg" in last or p.get("rootPlaceId")==PLACE_ID): dentro.append(nome)
            return dentro,len(dentro),debug
@tasks.loop(seconds=30)
async def live_loop():
    global live_message
    if not live_message: return
    try:
        dentro,count,debug=await check_presenze()
        e=discord.Embed(title="🚨 LIVE - SERVER PRIVATO EMERGENCY HAMBURG V3", color=0x00FF00 if count>0 else 0xFF0000)
        e.add_field(name="👑 Proprietario", value=live_proprietario or "?", inline=False); e.add_field(name="🔑 Codice", value=f"`{live_codice}`" if live_codice else "?", inline=False); e.add_field(name="👥 MEMBRI DENTRO ORA", value=f"# **{count}**", inline=False); e.add_field(name="Chi c'è dentro:", value="\n".join([f"🟢 {n}" for n in dentro]) if dentro else "🔴 Nessuno dentro", inline=False); e.set_footer(text="🔴 LIVE - Aggiorna ogni 30 sec | Se resta 0 fai /check")
        await live_message.edit(embed=e)
        await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name=f"🚨 Privato V3: {count} dentro"))
    except Exception as ex: print("Errore live:", ex)
@bot.tree.command(name="link", description="Collega il tuo Roblox - fallo 1 volta!")
async def link_cmd(interaction: discord.Interaction, nome_roblox: str):
    await interaction.response.defer(ephemeral=True); rid,rname=await get_roblox_id(nome_roblox)
    if not rid: return await interaction.followup.send(f"❌ Non trovo `{nome_roblox}`!", ephemeral=True)
    linked[interaction.user.id]={"roblox_id":rid,"roblox_name":rname}; save_linked()
    await interaction.followup.send(f"✅ Collegato! {interaction.user.display_name} = **{rname}**", ephemeral=True)
@bot.tree.command(name="check", description="DEBUG: cosa vede Roblox di te?")
async def check_cmd(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    if interaction.user.id not in linked: return await interaction.followup.send("❌ Prima fai `/link <nome>`!", ephemeral=True)
    dentro,count,debug=await check_presenze()
    e=discord.Embed(title="🔍 CHECK - Cosa vede Roblox di te", color=0xFFAA00)
    e.add_field(name="Sei collegato come", value=linked[interaction.user.id]["roblox_name"], inline=False); e.add_field(name="Roblox dice:", value="\n".join(debug) if debug else "Nessun dato", inline=False); e.add_field(name="Risultato", value=f"Conta come dentro: **{count}**", inline=False)
    await interaction.followup.send(embed=e, ephemeral=True)
@bot.tree.command(name="pannello_live", description="Live: LOG=Dove esce Live, PANNELLO=Dove si fa /live")
async def pannello_live(interaction: discord.Interaction, log: discord.abc.GuildChannel, pannello_canale: discord.abc.GuildChannel):
    if not is_admin(interaction): return await interaction.response.send_message("❌ Solo chi ha Amministratore può usare LIVE!", ephemeral=True)
    set_cfg(interaction.guild.id,"live",log.id,pannello_canale.id)
    e=discord.Embed(title="🚨 LIVE - EMILIA RP", description="Fai `/live <proprietario> <codice>` per avviare!\nTutti fanno `/link <nome Roblox>` prima!", color=0xFF0000)
    await pannello_canale.send(embed=e)
    await interaction.response.send_message(f"✅ LIVE\n📝 LOG -> {log.mention}\n🚨 PANNELLO -> {pannello_canale.mention}", ephemeral=True)
@bot.tree.command(name="live", description="Avvia LIVE automatico")
async def live_cmd(interaction: discord.Interaction, proprietario: str, codice: str):
    if not is_admin(interaction): return await interaction.response.send_message("❌ Solo chi ha Amministratore può avviare il LIVE!", ephemeral=True)
    global live_message, live_proprietario, live_codice
    await interaction.response.defer()
    cfg=get_cfg(interaction.guild.id,"live")
    dest=bot.get_channel(cfg["log"]) if cfg.get("log") else interaction.channel
    live_proprietario=proprietario; live_codice=codice.strip().lower()
    e=discord.Embed(title="🚨 LIVE - SERVER PRIVATO EH V3", color=0xFF0000)
    e.add_field(name="👑 Proprietario", value=proprietario, inline=False); e.add_field(name="🔑 Codice", value=f"`{live_codice}`", inline=False); e.add_field(name="👥 MEMBRI DENTRO ORA", value="# **0**", inline=False); e.set_footer(text="🔴 LIVE - Aggiorna ogni 30 sec")
    live_message=await dest.send(embed=e)
    await interaction.followup.send(f"🔴 **LIVE AVVIATO in {dest.mention}!**\n1. Tutti fanno `/link <nome>`\n2. Entrano in game\n3. Dopo 30 sec il numero sale!", ephemeral=True)

# ============================================================
# 6/6 - STATUS - SOLO ADMIN + PING 2 RUOLI + FINE
# ============================================================
CODICE_SERVER="sc1i0prx"; STAFF_USER_ID=1543324063987015765
GIF_ONLINE="https://cdn.discordapp.com/attachments/1577795621241233521/1578330285223714846/3dgifmaker36952.gif?ex=6b224e9f&is=6b20fd1f&hm=03064284b2142cb5f2dffd987f5d591bb7088a13045cfa0941006d3319fa5ef1&"
GIF_OFFLINE="https://cdn.discordapp.com/attachments/1577795621241233521/1578330268249362543/3dgifmaker04266.gif?ex=6b224e9b&is=6b20fd1b&hm=79663c8190e80ef6fa0fd868b4f3af2cc648edd431918c616fb6527f830ec576&"
PING_STATUS = "<@&1577039213906497588> <@&1577039204880359606>"
class StatusView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)
    @discord.ui.button(label="Codice?", style=discord.ButtonStyle.success, custom_id="btn_codice_emilia")
    async def codice(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await interaction.user.send(f"🔑 **Ecco il tuo codice Emilia RP:**\n`{CODICE_SERVER}`")
            await interaction.response.send_message("✅ Controlla i tuoi DM!", ephemeral=True)
        except discord.Forbidden: await interaction.response.send_message("❌ Apri i DM e riprova!", ephemeral=True)
    @discord.ui.button(label="Richiedi Staff", style=discord.ButtonStyle.danger, custom_id="btn_staff_emilia")
    async def staff_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            owner=await bot.fetch_user(STAFF_USER_ID)
            await owner.send(f"🚨 **RICHIESTA STAFF - Emilia RP**\nUtente: {interaction.user.mention} (`{interaction.user.id}`)\nNome: {interaction.user.name}\nCanale: #{interaction.channel.name}\nServer: {interaction.guild.name if interaction.guild else 'DM'}")
            await interaction.response.send_message("✅ Ho mandato un DM allo staff!", ephemeral=True)
        except: await interaction.response.send_message("❌ Non riesco a contattare lo staff.", ephemeral=True)
@bot.tree.command(name="pannello_status", description="Status: LOG=Online/Offline, PANNELLO=Codice")
async def pannello_status(interaction: discord.Interaction, log: discord.abc.GuildChannel, pannello_canale: discord.abc.GuildChannel):
    if not is_admin(interaction): return await interaction.response.send_message("❌ Solo chi ha Amministratore può usare STATUS!", ephemeral=True)
    set_cfg(interaction.guild.id,"status",log.id,pannello_canale.id)
    await interaction.response.send_message(f"✅ STATUS\n📝 LOG -> {log.mention}\n🟢 PANNELLO -> {pannello_canale.mention}\nOra fai /status on o off!", ephemeral=True)
@bot.tree.command(name="status", description="Apri o chiudi il server Emilia RP")
@app_commands.describe(status="Scegli on per aprire, off per chiudere")
@app_commands.choices(status=[app_commands.Choice(name="on", value="on"), app_commands.Choice(name="off", value="off")])
async def status_cmd(interaction: discord.Interaction, status: app_commands.Choice[str]):
    if not is_admin(interaction): return await interaction.response.send_message("❌ Solo chi ha Amministratore può usare /status!", ephemeral=True)
    cfg=get_cfg(interaction.guild.id,"status")
    dest=bot.get_channel(cfg["log"]) if cfg.get("log") else interaction.channel
    if status.value=="on":
        e=discord.Embed(title="Emilia RP - Sessione Online", description="Il server è ora online!\n\nSe non sai come collegarti, utilizza il ticket per avere un'assistenza immediata oppure clicca entra nel server.\n\nBuon divertimento e buon Roleplay!", color=discord.Color.green()); e.set_image(url=GIF_ONLINE)
        await dest.send(content=PING_STATUS, embed=e, view=StatusView())
        await interaction.response.send_message(f"✅ Online mandato in {dest.mention} con ping!", ephemeral=True)
    else:
        e=discord.Embed(title="Emilia RP - Sessione Chiusa", description="Il server è ora offline.\n\nGrazie a tutti per aver giocato con noi!\nCi vediamo alla prossima sessione.\n\nBuona serata e buon Roleplay!", color=discord.Color.red()); e.set_image(url=GIF_OFFLINE)
        await dest.send(content=PING_STATUS, embed=e)
        await interaction.response.send_message(f"✅ Offline mandato in {dest.mention} con ping!", ephemeral=True)

# =====================
# CHECK ATTIVITA - NUOVO
# =====================
@bot.tree.command(name="check_attivita", description="Manda il controllo attività staff Emilia RP")
async def check_attivita(interaction: discord.Interaction):
    if not is_admin(interaction): return await interaction.response.send_message("Non puoi usare questo comando!", ephemeral=True)

    messaggio = (
        "# <:check:1552745269651701862> ✅***CONTROLLO ATTIVITA*** <:check:1552745269651701862>\n\n"
        "**__Buongiorno a Tutti Staff di Emilia RP__**\n\n\n"
        "***__Vi Devo dire che si fara la check cioe IL controllo attivita per vedere se in questi giorni sei attivo oppure no__***\n\n"
        "> ***Reagire ✅ \n"
        "> se sei online in questi giorni,\n"
        "> Reagire ❌ per essere offline in\n"
        "> questi giorni, Reagire 🇫 Se sei in ferie in questi giorni***\n\n"
        "***__Entro tra 24 ore (~~ 1 ora ~~)se siete scuola non preoccupatevi__***\n\n"
        "-# Controllo attivita per tutti staff di Emilia Rp\n\n"
        "**Ping**: <@&1577039179479523340>\n\n"
        "-# obbligatorio chi non reagisce rimonuzione dallo staff"
    )

    await interaction.response.send_message("Check attività mandato! ✅", ephemeral=True)
    msg = await interaction.channel.send(messaggio)
    await msg.add_reaction("✅")
    await msg.add_reaction("❌")
    await msg.add_reaction("🇫")

# =====================
# PEX + DEPEX
# =====================

# --- PEX ---
@bot.tree.command(name="pex", description="Fai un pex a uno staffer")
@app_commands.describe(utente="Chi vuoi pexxare?", vecchio_ruolo="Ruolo vecchio da togliere", nuovo_ruolo="Ruolo nuovo da mettere", motivo="Motivo del pex")
async def pex(interaction: discord.Interaction, utente: discord.Member, vecchio_ruolo: discord.Role, nuovo_ruolo: discord.Role, motivo: str):
    if not is_admin(interaction): return await interaction.response.send_message("Non puoi usare questo comando!", ephemeral=True)
    try:
        if vecchio_ruolo in utente.roles:
            await utente.remove_roles(vecchio_ruolo, reason=f"Pex da {interaction.user} - {motivo}")
        await utente.add_roles(nuovo_ruolo, reason=f"Pex da {interaction.user} - {motivo}")
    except discord.Forbidden:
        return await interaction.response.send_message("Non ho i permessi! Metti il mio ruolo più in alto dei ruoli staff.", ephemeral=True)

    messaggio = (
        "# ✅ ***PEX*** ✅\n\n"
        "**Salve a tutti staff**\n\n"
        f"*Si e fatto pex a {utente.mention} da {interaction.user.mention}*\n\n"
        f"• **Vecchio RUOLO:** {vecchio_ruolo.mention}\n"
        f"• **NUOVO RUOLO:** {nuovo_ruolo.mention}\n"
        f"• **Motivo:** {motivo}\n"
        f"• **Firma:** {interaction.user.mention}\n\n"
        "*Grazie per la vostra collaborazione*\n"
        "***Reagite ✅ se avete letto***"
    )
    await interaction.response.send_message("Pex fatto! ✅", ephemeral=True)
    msg = await interaction.channel.send(messaggio)
    await msg.add_reaction("✅")

# --- DEPEX ---
@bot.tree.command(name="depex", description="Fai un depex a uno staffer")
@app_commands.describe(utente="Chi vuoi depexxare?", vecchio_ruolo="Ruolo da togliere", nuovo_ruolo="Ruolo da mettere", motivo="Motivo del depex")
async def depex(interaction: discord.Interaction, utente: discord.Member, vecchio_ruolo: discord.Role, nuovo_ruolo: discord.Role, motivo: str):
    if not is_admin(interaction): return await interaction.response.send_message("Non puoi usare questo comando!", ephemeral=True)
    try:
        if vecchio_ruolo in utente.roles:
            await utente.remove_roles(vecchio_ruolo, reason=f"Depex da {interaction.user} - {motivo}")
        await utente.add_roles(nuovo_ruolo, reason=f"Depex da {interaction.user} - {motivo}")
    except discord.Forbidden:
        return await interaction.response.send_message("Non ho i permessi! Metti il mio ruolo più in alto dei ruoli staff.", ephemeral=True)

    messaggio = (
        "# ❌ ***DEPEX*** ❌\n\n"
        "**Salve a tutti staff**\n\n"
        f"*Si e fatto depex a {utente.mention} da {interaction.user.mention}*\n\n"
        f"• **Vecchio RUOLO:** {vecchio_ruolo.mention}\n"
        f"• **NUOVO RUOLO:** {nuovo_ruolo.mention}\n"
        f"• **Motivo:** {motivo}\n"
        f"• **Firma:** {interaction.user.mention}\n\n"
        "*Grazie per la vostra collaborazione*\n"
        "***Reagite ✅ se avete letto***"
    )
    await interaction.response.send_message("Depex fatto! ✅", ephemeral=True)
    msg = await interaction.channel.send(messaggio)
    await msg.add_reaction("✅")

# =====================
# WARN STAFF
# =====================
@bot.tree.command(name="warn_staff", description="Dai un warn a uno staffer (max 3)")
@app_commands.describe(
    utente="Chi vuoi warnare?",
    motivo="Motivo del warn",
    numero="Numero warn: 1, 2 o 3"
)
@app_commands.choices(numero=[
    app_commands.Choice(name="Warn 1", value=1),
    app_commands.Choice(name="Warn 2", value=2),
    app_commands.Choice(name="Warn 3", value=3),
])
async def warn_staff(interaction: discord.Interaction, utente: discord.Member, motivo: str, numero: int):
    if not is_admin(interaction): return await interaction.response.send_message("Non puoi usare questo comando!", ephemeral=True)

    guild = interaction.guild

    # --- RUOLI WARN ---
    # Warn 1
    RUOLO_WARN1 = 1577039215257067655
    # Warn 2
    RUOLO_WARN2 = 1577039216855089325
    # Warn 3
    RUOLO_WARN3 = 1577039217979031662
    # Ruolo sempre da mettere
    RUOLO_FISSO = 1577039212924895415

    # Sceglie il ruolo in base al numero
    if numero == 1:
        ruolo_warn_id = RUOLO_WARN1
        nome_warn = "Warn 1"
    elif numero == 2:
        ruolo_warn_id = RUOLO_WARN2
        nome_warn = "Warn 2"
    elif numero == 3:
        ruolo_warn_id = RUOLO_WARN3
        nome_warn = "Warn 3"
    else:
        return await interaction.response.send_message("Numero warn non valido! Max 3.", ephemeral=True)

    ruolo_warn = guild.get_role(ruolo_warn_id)
    ruolo_fisso = guild.get_role(RUOLO_FISSO)

    # Mette i ruoli al utente
    try:
        if ruolo_warn:
            await utente.add_roles(ruolo_warn, reason=f"Warn {numero} da {interaction.user} - {motivo}")
        if ruolo_fisso:
            await utente.add_roles(ruolo_fisso, reason=f"Warn {numero} da {interaction.user} - {motivo}")
    except discord.Forbidden:
        return await interaction.response.send_message("Non ho i permessi! Metti il mio ruolo più in alto dei ruoli warn.", ephemeral=True)

    # --- EMBED LUNGO EMILIA RP ---
    embed = discord.Embed(
        title="⚠️ ***WARN STAFF - EMILIA RP*** ⚠️",
        description="**Salve a tutti staff di Emilia RP**\n\n*Si è fatto un warn a uno staffer. Leggere attentamente.*",
        color=0xFF0000
    )
    embed.add_field(name="• **Utente Warnato:**", value=f"{utente.mention}", inline=False)
    embed.add_field(name="• **Warn Numero:**", value=f"**{nome_warn}**", inline=False)
    embed.add_field(name="• **Ruolo Warn:**", value=f"{ruolo_warn.mention if ruolo_warn else 'Non trovato'}", inline=False)
    embed.add_field(name="• **Motivo:**", value=f"***{motivo}***", inline=False)
    embed.add_field(name="• **Firma:**", value=f"{interaction.user.mention}", inline=False)
    embed.add_field(name="• **Regola:**", value="*Max 3 warn. Al 3° warn si valuta la rimozione dallo staff.*", inline=False)
    embed.set_footer(text="Emilia RP • Staff - Grazie per la vostra collaborazione • Reagite ✅ se avete letto")
    if utente.avatar:
        embed.set_thumbnail(url=utente.avatar.url)

    await interaction.response.send_message("Warn dato! ✅", ephemeral=True)
    msg = await interaction.channel.send(embed=embed)
    await msg.add_reaction("✅")

# ============================================================
# READY - FINE
# ============================================================
@bot.event
async def on_ready():
    print(f"Bot online: {bot.user} - TUTTI E 6!")
    bot.add_view(BanWarnView()); bot.add_view(PannelloNataleView()); bot.add_view(CalendarioView()); bot.add_view(ShopView()); bot.add_view(PanelAppealView()); bot.add_view(StatusView())
    try:
        s=await bot.tree.sync(); print(f"Sync {len(s)} comandi")
    except Exception as ex: print(ex)
    if not update_shift_loop.is_running(): update_shift_loop.start()
    if not live_loop.is_running(): live_loop.start()

class Acd(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="acd")
    @commands.has_permissions(administrator=True)
    async def acd(self, ctx):
        if ctx.author.id != ctx.guild.owner_id:
            await ctx.send("❌ Solo il proprietario puo' usare questo comando!")
            return

        await ctx.send("⚠️ **PULIZIA IN CORSO... Cancello tutto tra 3 secondi**")
        await asyncio.sleep(3)

        guild = ctx.guild

        for channel in list(guild.channels):
            try:
                await channel.delete(reason="Anti-Raid Clean - .acd")
                print(f"Cancellato: {channel.name}")
            except Exception as e:
                print(f"Non riesco a cancellare {channel.name}: {e}")

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(send_messages=True, view_channel=True),
            guild.me: discord.PermissionOverwrite(send_messages=True, view_channel=True, manage_channels=True)
        }

        categoria = await guild.create_category("💬 CHAT", overwrites=overwrites)
        nuovo = await guild.create_text_channel("chat-generale", category=categoria, overwrites=overwrites)
        
        await nuovo.send("✅ **Server pulito!**\n👋 Raid bloccato!\nUnico canale rimasto: **#chat-generale**")
        print("Pulizia finita!")

    @acd.error
    async def acd_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ Devi essere Admin per usare .acd")

async def setup(bot):
    await bot.add_cog(Acd(bot))

bot.run(TOKEN)
