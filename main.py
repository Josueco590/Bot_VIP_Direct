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

# Memoria simple
usuarios = {}  # user_id -> {"nombre":..., "username":..., "expira": "YYYY-MM-DD"}
historial = []  # lista de dicts
esperando_dias = set()  # admin ids esperando escribir dias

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
        await update.message.reply_text(f"No lo pude sacar del canal, pero lo borro de la lista. Error: {e}")
    nombre = usuarios.get(uid, {}).get("nombre", uid)
    if uid in usuarios:
        del usuarios[uid]
    historial.append({"fecha": datetime.now().strftime("%d/%m %H:%M"), "accion": "QUITADO", "nombre": str(nombre), "user_id": uid})
    guardar()
    await update.message.reply_text(f"❌ {nombre} quitado del VIP.")
    try:
        await context.bot.send_message(int(uid), "Tu acceso VIP terminó. Si quieres renovar, manda tu comprobante aquí.")
    except:
        pass

async def agregar_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if len(context.args) < 2:
        await update.message.reply_text("Uso: /agregar ID DIAS\nEjemplo: /agregar 8864303511 30")
        return
    uid = context.args[0]
    try:
        dias = int(context.args[1])
    except:
        await update.message.reply_text("Los días deben ser número. Ejemplo: /agregar 8864303511 30")
        return
    await agregar_usuario(context, uid, dias, update)

async def agregar_usuario(context, uid, dias, update_or_query):
    expira = (datetime.now() + timedelta(days=dias)).strftime("%Y-%m-%d")
    # Nombre guardado si ya existe, si no usa el ID
    nombre = usuarios.get(str(uid), {}).get("nombre", str(uid))
    username = usuarios.get(str(uid), {}).get("username", "")
    usuarios[str(uid)] = {"nombre": nombre, "username": username, "expira": expira}
    historial.append({"fecha": datetime.now().strftime("%d/%m %H:%M"), "accion": f"AGREGADO {dias} DIAS", "nombre": str(nombre), "user_id": str(uid)})
    guardar()
    # Crear link único
    try:
        link = await context.bot.create_chat_invite_link(GROUP_VIP_ID, member_limit=1, name=f"VIP {uid} {dias}d")
        invite = link.invite_link
    except Exception as e:
        invite = f"Error creando link: {e}\nPide al bot estar admin del canal con permiso de invitar."
    # Avisar al cliente
    try:
        await context.bot.send_message(int(uid), f"✅ ¡Listo! Ya tienes acceso VIP por {dias} días, hasta {expira}.\n\nEntra aquí (solo tú puedes usarlo, 1 sola vez):\n{invite}")
    except Exception as e:
        print(f"No pude avisar al cliente {uid}: {e}")
    # Avisar al admin
    msg = f"✅ Agregado {nombre} ({uid}) por {dias} días hasta {expira}.\nLink: {invite}"
    if hasattr(update_or_query, "message") and update_or_query.message:
        await update_or_query.message.reply_text(msg)
    else:
        await context.bot.send_message(ADMIN_ID, msg)

async def chat_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if len(context.args) < 2:
        await update.message.reply_text("Uso: /chat ID mensaje\nEjemplo: /chat 8864303511 Hola, ya te agregué")
        return
    uid = context.args[0]
    texto = " ".join(context.args[1:])
    try:
        await context.bot.send_message(int(uid), texto)
        await update.message.reply_text("Mensaje enviado.")
    except Exception as e:
        await update.message.reply_text(f"No se pudo enviar: {e}")

async def recibir_mensaje(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    msg = update.message
    # Si es el admin escribiendo días después de pulsar AGREGAR OTROS DÍAS
    if u.id == ADMIN_ID and u.id in esperando_dias and msg.text and msg.text.isdigit():
        esperando_dias.discard(u.id)
        # El último usuario pendiente está guardado en context.bot_data
        uid_pendiente = context.bot_data.get("pendiente_uid")
        if uid_pendiente:
            await agregar_usuario(context, uid_pendiente, int(msg.text), update)
            return
        else:
            await msg.reply_text("Ya no tengo usuario pendiente. Pulsa el botón de nuevo.")
            return
    # Si es el admin, no reenviar
    if u.id == ADMIN_ID:
        return
    texto = msg.text or msg.caption or ""
    # Guardar nombre para cuando lo agregues
    usuarios.setdefault(str(u.id), {"nombre": u.first_name, "username": u.username or "", "expira": "PENDIENTE"})
    # Notificar al admin SIEMPRE
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ AGREGAR 1 MES", callback_data=f"add_30_{u.id}")],
        [InlineKeyboardButton("📅 AGREGAR OTROS DÍAS", callback_data=f"add_custom_{u.id}")],
        [InlineKeyboardButton("💬 CHAT", callback_data=f"chat_{u.id}")],
    ])
    aviso = f"🔔 *NUEVO MENSAJE VIP*\n\n👤 {u.first_name}\nUsername: @{u.username}\nID: `{u.id}`\n\nMensaje: {texto}"
    try:
        if msg.photo:
            await context.bot.send_photo(ADMIN_ID, msg.photo[-1].file_id, caption=aviso, parse_mode="Markdown", reply_markup=kb)
        else:
            await context.bot.send_message(ADMIN_ID, aviso, parse_mode="Markdown", reply_markup=kb)
    except Exception as e:
        print(f"Error avisando admin: {e}")
    # Responder al cliente
    if "ya pag" in texto.lower() or msg.photo:
        await msg.reply_text("✅ Recibido. Ya le avisé a Mich, en un momento te agregan.\n\n" + texto_pago(), parse_mode="Markdown")
    else:
        await msg.reply_text("✅ Recibido, ya le avisé a Mich.\n\nSi ya pagaste, escribe *Ya pagué* y manda tu comprobante.\n\n" + texto_pago(), parse_mode="Markdown")

async def botones(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data
    if data.startswith("add_30_"):
        uid = data.replace("add_30_", "")
        await agregar_usuario(context, uid, 30, q)
    elif data.startswith("add_custom_"):
        uid = data.replace("add_custom_", "")
        context.bot_data["pendiente_uid"] = uid
        esperando_dias.add(ADMIN_ID)
        await q.message.reply_text(f"¿Cuántos días le agregas a {uid}?\nEscribe solo el número. Ejemplo: 1, 2, 3, 7, 10, 15, 30")
    elif data.startswith("chat_"):
        uid = data.replace("chat_", "")
        context.bot_data["pendiente_uid"] = uid
        await q.message.reply_text(f"Para contestarle a {uid} usa:\n/chat {uid} tu mensaje")

def main():
    cargar()
    # Flask en hilo aparte, solo para que Render vea el puerto abierto
    port = int(os.environ.get("PORT", 10000))
    threading.Thread(target=lambda: app_flask.run(host="0.0.0.0", port=port, use_reloader=False), daemon=True).start()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("id", id_cmd))
    app.add_handler(CommandHandler("ver", ver))
    app.add_handler(CommandHandler("historial", historial_cmd))
    app.add_handler(CommandHandler("quitar", quitar))
    app.add_handler(CommandHandler("agregar", agregar_cmd))
    app.add_handler(CommandHandler("chat", chat_cmd))
    app.add_handler(CallbackQueryHandler(botones))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, recibir_mensaje))
    print("Bot VIP Directo corriendo con polling...")
    app.run_polling(drop_pending_updates=False)

if __name__ == "__main__":
    main()
