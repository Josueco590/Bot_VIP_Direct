import os
import threading
import json
import asyncio
from datetime import datetime, timedelta
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = 8737553272
GROUP_VIP_ID = -1002176820843

CLABE = "014470140190434923"
BENEFICIARIO = "Michelle Heras"
BANCO = "Santander"
TARJETA = "4915669550533218"

usuarios = {}
historial = []
esperando_dias = set()

app_flask = Flask(__name__)

@app_flask.route("/")
def index():
    return "Bot VIP Directo Activo", 200

def guardar():
    try:
        with open("datos.json", "w") as f:
            json.dump({"usuarios": usuarios, "historial": historial}, f)
    except:
        pass

def cargar():
    global usuarios, historial
    try:
        with open("datos.json") as f:
            d = json.load(f)
            usuarios = d.get("usuarios", {})
            historial = d.get("historial", [])
    except:
        pass

def texto_pago():
    return (
        "💎 *ACCESO VIP*\n\n"
        "Para entrar manda tu comprobante aquí mismo.\n\n"
        "💳 *TRANSFERENCIA:*\n"
        f"CLABE: `{CLABE}`\n"
        f"Beneficiario: {BENEFICIARIO}\n"
        f"Banco: {BANCO}\n\n"
        "💳 *TARJETA:*\n"
        f"`{TARJETA}`\n\n"
        "Cuando ya pagues escribe *Ya pagué* y manda tu comprobante."
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Hola 😈 Soy el bot VIP de Mich Ivy.\n\n" + texto_pago(),
        parse_mode="Markdown"
    )

async def id_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    await update.message.reply_text(f"Tu ID es: `{u.id}`\nNombre: {u.first_name}\nUsername: @{u.username}", parse_mode="Markdown")

async def ver(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not usuarios:
        await update.message.reply_text("No hay usuarios VIP registrados.")
        return
    txt = "👥 *VIP ACTIVOS:*\n\n"
    for uid, d in usuarios.items():
        txt += f"• {d.get('nombre')} (@{d.get('username')}) - ID `{uid}` - Expira: {d.get('expira')}\n"
    await update.message.reply_text(txt, parse_mode="Markdown")

async def historial_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not historial:
        await update.message.reply_text("Historial vacío.")
        return
    txt = "📜 *HISTORIAL:*\n\n"
    for h in historial[-30:]:
        txt += f"{h.get('fecha')} - {h.get('accion')} - {h.get('nombre')} ({h.get('user_id')})\n"
    await update.message.reply_text(txt, parse_mode="Markdown")

async def quitar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Uso: /quitar ID_DEL_USUARIO\nEjemplo: /quitar 8864303511")
        return
    uid = context.args[0]
    try:
        await context.bot.ban_chat_member(GROUP_VIP_ID, int(uid))
        await context.bot.unban_chat_member(GROUP_VIP_ID, int(uid))
    except Exception as e:
        await update.message.reply_text(f"No lo pude sacar del canal, pero lo bor
