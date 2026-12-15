import os
import threading
import unicodedata
import re
from datetime import datetime, timedelta
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from telegram.constants import ParseMode
try:
    from telegram.ext import BusinessMessageHandler
    from telegram.ext import BusinessConnectionHandler
    TIENE_BUSINESS = True
except Exception:
    from telegram.ext import TypeHandler
    TIENE_BUSINESS = False

BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8737553272"))
GROUP_VIP_ID = int(os.environ.get("GROUP_VIP_ID", "-1002176820843"))

app_web = Flask(__name__)

@app_web.route("/")
def home():
    return "Bot VIP Directo - Live", 200

def run_web():
    port = int(os.environ.get("PORT", "10000"))
    app_web.run(host="0.0.0.0", port=port)

usuarios = {}
vip_activos = {}

CLABE = "014470140190434923"
TARJETA = "4915669550533218"
PP_LINK = "https://www.pay" + "pal.me/soyandiwin"
BANCO_NOMBRE = "Sant" + "ander"
TIENDA_NOMBRE = "OX" + "XO"
REM_NOMBRE = "Rem" + "itly"
PP_NOMBRE = "Pay" + "Pal"

def normalizar(s):
    if not s:
        return ""
    s = s.lower().strip()
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def contiene(texto_norm, palabras):
    for p in palabras:
        if p in texto_norm:
            return True
    return False

TEXTO_INFO_GENERAL = "💕 ¡Holaaa, amor! 💕\n\nBienvenido a mi espacio más exclusivo. 😈💋\n\n🎀 GRUPO VIP — $200 MXN / $15 USD\n🌸 Acceso por 1 mes.\n\n¿Qué incluye mi Grupo VIP? ⭐️\n\n💋 Videos de sexo oral\n🍑 Videos de sexo anal\n🔥 Videos cogiendo\n💕 Videos de colaboraciones\n🎀 Fotos en lencería\n❤️‍🔥 Fotos sin censura\n🔴 Lives en vivo\n\n✨ ¡Y MUCHO MÁS!\n\n😍 Más de 100 videos y 400 fotografías disponibles para disfrutar.\n\n💎 Contenido exclusivo y actualizaciones constantes para que siempre tengas algo nuevo que ver.\n\n━━━━━━━━━━━━━━\n\n🎀 VENTA DE TANGAS USADAS 🎀\n\n🇲🇽 México: $900 MXN\n🇺🇸 USA: $130 USD\n\n📦 ¡Envío incluido!\n\n━━━━━━━━━━━━━━\n\n💌 ¿QUIERES UNIRTE?\n\n👉 Escribe la palabra “PAGAR” para recibir mis métodos de pago. 💖\n\n⚠️ IMPORTANTE:\n🚫 NO REALIZO ENCUENTROS.\n🚫 NO HAGO VIDEOLLAMADAS.\n\n💋 Gracias por tu interés, amor. ¡Te espero en mi VIP! 💕"

