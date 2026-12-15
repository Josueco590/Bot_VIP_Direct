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

# SOLO VIP - SIN TANGAS EN INFO NI EN PAGOS
TEXTO_INFO_GENERAL = "💕 ¡Holaaa, amor! 💕\n\nBienvenido a mi espacio más exclusivo. 😈💋\n\n🎀 GRUPO VIP — $200 MXN / $15 USD\n🌸 Acceso por 1 mes.\n\n¿Qué incluye mi Grupo VIP? ⭐️\n\n💋 Videos de sexo oral\n🍑 Videos de sexo anal\n🔥 Videos cogiendo\n💕 Videos de colaboraciones\n🎀 Fotos en lencería\n❤️‍🔥 Fotos sin censura\n🔴 Lives en vivo\n\n✨ ¡Y MUCHO MÁS!\n\n😍 Más de 100 videos y 400 fotografías disponibles para disfrutar.\n\n💎 Contenido exclusivo y actualizaciones constantes para que siempre tengas algo nuevo que ver.\n\n━━━━━━━━━━━━━━\n\n💌 ¿QUIERES UNIRTE?\n\n👉 Escribe la palabra “PAGAR” para recibir mis métodos de pago. 💖\n\n⚠️ IMPORTANTE:\n🚫 NO REALIZO ENCUENTROS.\n🚫 NO HAGO VIDEOLLAMADAS.\n\n💋 Gracias por tu interés, amor. ¡Te espero en mi VIP! 💕"

# SOLO VIP - SIN PRECIOS DE TANGAS
TEXTO_PAGOS_MEXICO = "💖 ¡MÉTODOS DE PAGO - MÉXICO! 💖\n\nSolo para Grupo VIP, amor. 💋\n\n━━━━━━━━━━━━━━\n\n💳 1. TRANSFERENCIA\n\n🏦 Banco: " + BANCO_NOMBRE + "\n👤 Beneficiario: Michelle Heras\n📝 Concepto: Tu usuario de Telegram\n\n🔢 CLABE - Toca para copiar:\n<code>" + CLABE + "</code>\n\n💰 Grupo VIP: $200 MXN\n\n━━━━━━━━━━━━━━\n\n📍 2. EFECTIVO EN " + TIENDA_NOMBRE + "\n\n🔢 Tarjeta - Toca para copiar:\n<code>" + TARJETA + "</code>\n\n💰 Grupo VIP: $200 MXN"

TEXTO_PAGOS_USA = "🇺🇸 MÉTODOS DE PAGO - USA\n\nSolo para Grupo VIP.\n\n━━━━━━━━━━━━━━\n\n💸 1. " + REM_NOMBRE + "\n\nEscribe la palabra " + REM_NOMBRE + " y Mich Ivy te pasa personalmente los datos.\n\n💰 Grupo VIP: $15 USD\n\n━━━━━━━━━━━━━━\n\n💳 2. " + PP_NOMBRE + "\n\n🔗 " + PP_LINK + "\n\n💰 Grupo VIP: $17 USD\n\n✨ Precios finales con comisión incluida.\n\n━━━━━━━━━━━━━━\n\n💌 DESPUÉS DE PAGAR:\n\n1. 💖 Escribe “YA PAGUÉ”\n2. 📸 Manda foto de tu comprobante aquí mismo\n3. 🎀 Espera la confirmación\n\n💋 Gracias por apoyar mi contenido, amor."

# MENU SIN TANGAS - SOLO VIP / PAGAR / AYUDA
TEXTO_MENU_REINTEGRACION = "💕 ¡Holaaa, amor! 💖\n\nSoy el asistente virtual de Mich Ivy 🎀 Estoy aquí para ayudarte y hacer todo más fácil.\n\n✨ ¿QUÉ INFORMACIÓN BUSCAS?\n\n💎 “Información VIP”\nPara conocer todo lo que incluye mi Grupo VIP, precios y contenido exclusivo.\n\n💳 “Pagar”\nPara consultar mis métodos de pago del Grupo VIP y obtener los datos para realizar tu compra.\n\n💌 “Ayuda + tu pregunta”\n¿Tienes alguna otra duda, necesitas atención personalizada o quieres tratar algún asunto diferente?\n\n📝 Ejemplo: “Ayuda, ¿puedo comprar contenido individual?”\n\n💕 Escribe tu pregunta y Mich Ivy te responderá personalmente en cuanto esté disponible.\n\n━━━━━━━━━━━━━━\n\n😘 ¡Gracias por escribirme, amor!\n\n🎀 Mich Ivy te espera. 💖"

