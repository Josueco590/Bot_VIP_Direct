import os
import threading
import json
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
    t = "💎 *ACCESO VIP*\n\n"
    t += "Manda tu comprobante aqui mismo.\n\n"
    t += "💳 *TRANSFERENCIA:*\n"
    t += "CLABE: `" + CLABE + "`\n"
    t += "Beneficiario: " + BENEFICIARIO + "\n"
    t += "Banco: " + BANCO + "\n\n"
    t += "💳 *TARJETA:*\n"
    t += "`" + TARJETA + "`\n\n"
    t += "Cuando ya pagues escribe *Ya pague*"
    t += " y manda tu comprobante."
    return t

async def revisar_vencidos(context):
    hoy = datetime.now().strftime("%Y-%m-%d")
    vencidos = []
    for uid, d in list(usuarios.items()):
        expira = str(d.get("expira", ""))
        if expira == "PENDIENTE" or expira == "":
            continue
        if expira <= hoy:
            vencidos.append(uid)
    for uid in vencidos:
        nombre = usuarios.get(uid, {}).get("nombre", uid)
        try:
            await context.bot.ban_chat_member(GROUP_VIP_ID, int(uid))
            await context.bot.unban_chat_member(GROUP_VIP_ID, int(uid))
        except:
            pass
        if uid in usuarios:
            del usuarios[uid]
        historial.append({
            "fecha": datetime.now().strftime("%d/%m %H:%M"),
            "accion": "VENCIDO AUTO",
            "nombre": str(nombre),
            "user_id": uid
        })
        guardar()
        try:
            await context.bot.send_message(ADMIN_ID, "Se acabo su VIP y lo saque solo: " + str(nombre) + " ID " + str(uid))
        except:
            pass
        try:
            await context.bot.send_message(int(uid), "Tu acceso VIP termino. Si quieres renovar, manda tu comprobante aqui.")
        except:
            pass

async def start(update, context):
    await update.message.reply_text(
        "Hola, soy el bot VIP de Mich Ivy.\n\n" + texto_pago(),
        parse_mode="Markdown"
    )

async def id_cmd(update, context):
    u = update.effective_user
    txt = "Tu ID es: `" + str(u.id) + "`\n"
    txt += "Nombre: " + str(u.first_name) + "\n"
    txt += "Username: @" + str(u.username)
    await update.message.reply_text(txt, parse_mode="Markdown")