TEXTO_PAGOS_COMPLETO = "💖 ¡MÉTODOS DE PAGO! 💖\n\nElige el método de pago que más te convenga, amor. 💋\n\n━━━━━━━━━━━━━━\n\n🇲🇽 MÉTODOS DE PAGO — MÉXICO\n\n💳 1. TRANSFERENCIA BANCARIA\n\n🏦 Banco: " + BANCO_NOMBRE + "\n🔢 CLABE:\n👆 TOCA EL NÚMERO AZUL PARA COPIAR:\n<code>" + CLABE + "</code>\n👤 Beneficiario: Michelle Heras\n📝 Concepto: Tu nombre de usuario de Telegram.\n\n💰 Precio Grupo VIP: $200 MXN\n\n📍 2. PAGO EN EFECTIVO — " + TIENDA_NOMBRE + "\n\n💳 Número de tarjeta:\n👆 TOCA EL NÚMERO AZUL PARA COPIAR:\n<code>" + TARJETA + "</code>\n\n💰 Precio Grupo VIP: $200 MXN\n\n━━━━━━━━━━━━━━\n\n🇺🇸 MÉTODOS DE PAGO — USA\n\n💸 1. " + REM_NOMBRE + "\n\n💕 Escribe la palabra " + REM_NOMBRE + " y Mich Ivy te proporcionará personalmente los datos para realizar tu pago.\n\n💰 Grupo VIP: $15 USD\n🎀 Tangas usadas: $130 USD\n\n💳 2. " + PP_NOMBRE + " + COMISIÓN\n\n🔗 " + PP_LINK + "\n\n💰 Grupo VIP: $17 USD\n🎀 Tangas usadas: $140 USD\n\n✨ Precios finales con comisión incluida.\n📦 En el caso de las tangas, también incluye el envío.\n\n━━━━━━━━━━━━━━\n\n💌 ¡IMPORTANTE, AMOR!\n\nUna vez realizado tu pago:\n\n1. 💖 Escribe “YA PAGUÉ”.\n2. 📸 Envía una fotografía de tu comprobante de pago aquí mismo.\n3. 🎀 Espera la confirmación para continuar con tu acceso.\n\n💕 ¡Muchas gracias por tu compra y por apoyar mi contenido!\n\n💋 Mich Ivy"

TEXTO_MENU_REINTEGRACION = "💕 ¡Holaaa, amor! 💖\n\nSoy el asistente virtual de Mich Ivy 🎀 Estoy aquí para ayudarte y hacer todo más fácil.\n\n✨ ¿QUÉ INFORMACIÓN BUSCAS?\n\n💎 “Información VIP”\nPara conocer todo lo que incluye mi Grupo VIP, precios y contenido exclusivo.\n\n💳 “Pagar”\nPara consultar mis métodos de pago y obtener los datos para realizar tu compra.\n\n💌 “Ayuda + tu pregunta”\n¿Tienes alguna otra duda, necesitas atención personalizada o quieres tratar algún asunto diferente?\n\n📝 Ejemplo: “Ayuda, ¿puedo comprar contenido individual?”\n\n💕 Escribe tu pregunta y Mich Ivy te responderá personalmente en cuanto esté disponible.\n\n━━━━━━━━━━━━━━\n\n😘 ¡Gracias por escribirme, amor!\n\n🎀 Mich Ivy te espera. 💖"

TEXTO_AYUDA_LISTO = "💕 ¡Listo, amor! 💖\n\nMich Ivy ya fue notificada de tu pregunta y te responderá personalmente en cuanto esté disponible. 🎀\n\n✨ Gracias por tu paciencia y por esperar un poquito.\n\n💋 ¡En breve estaremos contigo!"

TEXTO_ENCUENTROS = "💕 ¡Hola, amor! 💖\n\nGracias por tu interés, pero quiero aclararte que:\n\n🚫 No realizo encuentros personales.\n🚫 No ofrezco servicios de escort.\n🚫 No realizo videollamadas.\n\n🎀 Mi contenido es exclusivamente digital y está disponible a través de mi Grupo VIP.\n\n¡Gracias por comprenderlo! 💋💕"

TEXTO_REMITLY_INFO = "💕 ¡Perfecto, amor! 💖\n\nMich Ivy ya recibió tu solicitud. 🎀\n\n💸 En breve te enviará personalmente los datos necesarios para realizar tu pago a través de " + REM_NOMBRE + ".\n\n✨ ¡Gracias por tu paciencia! 💋"

TEXTO_TANGAS_INFO = "🎀 ¡CLARO QUE SÍ, AMOR! 😈💕\n\nMis tanguitas, claro que son usadas por mí. Duermo con ellas para que se mojen y conserven ese aroma tan rico y especial que sé que te encantará. 💦💋\n\n✨ ¿CÓMO REALIZAR TU COMPRA?\n\n💳 1. Realiza tu pago.\n\n📸 2. Una vez realizado, escribe “YA PAGUÉ” y envíame tu comprobante.\n\n👙 3. Mich Ivy te atenderá personalmente, te mostrará las tanguitas disponibles para que puedas elegir tu favorita.\n\n📦 4. Te solicitará tus datos de envío para hacerte llegar tu paquete hasta tu domicilio o para recogerlo en una paquetería cercana.\n\n💕 ¡Elige tu favorita y recibe un paquetito muy especial de Mich Ivy! 😘🎀\n\n📦 ¡Envío incluido!"

