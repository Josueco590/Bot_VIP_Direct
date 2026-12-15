import os
import threading
import json
import unicodedata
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

def limpiar(texto):
    texto = texto.lower()
    texto = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return texto

def contiene(texto, palabras):
    t = limpiar(texto)
    for p in palabras:
        if limpiar(p) in t:
            return True
    return False

MENU_VIP = """💕 ¡Holaaa, amor! 💕

Bienvenido a mi espacio más exclusivo. 😈💋

🎀 GRUPO VIP — $200 MXN / $15 USD
🌸 Acceso por 1 mes.

¿Qué incluye mi Grupo VIP? ⭐️

💋 Videos de sexo oral
🍑 Videos de sexo anal
🔥 Videos cogiendo
💕 Videos de colaboraciones
🎀 Fotos en lencería
❤️‍🔥 Fotos sin censura
🔴 Lives en vivo

✨ ¡Y MUCHO MÁS!

😍 Más de 100 videos y 400 fotografías disponibles para disfrutar.

💎 Contenido exclusivo y actualizaciones constantes para que siempre tengas algo nuevo que ver.

━━━━━━━━━━━━━━

🎀 VENTA DE TANGAS USADAS 🎀

🇲🇽 México: $900 MXN
🇺🇸 USA: $130 USD

📦 ¡Envío incluido!

━━━━━━━━━━━━━━

💌 ¿QUIERES UNIRTE?

👉 Escribe la palabra “PAGAR” para recibir mis métodos de pago. 💖

⚠️ IMPORTANTE:
🚫 NO REALIZO ENCUENTROS.
🚫 NO HAGO VIDEOLLAMADAS.

💋 Gracias por tu interés, amor. ¡Te espero en mi VIP! 💕"""

MENU_PAGO = """💖 ¡MÉTODOS DE PAGO! 💖

Elige el método de pago que más te convenga, amor. 💋

━━━━━━━━━━━━━━

🇲🇽 MÉTODOS DE PAGO — MÉXICO

💳 1. TRANSFERENCIA BANCARIA

🏦 Banco: Santander
🔢 CLABE: `014470140190434923`
👤 Beneficiario: Michelle Heras
📝 Concepto: Tu nombre de usuario de Telegram.

💰 Precio Grupo VIP: $200 MXN

📍 2. PAGO EN EFECTIVO — 【entity-OXXO¦canonical_name=OXXO】

💳 Número de tarjeta:
`4915669550533218`

💰 Precio Grupo VIP: $200 MXN

━━━━━━━━━━━━━━

🇺🇸 MÉTODOS DE PAGO — USA

💸 1. 【entity-REMITLY¦canonical_name=REMITLY】

💕 Escribe la palabra 【entity-REMITLY¦canonical_name=REMITLY】 y Mich Ivy te proporcionará personalmente los datos para realizar tu pago.

💰 Grupo VIP: $15 USD
🎀 Tangas usadas: $130 USD

💳 2. 【entity-PAYPAL¦canonical_name=PAYPAL】 + COMISIÓN

🔗 https://www.paypal.me/soyandiwin

💰 Grupo VIP: $17 USD
🎀 Tangas usadas: $140 USD

✨ Precios finales con comisión incluida.
📦 En el caso de las tangas, también incluye el envío.

━━━━━━━━━━━━━━

💌 ¡IMPORTANTE, AMOR!

Una vez realizado tu pago:

1. 💖 Escribe “YA PAGUÉ”.
2. 📸 Envía una fotografía de tu comprobante de pago aquí mismo.
3. 🎀 Espera la confirmación para continuar con tu acceso.

💕 ¡Muchas gracias por tu compra y por apoyar mi contenido!

💋 Mich Ivy"""

MENU_AYUDA_GENERAL = """💕 ¡Holaaa, amor! 💖

Soy el asistente virtual de Mich Ivy 🎀 Estoy aquí para ayudarte y hacer todo más fácil.

✨ ¿QUÉ INFORMACIÓN BUSCAS?

💎 “Información VIP”
Para conocer todo lo que incluye mi Grupo VIP, precios y contenido exclusivo.

💳 “Pagar”
Para consultar mis métodos de pago y obtener los datos para realizar tu compra.

💌 “Ayuda + tu pregunta”
¿Tienes alguna otra duda, necesitas atención personalizada o quieres tratar algún asunto diferente?

📝 Ejemplo: “Ayuda, ¿puedo comprar contenido individual?”

💕 Escribe tu pregunta y Mich Ivy te responderá personalmente en cuanto esté disponible.

━━━━━━━━━━━━━━

😘 ¡Gracias por escribirme, amor!

🎀 Mich Ivy te espera. 💖"""

