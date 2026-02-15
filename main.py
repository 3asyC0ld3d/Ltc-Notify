import os
import requests
import discord
from discord import app_commands
from dotenv import load_dotenv
from datetime import datetime
from keep_alive import keep_alive

load_dotenv()
keep_alive()

# ================= BRANDING =================
BRAND_NAME = "c0ld3d ka Chartered Accountant"
BANNER_URL = "https://cdn.discordapp.com/attachments/1443631201217810599/1472263052559912971/c0ld3d.Alt.gif?ex=6991ef51&is=69909dd1&hm=26cb0e3201b2ac4a2571481fe703c18c5cf1a57ec448f697ed17f62ff18b2038&"
LOGO_URL = "https://cdn.discordapp.com/avatars/1203284309595914261/a_be57e6142b997ce5fd81b90d9273eb58.gif?size=1024"
THEME_COLOR = 0x0aff99
# ===========================================

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID"))
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))
BLOCKCYPHER_TOKEN = os.getenv("BLOCKCYPHER_TOKEN")

intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

tracked = set()
seen = set()

def get_wallet(address):
    url = f"https://api.blockcypher.com/v1/ltc/main/addrs/{address}?token={BLOCKCYPHER_TOKEN}"
    return requests.get(url, timeout=10).json()

def get_price():
    url = "https://api.coingecko.com/api/v3/simple/price?ids=litecoin&vs_currencies=usd"
    return requests.get(url, timeout=10).json()["litecoin"]["usd"]

@client.event
async def on_ready():
    print("Bot online")
    await tree.sync(guild=discord.Object(id=GUILD_ID))
    channel = client.get_channel(CHANNEL_ID)

    embed = discord.Embed(
        title=f"🟢 {BRAND_NAME}",
        description="Real-time Litecoin Monitoring Platform",
        color=THEME_COLOR
    )
    embed.set_image(url=BANNER_URL)
    embed.set_thumbnail(url=LOGO_URL)
    embed.add_field(name="Status", value="`LIVE • TRACKING ENABLED`", inline=False)
    embed.add_field(name="Commands", value="`/add` `/remove` `/list` `/balance`", inline=False)
    embed.set_footer(text="BlockCypher • CoinGecko", icon_url=LOGO_URL)

    await channel.send(embed=embed)
    client.loop.create_task(monitor_loop(channel))

@tree.command(name="add", description="Add LTC wallet", guild=discord.Object(id=GUILD_ID))
async def add(interaction: discord.Interaction, address: str):
    tracked.add(address)
    embed = discord.Embed(title="✅ Wallet Added", description=f"`{address}`", color=THEME_COLOR)
    await interaction.response.send_message(embed=embed)

@tree.command(name="remove", description="Remove LTC wallet", guild=discord.Object(id=GUILD_ID))
async def remove(interaction: discord.Interaction, address: str):
    tracked.discard(address)
    embed = discord.Embed(title="❌ Wallet Removed", description=f"`{address}`", color=0xff5555)
    await interaction.response.send_message(embed=embed)

@tree.command(name="list", description="List tracked wallets", guild=discord.Object(id=GUILD_ID))
async def list_wallets(interaction: discord.Interaction):
    if not tracked:
        await interaction.response.send_message("No wallets tracked.")
        return

    text = "\n".join(tracked)
    embed = discord.Embed(title="📋 Tracked Wallets", description=text, color=THEME_COLOR)
    await interaction.response.send_message(embed=embed)

@tree.command(name="balance", description="Portfolio overview", guild=discord.Object(id=GUILD_ID))
async def balance(interaction: discord.Interaction):
    price = get_price()
    embed = discord.Embed(title="💰 Portfolio Overview", color=THEME_COLOR)
    embed.set_thumbnail(url=LOGO_URL)

    for addr in tracked:
        data = get_wallet(addr)
        bal = data["balance"] / 1e8
        usd = bal * price
        embed.add_field(
            name=addr[:10] + "...",
            value=f"{bal:.4f} LTC\n${usd:,.2f}",
            inline=True
        )

    embed.set_footer(text=f"{BRAND_NAME} • Live Valuation", icon_url=LOGO_URL)
    await interaction.response.send_message(embed=embed)

async def monitor_loop(channel):
    while True:
        try:
            price = get_price()

            for addr in tracked:
                data = get_wallet(addr)
                balance = data["balance"] / 1e8

                for tx in data.get("txrefs", []):
                    txid = tx["tx_hash"]
                    if txid in seen:
                        continue

                    seen.add(txid)

                    amount = tx["value"] / 1e8
                    usd = amount * price
                    direction = "Received" if tx["tx_input_n"] == -1 else "Sent"
                    emoji = "⬇️" if direction == "Received" else "⬆️"

                    embed = discord.Embed(
                        title=f"{emoji} Transaction Detected",
                        color=THEME_COLOR,
                        timestamp=datetime.utcnow()
                    )
                    embed.set_thumbnail(url=LOGO_URL)
                    embed.add_field(name="Wallet", value=f"`{addr}`", inline=False)
                    embed.add_field(name="Type", value=direction, inline=True)
                    embed.add_field(name="Amount", value=f"{amount:.8f} LTC", inline=True)
                    embed.add_field(name="USD Value", value=f"${usd:,.2f}", inline=True)
                    embed.add_field(name="New Balance", value=f"{balance:.8f} LTC", inline=False)
                    embed.add_field(
                        name="Explorer",
                        value=f"[Open Transaction](https://blockchair.com/litecoin/transaction/{txid})",
                        inline=False
                    )
                    embed.set_footer(text=f"{BRAND_NAME} • On-chain Intelligence", icon_url=LOGO_URL)

                    await channel.send(embed=embed)

        except Exception as e:
            print("Error:", e)

        await discord.utils.sleep_until(
            discord.utils.utcnow() + discord.timedelta(seconds=20)
        )

client.run(TOKEN)
