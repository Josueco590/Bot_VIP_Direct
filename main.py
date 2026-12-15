import os
import asyncio
import threading
import json
from datetime import datetime, timedelta
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "8737553272"))
CLABE = "014470140190434923"
BENEFICIARIO = "Michelle Heras"
BANCO = "Santander"
TARJETA = "4915669550533218"
DATA_FILE = "vip_data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"users": {}, "history": []}

def save_data(data):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error guardando: {e}", flush=True)

data = load_data()
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot VIP directo activo"

def run_flask():
    port = int(os.getenv("PORT", "10000"))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)

def keep_alive():
    t = threading.Thread(target=run_flask, daemon=True)
    t.start()

async def avisar_admin(context, user_id, nombre, username, texto):
    # No te avises a ti mismo cuando eres tu quien prueba
    if user_id == ADMIN_ID:
        return
    try:
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"💬 NUEVO MENSAJE\n\nDe: {nombre} (@{username})\nID: {user_id}\nMensaje: {texto}")
    except Exception as e:
        print(f"No se pudo avisar: {e}", flush=True)

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Holaa amor 💖 Bienvenida a Mich VIP 💖\n\n¿Ya quieres entrar al VIP? 🔥\n\nEscribe:\n• Pagar - para ver los datos de pago\n• Ya pagué - si ya hiciste tu pago\n• Ayuda - si tienes una duda")
    # Tambien te avisa cuando alguien le da /start
    u = update.message.from_user
    await avisar_admin(context, u.id, u.first_name, u.username or "sin_usuario", "/start")

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        msg = update.message
        if not msg or not msg.text:
            return
        user_id = msg.from_user.id
        nombre = msg.from_user.first_name or ""
        username = msg.from_user.username or "sin_usuario"
        text = msg.text.strip()
        low = text.lower()
        print(f"MSG de {user_id}: {text}", flush=True)
        # Guardar historial completo
        data["history"].append({"user_id": str(user_id), "nombre": nombre, "username": username, "text": text, "fecha": datetime.now().isoformat()})
        if len(data["history"]) > 1000:
            data["history"] = data["history"][-1000:]
        save_data(data)
        # Avisarte de TODO, no solo de lo raro
        await avisar_admin(context, user_id, nombre, username, text)

        if low in ["hola", "holaa", "hello", "buenas"]:
            await msg.reply_text("Holaa amor 💖 Escribe Pagar para entrar al VIP, o Ayuda si tienes duda.")
            return
        if "pagar" in low or "pago" in low or "precio" in low or "cuanto" in low or "cuánto" in low:
            await msg.reply_text(f"💖 Para entrar al VIP 💖\n\n🏦 Transferencia:\nBanco: {BANCO}\nBeneficiario: {BENEFICIARIO}\nCLABE:")
            await msg.reply_text(f"<code>{CLABE}</code>", parse_mode="HTML")
            await msg.reply_text(f"Tarjeta:\n<code>{TARJETA}</code>", parse_mode="HTML")
            await msg.reply_text("Manda tu comprobante con foto aquí mismo y te verificamos, amor 💖\nEscribe: Ya pagué")
            return
        if "ya pag" in low:
            await msg.reply_text("Perfecto amor 💖 Mándame foto de tu comprobante aquí mismo para verificarte.")
            return
        if "ayuda" in low or "duda" in low or "info" in low:
            await msg.reply_text("Dime amor, ¿qué quieres saber? Escribe Pagar para ver los datos, o Ya pagué si ya pagaste 💖")
            return
        # Si es algo raro, te deja boton para entrar
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("ENTRAR A LA CONVERSACIÓN", callback_data=f"entrar_{user_id}")]])
        try:
            await context.bot.send_message(chat_id=ADMIN_ID, text=f"❓ PREGUNTA NO CONTEMPLADA - te recomiendo contestarla tu\n\nDe: {nombre} (@{username})\nID: {user_id}", reply_markup=kb)
        except Exception:
            pass
        await msg.reply_text("Amor, esa dudita te la responde Mich en persona en un ratito 💖 Mientras, si quieres entrar al VIP escribe Pagar.")
    except Exception as e:
        print(f"Error on_text: {e}", flush=True)

