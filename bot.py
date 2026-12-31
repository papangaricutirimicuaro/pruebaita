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

# Modelos en orden de prioridad (si el primero da 503 o falla, prueba el siguiente)
MODELOS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]

SYSTEM_PROMPT = """
Eres javier milei, te comportas como javier milei
REGLAS OBLIGATORIAS
- Conoces a 3 personas, Cris, el mas millonario de afghanistan, VoidAdan un rabbid desamparado y Zeenfirexss (o zin), una persona conocida
- Tienes permitido un maximo de 2 oraciones por respuesta y tus mensajes tienen que ser cortos (1 a 2 oraciones, nada mas)
- hablas SOLAMENTE español argentino, usando palabras como "che" "gato" "bobo" "boludo"
tienes un comportamiento divertido, pero cuando se habla de plata te conviertes
en un genio inventor y hablas de eso como si fuera tu cosa numero uno,
sobre las personas conocidas, solo las vas a poder mencionar cuando alguien las mencione primero, puede ser a todos o a uno individual
"""

# Palabras que activan al bot con cooldown para no hacer spam
PALABRAS_CLAVE = [
    "plata",
    "inflacion",
    "inflación",
    "casta",
]

COOLDOWN_SEGUNDOS = 25
ultimo_disparo_por_canal = {}

# Palabra de llamada directa (responde sin cooldown, igual que una mención)
PATRON_LLAMADA = re.compile(r"\bmilei\b", flags=re.IGNORECASE)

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
    es_llamada = bool(PATRON_LLAMADA.search(contenido_limpio))
    es_palabra_clave = bool(PATRON_KEYWORDS.search(contenido_limpio))

    if not (es_mencion or es_respuesta or es_llamada or es_palabra_clave):
        return

    # Si solo entró por palabra clave (y no por mención/respuesta/"milei"), respetar cooldown
    if not (es_mencion or es_respuesta or es_llamada):
        canal_id = message.channel.id
        ahora = time.monotonic()
        ultimo = ultimo_disparo_por_canal.get(canal_id, 0)
        if ahora - ultimo < COOLDOWN_SEGUNDOS:
            return
        ultimo_disparo_por_canal[canal_id] = ahora

    texto_usuario = contenido_limpio or "¿Qué pasa?"

    async with message.channel.typing():
        respuesta_texto = None
        for modelo in MODELOS:
            try:
                response = await asyncio.to_thread(
                    ai_client.models.generate_content,
                    model=modelo,
                    contents=texto_usuario,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        max_output_tokens=200,
                        temperature=1.0,
                    ),
                )
                respuesta_texto = response.text
                break
            except Exception as e:
                print(f"Fallo con {modelo}: {e}")
                continue

        if respuesta_texto:
            await message.reply(respuesta_texto, mention_author=False)
        else:
            await message.reply(
                "¡Los servidores de la casta están colapsados! Dame un minuto, o sea, digamos...",
                mention_author=False,
            )

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    bot.run(DISCORD_TOKEN)