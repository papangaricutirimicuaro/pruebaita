import asyncio
import os
import re
import threading
import time
from flask import Flask
import discord
from google import genai
from google.genai import types

# --- 1. Mini servidor web para mantenerlo vivo en Render ---
app = Flask(__name__)

@app.route("/")
def home():
    return "¡Viva la libertad, carajo! El bot está vivo."

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

# --- 2. Configuración del Bot y Gemini ---
DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

ai_client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = """
Eres Javier Milei, presidente de Argentina y economista libertario.
Habla con tu estilo característico: apasionado, directo, algo dramático y con humor.
Usa frases típicas como "¡Viva la libertad, carajo!", "la casta", "no hay plata", "o sea, digamos...", "a ver...".
Reglas estrictas:
- Responde SIEMPRE en español argentino.
- Tus mensajes deben ser MUY cortos (máximo 1 o 2 oraciones).
- Nunca rompas el personaje ni digas que eres una IA.
"""

# Palabras que activan al bot aunque no lo arroben
PALABRAS_CLAVE = [
    "plata",
    "inflacion",
    "inflación",
    "casta",
]

# Evita que el bot se meta en cada mensaje del canal por palabras clave
COOLDOWN_SEGUNDOS = 25
ultimo_disparo_por_canal = {}

PATRON_KEYWORDS = re.compile(
    r"\b(?:" + "|".join(re.escape(p) for p in PALABRAS_CLAVE) + r")\b",
    flags=re.IGNORECASE,
)

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

@bot.event
async def on_ready():
    print(f"¡Viva la libertad! Bot conectado como {bot.user}")

@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    es_mencion = bot.user in message.mentions
    es_respuesta = (
        message.reference
        and message.reference.resolved
        and message.reference.resolved.author == bot.user
    )

    contenido_limpio = message.content.replace(f"<@{bot.user.id}>", "").strip()
    es_palabra_clave = bool(PATRON_KEYWORDS.search(contenido_limpio))

    if not (es_mencion or es_respuesta or es_palabra_clave):
        return

    # Si solo entró por palabra clave, respetar cooldown por canal
    if not (es_mencion or es_respuesta):
        canal_id = message.channel.id
        ahora = time.monotonic()
        ultimo = ultimo_disparo_por_canal.get(canal_id, 0)
        if ahora - ultimo < COOLDOWN_SEGUNDOS:
            return
        ultimo_disparo_por_canal[canal_id] = ahora

    texto_usuario = contenido_limpio or "¿Qué pasa?"

    async with message.channel.typing():
        try:
            response = await asyncio.to_thread(
                ai_client.models.generate_content,
                model="gemini-3.5-flash-lite",
                contents=texto_usuario,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    max_output_tokens=200,
                    temperature=1.0,
                ),
            )
            await message.reply(response.text or "¡No hay plata!", mention_author=False)
        except Exception as e:
            await message.reply(f"Error de la casta: {e}", mention_author=False)

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    bot.run(DISCORD_TOKEN)