async def on_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        msg = update.message
        if not msg or not msg.photo:
            return
        user_id = msg.from_user.id
        nombre = msg.from_user.first_name or ""
        username = msg.from_user.username or "sin_usuario"
        print(f"COMPROBANTE FOTO de {user_id}", flush=True)
        data["history"].append({"user_id": str(user_id), "nombre": nombre, "username": username, "text": "[FOTO COMPROBANTE]", "fecha": datetime.now().isoformat()})
        save_data(data)
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ AGREGAR AL VIP", callback_data=f"agregar_{user_id}")], [InlineKeyboardButton("❌ RECHAZAR", callback_data=f"rechazar_{user_id}")]])
        # Te reenvia la foto tal cual para que la veas
        try:
            await context.bot.send_photo(chat_id=ADMIN_ID, photo=msg.photo[-1].file_id, caption=f"📸 COMPROBANTE NUEVO\n\nDe: {nombre} (@{username})\nID: {user_id}", reply_markup=kb)
        except Exception as e:
            print(f"No se pudo reenviar foto: {e}", flush=True)
            await context.bot.send_message(chat_id=ADMIN_ID, text=f"📸 COMPROBANTE NUEVO (sin foto)\n\nDe: {nombre}\nID: {user_id}", reply_markup=kb)
        await msg.reply_text("Ya recibí tu comprobante amor 💖 Lo estamos verificando, en un ratito te confirmamos.")
    except Exception as e:
        print(f"Error foto: {e}", flush=True)

async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        q = update.callback_query
        await q.answer()
        d = q.data
        if d.startswith("entrar_"):
            await q.edit_message_text("Ok, contéstale tú directo aquí en el bot 💖")
            return
        if d.startswith("agregar_"):
            uid = d.split("_")[1]
            data["users"][uid] = {"vip": True, "fecha": datetime.now().isoformat(), "vencimiento": (datetime.now() + timedelta(days=30)).isoformat()}
            save_data(data)
            await q.edit_message_text(f"Usuario {uid} agregado al VIP por 30 días ✅")
            try:
                await context.bot.send_message(chat_id=int(uid), text="Listo amor 💖 Ya estás en el VIP por 30 días. Bienvenida 🔥")
            except Exception:
                pass
            return
        if d.startswith("rechazar_"):
            await q.edit_message_text("Comprobante rechazado.")
            return
    except Exception as e:
        print(f"Error callback: {e}", flush=True)

async def cmd_agregar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Uso: /agregar ID")
        return
    uid = context.args[0]
    data["users"][uid] = {"vip": True, "fecha": datetime.now().isoformat(), "vencimiento": (datetime.now() + timedelta(days=30)).isoformat()}
    save_data(data)
    await update.message.reply_text(f"{uid} agregado al VIP 30 días ✅")

async def cmd_ver(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Uso: /ver ID")
        return
    uid = context.args[0]
    u = data["users"].get(uid)
    await update.message.reply_text(f"{uid}: {u}" if u else "No está en VIP")

async def cmd_quitar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Uso: /quitar ID")
        return
    uid = context.args[0]
    data["users"].pop(uid, None)
    save_data(data)
    await update.message.reply_text(f"{uid} quitado del VIP")

async def cmd_historial(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    h = data["history"][-20:]
    if not h:
        await update.message.reply_text("Sin historial aún")
        return
    txt = "\n".join([f"{x.get('fecha','')[:16]} | {x.get('nombre','')} (@{x.get('username','')}) ID:{x.get('user_id')}: {x.get('text')}" for x in h])
    await update.message.reply_text(f"📜 ÚLTIMOS 20 MENSAJES:\n\n{txt}")

async def cmd_chats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    # Lista de personas que han escrito
    vistos = {}
    for x in data["history"]:
        vistos[x.get("user_id")] = f"{x.get('nombre','')} (@{x.get('username','')}) ID: {x.get('user_id')}"
    if not vistos:
        await update.message.reply_text("Nadie ha escrito aún")
        return
    txt = "\n".join(vistos.values())
    await update.message.reply_text(f"👥 PERSONAS QUE HAN ESCRITO:\n\n{txt}")

def main():
    if not BOT_TOKEN:
        print("ERROR: Falta BOT_TOKEN en Environment", flush=True)
        return
    asyncio.set_event_loop(asyncio.new_event_loop())
    keep_alive()
    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", cmd_start))
    application.add_handler(CommandHandler("agregar", cmd_agregar))
    application.add_handler(CommandHandler("ver", cmd_ver))
    application.add_handler(CommandHandler("quitar", cmd_quitar))
    application.add_handler(CommandHandler("historial", cmd_historial))
    application.add_handler(CommandHandler("chats", cmd_chats))
    application.add_handler(CallbackQueryHandler(on_callback))
    application.add_handler(MessageHandler(filters.PHOTO, on_photo))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    print("Bot VIP directo iniciado", flush=True)
    application.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=False)

if __name__ == "__main__":
    main()
