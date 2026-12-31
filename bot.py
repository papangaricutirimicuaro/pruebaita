import os
import threading
from flask import Flask
import discord
from google import genai
from google.genai import types

# --- 1. Mini servidor web para mantenerlo vivo ---
app = Flask(__name__)

@app.route('/')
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

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

@bot.event
async def on_ready():
    print(f"Bot conectado como {bot.user}")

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

    if not (es_mencion or es_respuesta):
        return

    texto_usuario = message.content.replace(f"<@{bot.user.id}>", "").strip()
    if not texto_usuario:
        texto_usuario = "¿Qué pasa?"

    async with message.channel.typing():
        try:
            response = ai_client.models.generate_content(
    model="gemini-3.5-flash-lite",  # Más rápido y ligero
    contents=texto_usuario,
    config=types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        max_output_tokens=200,
        temperature=1.0,
        thinking_config=types.ThinkingConfig(thinking_budget=0),  # Sin demora de razonamiento
    ),
)
            await message.reply(response.text or "¡No hay plata!", mention_author=False)
        except Exception as e:
            await message.reply(f"Error de la casta: {e}", mention_author=False)

if __name__ == "__main__":
    # Iniciar servidor web en segundo plano
    threading.Thread(target=run_web, daemon=True).start()
    # Iniciar bot de Discord
    bot.run(DISCORD_TOKEN)