MENU_AYUDA_LISTO = """💕 ¡Listo, amor! 💖

Mich Ivy ya fue notificada de tu pregunta y te responderá personalmente en cuanto esté disponible. 🎀

✨ Gracias por tu paciencia y por esperar un poquito.

💋 ¡En breve estaremos contigo!"""

MENU_NO_ENCUENTROS = """💕 ¡Hola, amor! 💖

Gracias por tu interés, pero quiero aclararte que:

🚫 No realizo encuentros personales.
🚫 No ofrezco servicios de escort.
🚫 No realizo videollamadas.

🎀 Mi contenido es exclusivamente digital y está disponible a través de mi Grupo VIP.

¡Gracias por comprenderlo! 💋💕"""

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
        historial.append({"fecha": datetime.now().strftime("%d/%m %H:%M"), "accion": "VENCIDO AUTO", "nombre": str(nombre), "user_id": uid})
        guardar()
        try:
            await context.bot.send_message(ADMIN_ID, "Se acabo su VIP y lo saque solo: " + str(nombre) + " ID " + str(uid))
        except:
            pass
        try:
            await context.bot.send_message(int(uid), "Tu acceso VIP termino. Si quieres renovar, escribe PAGAR.")
        except:
            pass

async def start(update, context):
    await update.message.reply_text(MENU_VIP)

async def id_cmd(update, context):
    u = update.effective_user
    await update.message.reply_text("Tu ID es: `" + str(u.id) + "`\nNombre: " + str(u.first_name) + "\nUsername: @" + str(u.username), parse_mode="Markdown")

async def ver(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    if not usuarios:
        await update.message.reply_text("No hay usuarios VIP.")
        return
    txt = "VIP ACTIVOS:\n\n"
    for uid, d in usuarios.items():
        txt += str(d.get("nombre")) + " @" + str(d.get("username")) + " ID " + str(uid) + " Expira: " + str(d.get("expira")) + "\n"
    await update.message.reply_text(txt)

async def historial_cmd(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    if not historial:
        await update.message.reply_text("Historial vacio.")
        return
    txt = "HISTORIAL:\n\n"
    for h in historial[-30:]:
        txt += str(h.get("fecha")) + " " + str(h.get("accion")) + " " + str(h.get("nombre")) + "\n"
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
        pass
    nombre = usuarios.get(uid, {}).get("nombre", uid)
    if uid in usuarios:
        del usuarios[uid]
    historial.append({"fecha": datetime.now().strftime("%d/%m %H:%M"), "accion": "QUITADO", "nombre": str(nombre), "user_id": uid})
    guardar()
    await update.message.reply_text("Quitado: " + str(nombre))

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
    historial.append({"fecha": datetime.now().strftime("%d/%m %H:%M"), "accion": "AGREGADO " + str(dias) + " DIAS", "nombre": str(nombre), "user_id": str(uid)})
    guardar()
    try:
        link = await context.bot.create_chat_invite_link(GROUP_VIP_ID, member_limit=1, name="VIP " + str(uid))
        invite = link.invite_link
    except:
        invite = "Error creando link. Revisa que el bot sea admin."
    try:
        await context.bot.send_message(int(uid), "Listo. Ya tienes VIP por " + str(dias) + " dias, hasta " + expira + ".\n\nEntra aqui:\n" + invite)
    except:
        pass
    msg2 = "Agregado " + str(nombre) + " por " + str(dias) + " dias hasta " + expira + ".\nLink: " + invite
    if hasattr(update_or_query, "message") and update_or_query.message:
        try:
            await update_or_query.message.reply_text(msg2)
        except:
            await context.bot.send_message(ADMIN_ID, msg2)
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

def botones_admin(u, tipo):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("AGREGAR 1 MES", callback_data="add_30_" + str(u.id))],
        [InlineKeyboardButton("AGREGAR OTROS DIAS", callback_data="add_custom_" + str(u.id))],
        [InlineKeyboardButton("ABRIR CHAT CON EL", url="tg://user?id=" + str(u.id))],
    ])