TEXTO_COMPROBANTE_RECIBIDO = "💕 ¡Comprobante recibido, amor! 💖\n\nTu pago ha sido recibido correctamente. 🎀\n\n✨ En breve, Mich Ivy te agregará personalmente al Grupo VIP para que puedas disfrutar de todo el contenido exclusivo. 😈💋\n\n¡Gracias por tu compra! 💕"

def menu_principal():
    return None

def menu_pagos(tipo):
    return None

async def enviar_seguro(bot, chat_id, texto, markup=None, parse_mode=None, **kwargs):
    bc_id = usuarios.get(chat_id, {}).get("bc_id")
    extra = {}
    if bc_id:
        extra["business_connection_id"] = bc_id
    try:
        await bot.send_message(chat_id=chat_id, text=texto, parse_mode=parse_mode, reply_markup=markup, **extra, **kwargs)
    except Exception:
        try:
            await bot.send_message(chat_id=chat_id, text=texto, reply_markup=markup, **extra, **kwargs)
        except Exception as e:
            print(f"Error enviar: {e}")

async def avisar_admin(context, user_id, nombre, motivo, texto_cliente, photo_file_id=None):
    try:
        username = usuarios.get(user_id, {}).get("username")
        if username:
            url_chat = f"https://t.me/{username}"
            nota_chat = "Si tiene @usuario, ABRIR CHAT abre directo su chat. Si no tiene @usuario, en iPhone abre su perfil por límite de Telegram, mejor usa RESPONDER aquí mismo."
        else:
            url_chat = f"tg://openmessage?user_id={user_id}"
            nota_chat = "Este cliente NO tiene @usuario. En iPhone el botón te puede abrir su perfil. Para hablarle directo, dale RESPONDER a este mensaje y escribe, el bot se lo manda."
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("💬 ABRIR CHAT", url=url_chat)]])
        await enviar_seguro(context.bot, ADMIN_ID, f"🔔 {motivo}\n\n👤 {nombre} (ID: {user_id})\n💬 {texto_cliente}\n\n↩️ Para contestarle SIN abrir su chat: deja apretado este mensaje > Responder > escribe. El bot se lo manda a él.", kb)
        if photo_file_id:
            try:
                await context.bot.send_photo(chat_id=ADMIN_ID, photo=photo_file_id, caption=f"📸 Comprobante de {nombre} (ID: {user_id})\n{motivo}\n\n↩️ Dale Responder a este mensaje para contestarle.", reply_markup=kb)
            except Exception as e:
                print(f"Error enviar foto comprobante: {e}")
    except Exception as e:
        print(f"Error avisar admin: {e}")

async def start(update, context):
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu"})
    usuarios[user.id]["nombre"] = user.first_name
    usuarios[user.id]["username"] = getattr(user, "username", None)
    await enviar_seguro(msg.bot, msg.chat_id, TEXTO_INFO_GENERAL, None)

async def botones(update, context):
    q = update.callback_query
    try:
        await q.answer()
    except Exception:
        pass
    data = q.data or ""
    if data.startswith("agregar_"):
        parts = data.split("_")
        try:
            target = int(parts[2])
            if parts[1] == "1mes":
                await agregar_vip(context, target, 30, q, None)
            else:
                await enviar_seguro(context.bot, ADMIN_ID, f"Escribe: /agregar {target} DIAS\nEjemplo: /agregar {target} 7")
        except Exception as e:
            print(e)
        return
    return

