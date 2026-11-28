import os
import re
import threading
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
@app_commands.describe(coords="Coordonnées au format x/y (ex: -10/25)")
async def coord(interaction: discord.Interaction, coords: str):

    match = re.fullmatch(r"\s*(-?\d+)\s*/\s*(-?\d+)\s*", coords)

    if not match:
        await interaction.response.send_message(
            "⚠️ Format invalide ! Utilise /coord coords: -10/25",
            ephemeral=True
        )
        return

    x = int(match.group(1))
    y = int(match.group(2))

    if not (-200 <= x <= 200 and -200 <= y <= 200):
        await interaction.response.send_message(
            f"⚠️ Coordonnées invalides : ({x}, {y}). Limite : -200 à 200.",
            ephemeral=True
        )
        return

    link = f"{TRAVIAN_URL}?x={x}&y={y}"

    await interaction.response.send_message(
        f"🌍 **Coordonnées :** ({x}, {y})\n"
        f"🔗 [Voir sur la carte]({link})"
    )

# --- DÉTECTION AUTOMATIQUE ---
@bot.event
async def on_message(message):

    if message.author.bot:
        return

    match = re.search(r"(-?\d{1,3})/(-?\d{1,3})", message.content)

    if match:
        x = int(match.group(1))
        y = int(match.group(2))

        if -200 <= x <= 200 and -200 <= y <= 200:

            url = f"{TRAVIAN_URL}?x={x}&y={y}"

            await message.channel.send(
                f"🌍 **KL BOT :** ({x}, {y})\n"
                f"🔗 [Vers Ingame Travian]({url})"
            )

    await bot.process_commands(message)

# --- LANCEMENT ---
if __name__ == "__main__":

    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN absent des variables Render")

    print("🟢 Démarrage du serveur web...")
    threading.Thread(target=start_web, daemon=True).start()

    print("🟢 Démarrage du bot Travian...")
    bot.run(TOKEN)