async def avisar_admin(context, u, texto, tipo):
    kb = botones_admin(u, tipo)
    aviso = tipo + "\n\n" + str(u.first_name) + "\nUsername: @" + str(u.username) + "\nID: " + str(u.id) + "\n\nMensaje: " + texto
    if tipo == "PREGUNTA NO CONTEMPLADA":
        aviso += "\n\nDale a ABRIR CHAT para contestarle tu directo."
    try:
        await context.bot.send_message(ADMIN_ID, aviso, reply_markup=kb)
    except:
        pass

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
    usuarios.setdefault(str(u.id), {"nombre": u.first_name, "username": u.username or "", "expira": "PENDIENTE"})

    # 1. ENCUENTROS / SCORT / VIDEOLLAMADA - prioridad maxima
    if contiene(texto, ["encuentro", "encontrarnos", "vernos", "ver nos", "scort", "escort", "escolt", "videollamada", "video llamada", "videollamadas", "llamada", "sexo en vivo contigo", "cita", "salir contigo", "hotel", "motel"]):
        await msg.reply_text(MENU_NO_ENCUENTROS)
        await avisar_admin(context, u, texto, "PREGUNTO POR ENCUENTRO / SCORT / VIDEOLLAMADA")
        return

    # 2. FOTO = COMPROBANTE
    if msg.photo:
        kb = botones_admin(u, "COMPROBANTE")
        aviso = "COMPROBANTE RECIBIDO\n\n" + str(u.first_name) + "\nUsername: @" + str(u.username) + "\nID: " + str(u.id) + "\n\nMensaje: " + texto + "\n\nRevisa la foto y dale a AGREGAR 1 MES o AGREGAR OTROS DIAS."
        try:
            await context.bot.send_photo(ADMIN_ID, msg.photo[-1].file_id, caption=aviso, reply_markup=kb)
        except:
            pass
        await msg.reply_text(MENU_AYUDA_LISTO)
        return

    # 3. YA PAGUE - con variantes aunque escriban mal
    if contiene(texto, ["ya pag", "ya page", "ya paghe", "pague", "page", "paghe", "comprobante", "deposite", "deposito", "transfer", "ya quedo", "ya te mande", "listo ya"]):
        await msg.reply_text("💕 ¡Listo, amor! 💖\n\nManda aquí mismo la foto de tu comprobante para que Mich Ivy te confirme. 🎀\n\n" + MENU_PAGO, parse_mode="Markdown")
        await avisar_admin(context, u, texto, "DICE QUE YA PAGO - PIDE COMPROBANTE")
        return

    # 4. REMITLY
    if contiene(texto, ["remitly", "remitli", "remitlyy", "remiti"]):
        await msg.reply_text("💕 ¡Listo, amor! 💖\n\nMich Ivy te proporcionará personalmente los datos para tu pago por Remitly. 🎀\n\n💰 Grupo VIP: $15 USD\n🎀 Tangas usadas: $130 USD\n\n" + MENU_AYUDA_LISTO)
        await avisar_admin(context, u, texto, "PIDE 【entity-REMITLY¦canonical_name=REMITLY】 - TU LE DAS LOS DATOS")
        return

    # 5. PAGAR
    if contiene(texto, ["pagar", "pago", "como pago", "metodos de pago", "metodo de pago", "quiero pagar", "me quiero unir", "unirme", "comprar", "cuanto cuesta", "cuanto sale", "precio"]):
        await msg.reply_text(MENU_PAGO, parse_mode="Markdown")
        return

    # 6. INFO VIP / CONTENIDO
    if contiene(texto, ["vip", "informacion", "info", "contenido", "grupo", "que incluye", "que tiene", "tanga", "tangas", "fotos", "videos", "lives", "en vivo"]):
        await msg.reply_text(MENU_VIP)
        return

    # 7. AYUDA + PREGUNTA
    if contiene(texto, ["ayuda", "ayudame", "ayudame", "duda", "pregunta", "colaboracion", "colaborar", "campana", "campaña", "publicidad", "negocio", "otro contenido", "contenido individual", "personalizado"]):
        await msg.reply_text(MENU_AYUDA_LISTO)
        await avisar_admin(context, u, texto, "PREGUNTA NO CONTEMPLADA")
        return

    # 8. CUALQUIER OTRA COSA = MENU DE AYUDA
    await msg.reply_text(MENU_AYUDA_GENERAL)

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