async def ver(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    if not usuarios:
        await update.message.reply_text("No hay usuarios VIP.")
        return
    txt = "VIP ACTIVOS:\n\n"
    for uid, d in usuarios.items():
        txt += str(d.get("nombre")) + " @"
        txt += str(d.get("username"))
        txt += " ID " + str(uid)
        txt += " Expira: " + str(d.get("expira")) + "\n"
    await update.message.reply_text(txt)

async def historial_cmd(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    if not historial:
        await update.message.reply_text("Historial vacio.")
        return
    txt = "HISTORIAL:\n\n"
    for h in historial[-30:]:
        txt += str(h.get("fecha")) + " "
        txt += str(h.get("accion")) + " "
        txt += str(h.get("nombre")) + "\n"
    await update.message.reply_text(txt)

async def quitar(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Uso: /quitar ID")
        return
    uid = context.args[0]
    try:
        await context.bot.ban_chat_member(GROUP_VIP_ID, int(uid))
        await context.bot.unban_chat_member(GROUP_VIP_ID, int(uid))
    except:
        await update.message.reply_text("No lo pude sacar del canal.")
    nombre = usuarios.get(uid, {}).get("nombre", uid)
    if uid in usuarios:
        del usuarios[uid]
    historial.append({
        "fecha": datetime.now().strftime("%d/%m %H:%M"),
        "accion": "QUITADO",
        "nombre": str(nombre),
        "user_id": uid
    })
    guardar()
    await update.message.reply_text("Quitado: " + str(nombre))
    try:
        await context.bot.send_message(int(uid), "Tu acceso VIP termino.")
    except:
        pass

async def agregar_cmd(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    if len(context.args) < 2:
        await update.message.reply_text("Uso: /agregar ID DIAS")
        return
    uid = context.args[0]
    try:
        dias = int(context.args[1])
    except:
        await update.message.reply_text("Los dias deben ser numero.")
        return
    await agregar_usuario(context, uid, dias, update)

async def agregar_usuario(context, uid, dias, update_or_query):
    expira = (datetime.now() + timedelta(days=dias)).strftime("%Y-%m-%d")
    nombre = usuarios.get(str(uid), {}).get("nombre", str(uid))
    username = usuarios.get(str(uid), {}).get("username", "")
    usuarios[str(uid)] = {"nombre": nombre, "username": username, "expira": expira}
    historial.append({
        "fecha": datetime.now().strftime("%d/%m %H:%M"),
        "accion": "AGREGADO " + str(dias) + " DIAS",
        "nombre": str(nombre),
        "user_id": str(uid)
    })
    guardar()
    try:
        link = await context.bot.create_chat_invite_link(
            GROUP_VIP_ID, member_limit=1, name="VIP " + str(uid)
        )
        invite = link.invite_link
    except:
        invite = "Error creando link. Revisa que el bot sea admin."
    try:
        msg = "Listo. Ya tienes VIP por " + str(dias)
        msg += " dias, hasta " + expira + ".\n\n"
        msg += "Entra aqui:\n" + invite
        await context.bot.send_message(int(uid), msg)
    except:
        pass
    msg2 = "Agregado " + str(nombre) + " por " + str(dias)
    msg2 += " dias hasta " + expira + ".\nLink: " + invite
    if hasattr(update_or_query, "message") and update_or_query.message:
        await update_or_query.message.reply_text(msg2)
    else:
        await context.bot.send_message(ADMIN_ID, msg2)

async def chat_cmd(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    if len(context.args) < 2:
        await update.message.reply_text("Uso: /chat ID mensaje")
        return
    uid = context.args[0]
    texto = " ".join(context.args[1:])
    try:
        await context.bot.send_message(int(uid), texto)
        await update.message.reply_text("Mensaje enviado.")
    except:
        await update.message.reply_text("No se pudo enviar.")

async def recibir_mensaje(update, context):
    u = update.effective_user
    msg = update.message
    if u.id == ADMIN_ID and u.id in esperando_dias:
        if msg.text and msg.text.isdigit():
            esperando_dias.discard(u.id)
            uid_p = context.bot_data.get("pendiente_uid")
            if uid_p:
                await agregar_usuario(context, uid_p, int(msg.text), update)
                return
            await msg.reply_text("Sin usuario pendiente.")
            return
    if u.id == ADMIN_ID:
        return
    texto = msg.text or msg.caption or ""
    usuarios.setdefault(str(u.id), {
        "nombre": u.first_name,
        "username": u.username or "",
        "expira": "PENDIENTE"
    })
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("AGREGAR 1 MES", callback_data="add_30_" + str(u.id))],
        [InlineKeyboardButton("AGREGAR OTROS DIAS", callback_data="add_custom_" + str(u.id))],
        [InlineKeyboardButton("CHAT", callback_data="chat_" + str(u.id))],
    ])
    aviso = "NUEVO MENSAJE VIP\n\n"
    aviso += str(u.first_name) + "\n"
    aviso += "Username: @" + str(u.username) + "\n"
    aviso += "ID: " + str(u.id) + "\n\n"
    aviso += "Mensaje: " + texto
    try:
        if msg.photo:
            await context.bot.send_photo(ADMIN_ID, msg.photo[-1].file_id, caption=aviso, reply_markup=kb)
        else:
            await context.bot.send_message(ADMIN_ID, aviso, reply_markup=kb)
    except:
        pass
    if "ya pag" in texto.lower() or msg.photo:
        await msg.reply_text("Recibido. Ya le avise a Mich.\n\n" + texto_pago(), parse_mode="Markdown")
    else:
        await msg.reply_text("Recibido, ya le avise a Mich.\n\n" + texto_pago(), parse_mode="Markdown")

async def botones(update, context):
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
        await q.message.reply_text("Cuantos dias le agregas a " + str(uid) + "? Escribe solo el numero.")
    elif data.startswith("chat_"):
        uid = data.replace("chat_", "")
        await q.message.reply_text("Para contestarle usa:\n/chat " + str(uid) + " tu mensaje")

def main():
    cargar()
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
    if app.job_queue:
        app.job_queue.run_repeating(revisar_vencidos, interval=3600, first=10)
    print("Bot VIP Directo corriendo...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