TEXTO_AYUDA_LISTO = "💕 ¡Listo, amor! 💖\n\nMich Ivy ya fue notificada de tu pregunta y te responderá personalmente en cuanto esté disponible. 🎀\n\n✨ Gracias por tu paciencia y por esperar un poquito.\n\n💋 ¡En breve estaremos contigo!"

TEXTO_ENCUENTROS = "💕 ¡Hola, amor! 💖\n\nGracias por tu interés, pero quiero aclararte que:\n\n🚫 No realizo encuentros personales.\n🚫 No ofrezco servicios de escort.\n🚫 No realizo videollamadas.\n\n🎀 Mi contenido es exclusivamente digital y está disponible a través de mi Grupo VIP.\n\n¡Gracias por comprenderlo! 💋💕"

TEXTO_REMITLY_INFO = "💕 ¡Perfecto, amor! 💖\n\nMich Ivy ya recibió tu solicitud. 🎀\n\n💸 En breve te enviará personalmente los datos necesarios para realizar tu pago a través de " + REM_NOMBRE + ".\n\n✨ ¡Gracias por tu paciencia! 💋"

# TANGAS SE DIFERENCIA: NO ES VIP, LO VE MICH PERSONAL, NO SE AGREGA POR BOT
TEXTO_TANGAS_INFO = "🎀 ¡Claro que sí, amor! 💕\n\nLo de las tanguitas lo ve Mich Ivy personalmente, no es por el Grupo VIP.\n\n💌 Escríbele a Mich con tu pregunta y ella te atiende, te muestra las disponibles y te pasa los datos de envío.\n\n✨ Si lo que quieres es entrar al Grupo VIP, escribe “PAGAR” y te mando los métodos de pago del VIP."

TEXTO_COMPROBANTE_RECIBIDO = "💕 ¡Comprobante recibido, amor! 💖\n\nTu pago ha sido recibido correctamente. 🎀\n\n✨ En breve, Mich Ivy te agregará personalmente al Grupo VIP para que puedas disfrutar de todo el contenido exclusivo. 😈💋\n\n¡Gracias por tu compra! 💕"

TEXTO_COMPROBANTE_TANGA = "💕 ¡Comprobante recibido, amor! 💖\n\nMich Ivy ya lo recibió. 🎀\n\n✨ Ella te va a atender personalmente para lo de tu pedido, no es por el Grupo VIP.\n\n¡Gracias, amor! 💋"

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

async def obtener_username(context, user_id):
    u = usuarios.get(user_id, {}).get("username")
    if u:
        return u
    try:
        chat = await context.bot.get_chat(user_id)
        username = getattr(chat, "username", None)
        if username:
            usuarios.setdefault(user_id, {})["username"] = username
            return username
    except Exception as e:
        print(f"No se pudo obtener username de {user_id}: {e}")
    return None

async def avisar_admin(context, user_id, nombre, motivo, texto_cliente, photo_file_id=None):
    try:
        username = await obtener_username(context, user_id)
        if username:
            url_chat = f"https://t.me/{username}"
            linea_usuario = f"👤 {nombre} (@{username}) (ID: {user_id})"
        else:
            url_chat = f"tg://openmessage?user_id={user_id}"
            linea_usuario = f"👤 {nombre} (ID: {user_id})"
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("💬 ABRIR CHAT", url=url_chat)]])
        await enviar_seguro(context.bot, ADMIN_ID, f"🔔 {motivo}\n\n{linea_usuario}\n💬 {texto_cliente}", kb)
        if photo_file_id:
            try:
                await context.bot.send_photo(chat_id=ADMIN_ID, photo=photo_file_id, caption=f"📸 Comprobante de {nombre} (ID: {user_id})\n{motivo}", reply_markup=kb)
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
    if getattr(user, "username", None):
        usuarios[user.id]["username"] = user.username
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
                await enviar_seguro(context.bot, ADMIN_ID, f"Para agregar por otros días escribe:\n/agregar {target} DIAS\nEjemplo: /agregar {target} 7\nEjemplo: /agregar {target} 15")
        except Exception as e:
            print(e)
        return
    return

