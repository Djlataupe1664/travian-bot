
import os
import re
import threading
import unicodedata
import discord

from flask import Flask
from discord import app_commands
from discord.ext import commands

# --- CONFIGURATION ---
TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = 1291147657892331604

TRAVIAN_URL = "https://ts7.x1.international.travian.com/position_details.php"

# --- SERVEUR WEB POUR RENDER ---
app = Flask(__name__)

@app.route("/")
def home():
    return "KL Travian Bot is running!", 200

@app.route("/health")
def health():
    return "OK", 200

def start_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)


# --- NETTOYAGE ET EXTRACTION DES COORDONNEES ---
def extract_coordinates(text):

    # Normalisation Unicode
    text = unicodedata.normalize("NFKC", text)

    # Remplacement des différents signes moins
    text = text.translate(str.maketrans({
        "−": "-",
        "–": "-",
        "—": "-",
        "﹣": "-",
        "－": "-"
    }))

    # Suppression des caractères invisibles
    text = "".join(
        c for c in text
        if unicodedata.category(c) not in ("Cf", "Cc")
    )

    # Recherche des coordonnées avec |, / ou ,
    # Accepte les nombres de toutes longueurs
    match = re.search(
        r"(?<![\d-])[(（]?\s*(-?\d+)\s*[|/,]\s*(-?\d+)\s*[)）]?(?!\d)",
        text
    )

    if not match:
        return None

    x = int(match.group(1))
    y = int(match.group(2))

    # Limites strictes de Travian
    if -200 <= x <= 200 and -200 <= y <= 200:
        return x, y

    return None


# --- INITIALISATION DISCORD ---
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# --- CONNEXION ---
@bot.event
async def on_ready():
    print(f"🤖 Connecté en tant que {bot.user}")

    try:
        guild = discord.Object(id=GUILD_ID)
        bot.tree.copy_global_to(guild=guild)
        await bot.tree.sync(guild=guild)
        print("✅ Commandes synchronisées !")

    except Exception as e:
        print(f"⚠️ Erreur synchronisation : {e}")

# --- COMMANDE SLASH ---
@bot.tree.command(
    name="coord",
    description="Donne un lien Travian TS7 pour les coordonnées"
)
@app_commands.describe(
    coords="Coordonnées (ex: -10/25 ou -10|25)"
)
async def coord(interaction: discord.Interaction, coords: str):

    result = extract_coordinates(coords)

    if not result:
        await interaction.response.send_message(
            "⚠️ Coordonnées invalides ! Exemple : -10/25 ou -10|25",
            ephemeral=True
        )
        return

    x, y = result

    link = f"{TRAVIAN_URL}?x={x}&y={y}"

    await interaction.response.send_message(
        f"🌍 **Coordonnées :** ({x}, {y})\n"
        f"🔗 [Voir sur la carte]({link})"
    )

# --- DETECTION AUTOMATIQUE ---
@bot.event
async def on_message(message):

    if message.author.bot:
        return

    result = extract_coordinates(message.content)

    if result:
        x, y = result

        url = f"{TRAVIAN_URL}?x={x}&y={y}"

        await message.channel.send(
            f"🌍 **KL BOT :** ({x}, {y})\n"
            f"🔗 [KL BOT LINK]({url})"
        )

    await bot.process_commands(message)

# --- LANCEMENT ---
if __name__ == "__main__":

    if not TOKEN:
        raise RuntimeError(
            "DISCORD_TOKEN absent des variables Render"
        )

    print("🟢 Démarrage du serveur web...")
    threading.Thread(
        target=start_web,
        daemon=True
    ).start()

    print("🟢 Démarrage du bot Travian...")
    bot.run(TOKEN)