async def agregar_vip(context, target_id, dias, query=None, bc_id=None):
    fin = datetime.now() + timedelta(days=dias)
    vip_activos[target_id] = {"fin": fin}
    try:
        link = await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID, member_limit=1, name=f"VIP {target_id} {dias}d")
        texto_link = link.invite_link
    except Exception as e:
        print(f"Error link: {e}")
        texto_link = "No se pudo crear el link, agrégalo manual desde el canal."
    await enviar_seguro(context.bot, target_id, f"🎉 ¡Listo, amor! Ya eres VIP 🎉\n\nTe agregué por {dias} días 💜\n\nEntra aquí:\n{texto_link}\n\nSi se te vence, escribe RENOVAR.", None, disable_web_page_preview=True)
    if query:
        try:
            await query.edit_message_text(f"✅ Agregado {target_id} por {dias} días.\nLink enviado al cliente.")
        except Exception:
            pass
    try:
        if getattr(context, "job_queue", None):
            context.job_queue.run_once(expirar_vip, when=dias*24*3600, data=target_id, name=f"exp_{target_id}")
    except Exception as e:
        print(e)

async def expirar_vip(context):
    target_id = context.job.data
    try:
        await context.bot.ban_chat_member(chat_id=GROUP_VIP_ID, user_id=target_id)
        await context.bot.unban_chat_member(chat_id=GROUP_VIP_ID, user_id=target_id)
        await enviar_seguro(context.bot, target_id, "💜 Holi amor, tu VIP ya se venció. Si quieres seguir, escribe RENOVAR 🔄")
        vip_activos.pop(target_id, None)
    except Exception as e:
        print(f"Error expirar: {e}")

async def cmd_agregar(update, context):
    if not update.message or update.message.from_user.id != ADMIN_ID:
        return
    try:
        target = int(context.args[0])
        dias = int(context.args[1])
        await agregar_vip(context, target, dias, None)
        await update.message.reply_text(f"✅ Agregado {target} por {dias} días.")
    except Exception:
        await update.message.reply_text("Uso: /agregar ID DIAS\nEjemplo: /agregar 123456 7")

async def cmd_aprobar(update, context):
    if not update.message or update.message.from_user.id != ADMIN_ID:
        return
    try:
        target = int(context.args[0])
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ AGREGAR 1 MES", callback_data=f"agregar_1mes_{target}")], [InlineKeyboardButton("📅 AGREGAR OTROS DÍAS", callback_data=f"agregar_dias_{target}")]])
        await update.message.reply_text(f"¿Agregar VIP a {target}?", reply_markup=kb)
    except Exception:
        await update.message.reply_text("Uso: /aprobar ID")

async def cmd_responder(update, context):
    if not update.message or update.message.from_user.id != ADMIN_ID:
        return
    try:
        target = int(context.args[0])
        texto = " ".join(context.args[1:])
        if not texto:
            await update.message.reply_text("Uso: /responder ID mensaje")
            return
        await enviar_seguro(context.bot, target, texto, None)
        await update.message.reply_text(f"✅ Enviado a {target}")
    except Exception:
        await update.message.reply_text("Uso: /responder ID mensaje\nEjemplo: /responder 8864303511 Hola amor, ya te agrego")