async def agregar_vip(context, target_id, dias, query=None, bc_id=None):
    # Si ya tenia un link anterior, revocarlo para que no se cuele con el viejo
    viejo = vip_activos.get(target_id, {}).get("link")
    if viejo:
        try:
            await context.bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID, invite_link=viejo)
        except Exception:
            pass
    fin = datetime.now() + timedelta(days=dias)
    # LINK BLINDADO: 1 solo uso + vence en 24 horas
    try:
        link_obj = await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID, member_limit=1, expire_date=datetime.now() + timedelta(hours=24), name=f"VIP {target_id} {dias}d")
        texto_link = link_obj.invite_link
        vip_activos[target_id] = {"fin": fin, "link": texto_link}
    except Exception as e:
        print(f"Error link: {e}")
        texto_link = "No se pudo crear el link, agrégalo manual desde el canal."
        vip_activos[target_id] = {"fin": fin, "link": None}
    await enviar_seguro(context.bot, target_id, f"🎉 ¡Listo, amor! Ya eres VIP 🎉\n\nTe agregué por {dias} días 💜\n\nEntra aquí, solo tienes 24 horas para usarlo y es de 1 solo uso:\n{texto_link}\n\nSi se te vence, escribe RENOVAR.", None, disable_web_page_preview=True)
    if query:
        try:
            await query.edit_message_text(f"✅ Agregado {target_id} por {dias} días.\nLink de 1 uso y 24h enviado al cliente.")
        except Exception:
            pass
    try:
        if getattr(context, "job_queue", None):
            # Cancela job viejo si habia
            try:
                jobs = context.job_queue.get_jobs_by_name(f"exp_{target_id}")
                for j in jobs:
                    j.schedule_removal()
            except Exception:
                pass
            context.job_queue.run_once(expirar_vip, when=dias*24*3600, data=target_id, name=f"exp_{target_id}")
    except Exception as e:
        print(e)

async def expirar_vip(context):
    target_id = context.job.data
    link_viejo = vip_activos.get(target_id, {}).get("link")
    try:
        # 1. Revocar el link para que no vuelva a entrar con el mismo
        if link_viejo:
            try:
                await context.bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID, invite_link=link_viejo)
            except Exception as e:
                print(f"No se pudo revocar link: {e}")
        # 2. Sacar y desbanear para poder re-agregar cuando pague de nuevo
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
        await update.message.reply_text(f"✅ Agregado {target} por {dias} días. Link de 1 uso y 24h.")
    except Exception:
        await update.message.reply_text("Uso: /agregar ID DIAS\nEjemplo: /agregar 123456 7")

async def cmd_quitar(update, context):
    if not update.message or update.message.from_user.id != ADMIN_ID:
        return
    try:
        target = int(context.args[0])
        link_viejo = vip_activos.get(target, {}).get("link")
        if link_viejo:
            try:
                await context.bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID, invite_link=link_viejo)
            except Exception:
                pass
        await context.bot.ban_chat_member(chat_id=GROUP_VIP_ID, user_id=target)
        await context.bot.unban_chat_member(chat_id=GROUP_VIP_ID, user_id=target)
        vip_activos.pop(target, None)
        try:
            jobs = context.job_queue.get_jobs_by_name(f"exp_{target}")
            for j in jobs:
                j.schedule_removal()
        except Exception:
            pass
        await update.message.reply_text(f"✅ Quitado {target}. Link revocado, ya no puede volver a entrar con el link viejo.")
    except Exception:
        await update.message.reply_text("Uso: /quitar ID\nEjemplo: /quitar 123456")

async def cmd_aprobar(update, context):
    if not update.message or update.message.from_user.id != ADMIN_ID:
        return
    try:
        target = int(context.args[0])
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ AGREGAR 1 MES - VIP", callback_data=f"agregar_1mes_{target}")], [InlineKeyboardButton("📅 AGREGAR OTROS DÍAS - VIP", callback_data=f"agregar_dias_{target}")]])
        await update.message.reply_text(f"¿Agregar VIP a {target}?", reply_markup=kb)
    except Exception:
        await update.message.reply_text("Uso: /aprobar ID")