async def procesar_texto_cliente(context, uid, nombre, texto, msg_photo, responder_func, es_sticker=False, photo_file_id=None):
    texto_norm = normalizar(texto)
    usuarios.setdefault(uid, {"nombre": nombre, "estado": "menu", "ultimo_tema": "vip"})
    usuarios[uid]["nombre"] = nombre
    if es_sticker:
        usuarios[uid]["ultimo_tema"] = "vip"
        await responder_func(TEXTO_INFO_GENERAL, None)
        return
    if "ayuda" in texto_norm or "ayudar" in texto_norm or "duda" in texto_norm or "pregunta" in texto_norm:
        usuarios[uid]["estado"] = "ayuda"
        await avisar_admin(context, uid, nombre, "🆘 AYUDA", f"usuario: {texto}", photo_file_id=photo_file_id)
        await responder_func(TEXTO_AYUDA_LISTO, None)
        return
    if contiene(texto_norm, ["ya pague", "ya pagu", "ya page", "ya pag", "comprobante", "comprovante", "capture", "captura", "ticket", "transferi", "transferencia", "deposite", "pago hecho", "ya deposite"]) or msg_photo:
        ultimo = usuarios[uid].get("ultimo_tema", "vip")
        estado = usuarios[uid].get("estado", "")
        if "tanga" in estado or ultimo == "tanga":
            tipo = "tanga"
        else:
            tipo = "vip"
        await avisar_admin(context, uid, nombre, f"🧾 COMPROBANTE / YA PAGUÉ - {tipo.upper()}", f"usuario: {texto} - Tipo detectado: {tipo}", photo_file_id=photo_file_id)
        await responder_func(TEXTO_COMPROBANTE_RECIBIDO, None)
        return
    if "remitly" in texto_norm or "remitli" in texto_norm or "remit" in texto_norm:
        usuarios[uid]["estado"] = "espera_comprobante_remitly"
        await avisar_admin(context, uid, nombre, "💸 " + REM_NOMBRE, f"usuario: {texto} - Quiere el método de pago de {REM_NOMBRE}, entra al chat a enviarle los datos", photo_file_id=photo_file_id)
        await responder_func(TEXTO_REMITLY_INFO, None)
        return
    if contiene(texto_norm, ["encuentro", "vernos", "ver nos", "salir", "cita", "hotel", "motel", "en persona", "videollamada", "video llamada", "videollamadas", "escort", "scort", "servicio", "sexo en vivo", "llamada"]):
        await responder_func(TEXTO_ENCUENTROS, None)
        return
    if contiene(texto_norm, ["tanga", "tangas", "panty", "panties", "pantis", "calzon", "ropa interior", "usada", "usadas"]):
        usuarios[uid]["ultimo_tema"] = "tanga"
        usuarios[uid]["estado"] = "tanga"
        await responder_func(TEXTO_TANGAS_INFO, None)
        return
    if contiene(texto_norm, ["pagar", "pagr", "pagoo", "pago", "como pago", "quiero pagar", "quiero pagr", "comprar", "compro", "quiero comprar", "donde pago", "metodos de pago", "metodo de pago", "formas de pago", "como le hago para pagar"]):
        await responder_func(TEXTO_PAGOS_COMPLETO, None, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        await responder_func(f"🔵 CLABE para copiar:\n<code>{CLABE}</code>", None, parse_mode=ParseMode.HTML)
        await responder_func(f"🔵 Tarjeta para copiar:\n<code>{TARJETA}</code>", None, parse_mode=ParseMode.HTML)
        return
    if contiene(texto_norm, ["grupo vip", "contenido vip", "informacion", "info", "vip", "precio", "cuanto cuesta", "cuanto vale", "que incluye", "que trae", "que hay", "quiero info", "dame info", "inf", "hola", "hi", "hello", "buenas", "menu", "start", "informe", "informacion grupo vip"]):
        usuarios[uid]["ultimo_tema"] = "vip"
        await responder_func(TEXTO_INFO_GENERAL, None)
        return
    if contiene(texto_norm, ["renovar", "renovacion", "renovo"]):
        usuarios[uid]["ultimo_tema"] = "vip"
        await responder_func(TEXTO_INFO_GENERAL, None)
        return
    await responder_func(TEXTO_MENU_REINTEGRACION, None)
    return

async def recibir_mensaje(update, context):
    msg = update.message
    if not msg or getattr(msg.chat, "type", "") != "private":
        return
    user = msg.from_user
    # ADMIN RESPONDE AL BOT: si le das Responder al aviso del bot, se lo manda al cliente
    if user and user.id == ADMIN_ID:
        reply = getattr(msg, "reply_to_message", None)
        texto_admin = (getattr(msg, "text", "") or getattr(msg, "caption", "") or "").strip()
        # Si es respuesta a un aviso del bot, saca el ID del texto del aviso
        if reply and reply.text:
            m = re.search(r"\(ID:\s*(\d+)\)", reply.text or "")
            if m:
                target = int(m.group(1))
                fotos_admin = getattr(msg, "photo", None)
                if fotos_admin:
                    try:
                        await context.bot.send_photo(chat_id=target, photo=fotos_admin[-1].file_id, caption=texto_admin if texto_admin else None)
                    except Exception:
                        await enviar_seguro(context.bot, target, texto_admin, None)
                else:
                    await enviar_seguro(context.bot, target, texto_admin, None)
                await msg.reply_text(f"✅ Enviado a {target}")
                return
        # Si no es respuesta, no hacer nada, para no romper tus comandos
        return
    if not user:
        return
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu"})
    usuarios[user.id]["username"] = getattr(user, "username", None)
    texto = (getattr(msg, "text", "") or getattr(msg, "caption", "") or "").strip()
    es_sticker = bool(getattr(msg, "sticker", None))
    if es_sticker:
        texto = "sticker"
    fotos = getattr(msg, "photo", None)
    photo_file_id = fotos[-1].file_id if fotos else None
    async def responder(texto_resp, markup=None, **kw):
        pm = kw.pop("parse_mode", None)
        try:
            await msg.reply_text(texto_resp, parse_mode=pm, reply_markup=None, **kw)
        except Exception:
            try:
                await msg.reply_text(texto_resp, reply_markup=None, **kw)
            except Exception as e:
                print(e)
    await procesar_texto_cliente(context, user.id, user.first_name, texto, bool(fotos), responder, es_sticker=es_sticker, photo_file_id=photo_file_id)

async def recibir_business(update, context):
    bm = getattr(update, "business_message", None)
    if not bm:
        return
    user = getattr(bm, "from_user", None)
    if not user or user.id == ADMIN_ID:
        return
    bc_id = getattr(bm, "business_connection_id", None)
    if not bc_id:
        return
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu"})
    usuarios[user.id]["bc_id"] = bc_id
    usuarios[user.id]["nombre"] = user.first_name
    usuarios[user.id]["username"] = getattr(user, "username", None)
    texto = (getattr(bm, "text", "") or getattr(bm, "caption", "") or "").strip()
    es_sticker = bool(getattr(bm, "sticker", None))
    if es_sticker:
        texto = "sticker"
    fotos = getattr(bm, "photo", None)
    photo_file_id = fotos[-1].file_id if fotos else None
    async def responder(texto_resp, markup=None, **kw):
        pm = kw.pop("parse_mode", None)
        try:
            await context.bot.send_message(chat_id=user.id, text=texto_resp, parse_mode=pm, reply_markup=None, business_connection_id=bc_id, **kw)
        except Exception:
            try:
                await context.bot.send_message(chat_id=user.id, text=texto_resp, reply_markup=None, business_connection_id=bc_id, **kw)
            except Exception as e:
                print(f"Error responder business: {e}")
    await procesar_texto_cliente(context, user.id, user.first_name, texto, bool(fotos), responder, es_sticker=es_sticker, photo_file_id=photo_file_id)

async def recibir_conexion(update, context):
    return

def main():
    threading.Thread(target=run_web, daemon=True).start()
    app = Application.builder().token(BOT_TOKEN).build()
    if TIENE_BUSINESS:
        app.add_handler(BusinessMessageHandler(recibir_business))
        try:
            app.add_handler(BusinessConnectionHandler(recibir_conexion))
        except Exception:
            pass
    else:
        from telegram.ext import TypeHandler
        async def wrapper_business(update, context):
            if getattr(update, "business_message", None):
                await recibir_business(update, context)
        app.add_handler(TypeHandler(Update, wrapper_business, block=False))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("agregar", cmd_agregar))
    app.add_handler(CommandHandler("aprobar", cmd_aprobar))
    app.add_handler(CommandHandler("responder", cmd_responder))
    app.add_handler(CallbackQueryHandler(botones))
    app.add_handler(MessageHandler(filters.TEXT | filters.PHOTO | filters.Sticker.ALL, recibir_mensaje))
    print("Bot VIP Directo - Live")
    app.run_polling(allowed_updates=["message", "business_message", "business_connection", "edited_business_message", "callback_query"])

if __name__ == "__main__":
    main()