async def procesar_texto_cliente(context, uid, nombre, texto, msg_photo, responder_func, es_sticker=False, photo_file_id=None):
    texto_norm = normalizar(texto)
    usuarios.setdefault(uid, {"nombre": nombre, "estado": "menu", "ultimo_tema": "vip"})
    usuarios[uid]["nombre"] = nombre
    if es_sticker:
        usuarios[uid]["ultimo_tema"] = "vip"
        await responder_func(TEXTO_INFO_GENERAL, None)
        return
    # AYUDA GANA SIEMPRE
    if "ayuda" in texto_norm or "ayudar" in texto_norm or "duda" in texto_norm or "pregunta" in texto_norm:
        usuarios[uid]["estado"] = "ayuda"
        await avisar_admin(context, uid, nombre, "🆘 AYUDA", f"usuario: {texto}", photo_file_id=photo_file_id)
        await responder_func(TEXTO_AYUDA_LISTO, None)
        return
    # COMPROBANTE - DIFERENCIA VIP VS TANGA
    if contiene(texto_norm, ["ya pague", "ya pagu", "ya page", "ya pag", "comprobante", "comprovante", "capture", "captura", "ticket", "transferi", "transferencia", "deposite", "pago hecho", "ya deposite"]) or msg_photo:
        ultimo = usuarios[uid].get("ultimo_tema", "vip")
        estado = usuarios[uid].get("estado", "")
        es_tanga = ("tanga" in estado or ultimo == "tanga")
        if es_tanga:
            # TANGA: NO ES VIP, NO SE AGREGA, NO SE USA /aprobar
            await avisar_admin(context, uid, nombre, "🧾 COMPROBANTE - TANGA - NO ES VIP, NO AGREGAR", f"usuario: {texto} - Es de tanga, NO usar /aprobar, lo ve Mich personal", photo_file_id=photo_file_id)
            await responder_func(TEXTO_COMPROBANTE_TANGA, None)
            return
        else:
            # VIP: SI SE AGREGA CON /aprobar
            await avisar_admin(context, uid, nombre, "🧾 COMPROBANTE / YA PAGUÉ - VIP", f"usuario: {texto} - Es VIP. Para agregar usa: /aprobar {uid}", photo_file_id=photo_file_id)
            await responder_func(TEXTO_COMPROBANTE_RECIBIDO, None)
            return
    if "remitly" in texto_norm or "remitli" in texto_norm or "remit" in texto_norm:
        usuarios[uid]["estado"] = "espera_comprobante_remitly"
        await avisar_admin(context, uid, nombre, "💸 " + REM_NOMBRE + " - VIP", f"usuario: {texto} - Quiere el método de pago VIP de {REM_NOMBRE}, entra al chat a enviarle los datos", photo_file_id=photo_file_id)
        await responder_func(TEXTO_REMITLY_INFO, None)
        return
    if contiene(texto_norm, ["encuentro", "vernos", "ver nos", "salir", "cita", "hotel", "motel", "en persona", "videollamada", "video llamada", "videollamadas", "escort", "scort", "servicio", "sexo en vivo", "llamada"]):
        await responder_func(TEXTO_ENCUENTROS, None)
        return
    # TANGAS: se marca como tanga para diferenciar, pero NO se manda pago VIP
    if contiene(texto_norm, ["tanga", "tangas", "panty", "panties", "pantis", "calzon", "ropa interior", "usada", "usadas"]):
        usuarios[uid]["ultimo_tema"] = "tanga"
        usuarios[uid]["estado"] = "tanga"
        await responder_func(TEXTO_TANGAS_INFO, None)
        return
    if contiene(texto_norm, ["pagar", "pagr", "pagoo", "pago", "como pago", "quiero pagar", "quiero pagr", "comprar", "compro", "quiero comprar", "donde pago", "metodos de pago", "metodo de pago", "formas de pago", "como le hago para pagar"]):
        # Si venia de tanga, NO mandar pago VIP, mandar info de tanga
        if usuarios[uid].get("ultimo_tema") == "tanga" or usuarios[uid].get("estado") == "tanga":
            await responder_func(TEXTO_TANGAS_INFO, None)
            return
        usuarios[uid]["ultimo_tema"] = "vip"
        usuarios[uid]["estado"] = "vip"
        await responder_func(TEXTO_PAGOS_MEXICO, None, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        await responder_func(TEXTO_PAGOS_USA, None, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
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
    if not user or user.id == ADMIN_ID:
        return
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu"})
    if getattr(user, "username", None):
        usuarios[user.id]["username"] = user.username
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
    if getattr(user, "username", None):
        usuarios[user.id]["username"] = user.username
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
    app.add_handler(CommandHandler("quitar", cmd_quitar))
    app.add_handler(CommandHandler("aprobar", cmd_aprobar))
    app.add_handler(CallbackQueryHandler(botones))
    app.add_handler(MessageHandler(filters.TEXT | filters.PHOTO | filters.Sticker.ALL, recibir_mensaje))
    print("Bot VIP Directo - Live")
    app.run_polling(allowed_updates=["message", "business_message", "business_connection", "edited_business_message", "callback_query"])

if __name__ == "__main__":
    main()
