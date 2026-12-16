import os
import threading
import unicodedata
import re
from datetime import datetime, timedelta, time as dt_time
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
admin_esperando_dias = {}

CLABE = "014470140190434923"
TARJETA = "4915669550533218"
PP_LINK = "https://www.pay" + "pal.me/soyandiwin"
BANCO_NOMBRE = "Sant" + "ander"
TIENDA_NOMBRE = "OX" + "XO"
REM_NOMBRE = "Rem" + "itly"
PP_NOMBRE = "Pay" + "Pal"
MESES_ES = ["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"]

def formatear_fecha(fecha):
    return f"{fecha.day} de {MESES_ES[fecha.month-1].lower()} de {fecha.year}"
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
def texto_dias(dias):
    if dias == 1:
        return "1 día"
    return f"{dias} días"

def mensaje_ya_eres_vip(dias, fecha_texto, texto_link, es_reenvio=False):
    titulo = "🎉 ¡YUJUU, AMOR! ¡Ya eres VIP! 😈💋"
    if es_reenvio:
        titulo = "🎉 ¡YUJUU, AMOR! ¡Aquí tienes tu nuevo enlace! 😈💋"
    return f"""{titulo}

💕 Tienes {texto_dias(dias)} para disfrutar de todo mi contenido exclusivo.

📅 Tu VIP vence el {fecha_texto}.

👇 ¡Aquí tienes tu enlace para entrar a mi Grupo VIP!

🔗 {texto_link}

⚠️ IMPORTANTE:

* El enlace solo se puede utilizar UNA SOLA VEZ.
* Tienes 24 horas para utilizarlo.
* Si el enlace vence, escribe “LINK” para solicitar uno nuevo.

💜 ¡Disfruta mucho tu estancia en mi VIP, amor! 😘🎀

Mich Ivy 💋"""

TEXTO_INFO_GENERAL = "💕 ¡Holaaa, amor! 💕\n\n🎀 GRUPO VIP — $200 MXN / $15 USD\n🌸 Acceso por 1 mes.\n\n¿Qué incluye mi Grupo VIP? ⭐️\n\n💋 Videos de sexo oral\n🍑 Videos de sexo anal\n🔥 Videos cogiendo\n💕 Videos de colaboraciones\n🎀 Fotos en lencería\n❤️‍🔥 Fotos sin censura\n🔴 Lives en vivo\n\n✨ ¡Y MUCHO MÁS!\n\n😍 Más de 100 videos y 400 fotografías disponibles para disfrutar.\n\n💎 Contenido exclusivo y actualizaciones constantes para que siempre tengas algo nuevo que ver.\n\n━━━━━━━━━━━━━━\n\n💌 ¿QUIERES UNIRTE?\n\n👉 Escribe la palabra “PAGAR” para recibir mis métodos de pago. 💖\n\n💋 ¡Te espero en mi VIP! 💕"
TEXTO_PAGOS_MEXICO = "💖 ¡MÉTODOS DE PAGO - MÉXICO! 💖\n\nSolo para Grupo VIP, amor. 💋\n\n━━━━━━━━━━━━━━\n\n💳 1. TRANSFERENCIA\n\n🏦 Banco: " + BANCO_NOMBRE + "\n👤 Beneficiario: Michelle Heras\n📝 Concepto: Tu usuario de Telegram\n\n🔢 CLABE - Toca para copiar:\n<code>" + CLABE + "</code>\n\n💰 Grupo VIP: $200 MXN\n\n━━━━━━━━━━━━━━\n\n📍 2. EFECTIVO EN " + TIENDA_NOMBRE + "\n\n🔢 Tarjeta - Toca para copiar:\n<code>" + TARJETA + "</code>\n\n💰 Grupo VIP: $200 MXN"
TEXTO_PAGOS_USA = "🇺🇸 MÉTODOS DE PAGO - USA\n\nSolo para Grupo VIP.\n\n━━━━━━━━━━━━━━\n\n💸 1. " + REM_NOMBRE + "\n\nEscribe la palabra " + REM_NOMBRE + " y Mich Ivy te pasa personalmente los datos.\n\n💰 Grupo VIP: $15 USD\n\n━━━━━━━━━━━━━━\n\n💳 2. " + PP_NOMBRE + "\n\n🔗 " + PP_LINK + "\n\n💰 Grupo VIP: $17 USD\n\n✨ Precios finales con comisión incluida.\n\n━━━━━━━━━━━━━━\n\n💌 DESPUÉS DE PAGAR:\n\n1. 💖 Escribe “YA PAGUÉ”\n2. 📸 Manda foto de tu comprobante aquí mismo\n3. 🎀 Espera la confirmación\n\n💋 Gracias por apoyar mi contenido, amor."
TEXTO_RENOVAR_CLIENTE = "💕 ¡Claro que sí, amor! ¡Vamos a renovar tu VIP! 💖\n\nTe mando de nuevo mis métodos de pago, es lo mismo que la primera vez. 🎀\n\nDespués de pagar, manda tu comprobante aquí mismo y Mich te vuelve a agregar. 💋"
TEXTO_LINK_CLIENTE = "💕 ¡Claro que sí, amor! 💖\n\nYa le avisé a Mich Ivy que se te venció tu enlace sin usarlo. 🎀\n\n✨ En breve te manda uno nuevo, no tienes que pagar otra vez porque tú ya pagaste.\n\n💋 ¡Gracias por avisarme!"
TEXTO_MENU_REINTEGRACION = "💕 ¡Holaaa, amor! 💖\n\nSoy el asistente virtual de Mich Ivy 🎀 Estoy aquí para ayudarte y hacer todo más fácil.\n\n✨ ¿QUÉ INFORMACIÓN BUSCAS?\n\n💎 “Información VIP”\nPara conocer todo lo que incluye mi Grupo VIP, precios y contenido exclusivo.\n\n💳 “Pagar”\nPara consultar mis métodos de pago del Grupo VIP y obtener los datos para realizar tu compra.\n\n🔄 “Renovar”\nSi ya fuiste VIP y se te venció tu mes, escribe RENOVAR para volver a entrar.\n\n🔗 “Link”\nSi ya pagaste pero se te venció tu enlace sin usarlo, escribe LINK para que te mandemos uno nuevo.\n\n💌 “Ayuda + tu pregunta”\n¿Tienes alguna otra duda, necesitas atención personalizada o quieres tratar algún asunto diferente?\n\n📝 Ejemplo: “Ayuda, ¿puedo comprar contenido individual?”\n\n💕 Escribe tu pregunta y Mich Ivy te responderá personalmente en cuanto esté disponible.\n\n━━━━━━━━━━━━━━\n\n😘 ¡Gracias por escribirme, amor!\n\n🎀 Mich Ivy te espera. 💖"
TEXTO_AYUDA_LISTO = "💕 ¡Listo, amor! 💖\n\nMich Ivy ya fue notificada de tu pregunta y te responderá personalmente en cuanto esté disponible. 🎀\n\n✨ Gracias por tu paciencia y por esperar un poquito.\n\n💋 ¡En breve estaremos contigo!"
TEXTO_ENCUENTROS = "💕 ¡Hola, amor! 💖\n\nGracias por tu interés, pero quiero aclararte que:\n\n🚫 No realizo encuentros personales.\n🚫 No ofrezco servicios de escort.\n🚫 No realizo videollamadas.\n\n🎀 Mi contenido es exclusivamente digital y está disponible a través de mi Grupo VIP.\n\n¡Gracias por comprenderlo! 💋💕"
TEXTO_REMITLY_INFO = "💕 ¡Perfecto, amor! 💖\n\nMich Ivy ya recibió tu solicitud. 🎀\n\n💸 En breve te enviará personalmente los datos necesarios para realizar tu pago a través de " + REM_NOMBRE + ".\n\n✨ ¡Gracias por tu paciencia! 💋"
TEXTO_TANGAS_INFO = "🎀 ¡Claro que sí, amor! 💕\n\nLo de las tanguitas lo ve Mich Ivy personalmente, no es por el Grupo VIP.\n\n💌 Escríbele a Mich con tu pregunta y ella te atiende, te muestra las disponibles y te pasa los datos de envío.\n\n✨ Si lo que quieres es entrar al Grupo VIP, escribe “PAGAR” y te mando los métodos de pago del VIP."
TEXTO_COMPROBANTE_RECIBIDO = "💕 ¡Comprobante recibido, amor! 💖\n\nTu pago ha sido recibido correctamente. 🎀\n\n✨ En breve, Mich Ivy te agregará personalmente al Grupo VIP para que puedas disfrutar de todo el contenido exclusivo. 😈💋\n\n¡Gracias por tu compra! 💕"
TEXTO_COMPROBANTE_TANGA = "💕 ¡Comprobante recibido, amor! 💖\n\nMich Ivy ya lo recibió. 🎀\n\n✨ Ella te va a atender personalmente para lo de tu pedido, no es por el Grupo VIP.\n\n¡Gracias, amor! 💋"
TEXTO_VENCIDO = "¡Holiii, amor! 💕\n\nTu suscripción VIP ha vencido. 🥺\n\n¿Te gustaría volver a disfrutar de mi contenido exclusivo? 💋\n\n👉 Escribe “RENOVAR” y vuelve a entrar a mi Grupo VIP. 🎀"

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
        print(f"No se pudo obtener username: {e}")
    return None

async def avisar_admin(context, user_id, nombre, motivo, texto_cliente, photo_file_id=None, es_vip_pago=False, es_link=False):
    try:
        username = await obtener_username(context, user_id)
        if username:
            url_chat = f"https://t.me/{username}"
            linea_usuario = f"👤 {nombre} (@{username}) (ID: {user_id})"
            boton_chat = InlineKeyboardButton("💬 ABRIR CHAT", url=url_chat)
        else:
            url_perfil = f"tg://user?id={user_id}"
            linea_usuario = f"👤 {nombre} (ID: {user_id})"
            boton_chat = InlineKeyboardButton("👤 VER PERFIL", url=url_perfil)
        if es_link:
            kb = InlineKeyboardMarkup([[boton_chat],[InlineKeyboardButton("🔗 REENVIAR LINK - VIP", callback_data=f"reenviar_link_{user_id}")],[InlineKeyboardButton("✅ AGREGAR 1 MES - VIP", callback_data=f"agregar_1mes_{user_id}")]])
            texto_final = f"🔔 {motivo}\n\n{linea_usuario}\n💬 {texto_cliente}"
            await enviar_seguro(context.bot, ADMIN_ID, texto_final, kb)
            return
        if es_vip_pago:
            kb = InlineKeyboardMarkup([[boton_chat],[InlineKeyboardButton("✅ AGREGAR 1 MES - VIP", callback_data=f"agregar_1mes_{user_id}")],[InlineKeyboardButton("📅 AGREGAR OTROS DÍAS - VIP", callback_data=f"agregar_dias_{user_id}")]])
            texto_final = f"🔔 {motivo}\n\n{linea_usuario}\n💬 {texto_cliente}"
            if photo_file_id:
                try:
                    await context.bot.send_photo(chat_id=ADMIN_ID, photo=photo_file_id, caption=texto_final, reply_markup=kb)
                    return
                except Exception as e:
                    print(f"Error foto VIP: {e}")
                    await enviar_seguro(context.bot, ADMIN_ID, texto_final, kb)
                    return
            await enviar_seguro(context.bot, ADMIN_ID, texto_final, kb)
        else:
            texto_final = f"🔔 {motivo}\n\n{linea_usuario}\n💬 {texto_cliente}"
            if photo_file_id:
                try:
                    await context.bot.send_photo(chat_id=ADMIN_ID, photo=photo_file_id, caption=texto_final)
                    return
                except Exception:
                    pass
            await enviar_seguro(context.bot, ADMIN_ID, texto_final, None)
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

async def cmd_id(update, context):
    if not update.message:
        return
    u = update.message.from_user
    await update.message.reply_text(f"Tu ID es: {u.id}\nTu usuario es: @{u.username if u.username else 'sin usuario'}\nTu nombre es: {u.first_name}")

async def cmd_renovar(update, context):
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if user.id == ADMIN_ID:
        await msg.reply_text("Uso para cliente.")
        return
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "vip", "ultimo_tema": "vip"})
    usuarios[user.id]["nombre"] = user.first_name
    if getattr(user, "username", None):
        usuarios[user.id]["username"] = user.username
    await avisar_admin(context, user.id, user.first_name, "🔄 QUIERE RENOVAR - VIP", "usuario: /renovar", es_vip_pago=True)
    await msg.reply_text(TEXTO_RENOVAR_CLIENTE)
    await msg.reply_text(TEXTO_PAGOS_MEXICO, parse_mode=ParseMode.HTML)
    await msg.reply_text(TEXTO_PAGOS_USA, parse_mode=ParseMode.HTML)

async def cmd_link(update, context):
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if user.id == ADMIN_ID:
        await msg.reply_text("Uso para cliente.")
        return
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "vip_link", "ultimo_tema": "vip"})
    usuarios[user.id]["nombre"] = user.first_name
    if getattr(user, "username", None):
        usuarios[user.id]["username"] = user.username
    await avisar_admin(context, user.id, user.first_name, "🔗 LINK VENCIDO - REENVIAR ACCESO - YA PAGÓ", "usuario: /link", es_link=True)
    await msg.reply_text(TEXTO_LINK_CLIENTE)

async def botones(update, context):
    q = update.callback_query
    if not q:
        return
    try:
        await q.answer("Procesando...", show_alert=False)
    except Exception:
        pass
    data = q.data or ""
    print(f"CALLBACK: {data} de {q.from_user.id} chat {q.message.chat_id}")
    if data.startswith("reenviar_link_"):
        try:
            target = int(data[len("reenviar_link_"):])
            await reenviar_link_vip(context, target, q)
        except Exception as e:
            await enviar_seguro(context.bot, q.message.chat_id, f"❌ Error reenviar: {e}")
        return
    if data.startswith("agregar_dias_"):
        try:
            target = int(data[len("agregar_dias_"):])
        except Exception:
            return
        admin_esperando_dias.clear()
        admin_esperando_dias["target"] = target
        admin_esperando_dias["chat"] = q.message.chat_id
        admin_esperando_dias["user"] = q.from_user.id
        await enviar_seguro(context.bot, q.message.chat_id, f"📅 ¿Por cuántos días quieres agregar a {target}?\n\n✍️ Escríbeme SOLO el número:\n\n❌ Si te equivocaste escribe CANCELAR", None)
        return
    if data.startswith("agregar_1mes_"):
        try:
            target = int(data[len("agregar_1mes_"):])
            await agregar_vip(context, target, 30, q, None)
        except Exception as e:
            await enviar_seguro(context.bot, q.message.chat_id, f"❌ Error 1 mes: {e}")
        return

async def agregar_vip(context, target_id, dias, query=None, bc_id=None):
    viejo = vip_activos.get(target_id, {}).get("link")
    if viejo:
        try:
            await context.bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID, invite_link=viejo)
        except Exception:
            pass
    fin = datetime.now() + timedelta(days=dias)
    fecha_texto = formatear_fecha(fin)
    error_link = None
    try:
        link_obj = await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID, member_limit=1, expire_date=datetime.now() + timedelta(hours=24), name=f"VIP {target_id} {dias}d")
        texto_link = link_obj.invite_link
        vip_activos[target_id] = {"fin": fin, "link": texto_link, "dias": dias}
    except Exception as e:
        print(f"Error link: {e}")
        error_link = str(e)
        texto_link = "No se pudo crear el link, agrégalo manual desde el canal. Revisa que el bot sea ADMIN del grupo VIP con permiso de invitar."
        vip_activos[target_id] = {"fin": fin, "link": None, "dias": dias}
    mensaje_cliente = mensaje_ya_eres_vip(dias, fecha_texto, texto_link, es_reenvio=False)
    await enviar_seguro(context.bot, target_id, mensaje_cliente, None, disable_web_page_preview=True)
    texto_confirm = f"✅ Agregado {target_id} por {texto_dias(dias)}.\n📅 Termina: {fecha_texto}\n🔗 acceso enviado"
    if error_link:
        texto_confirm += f"\n⚠️ OJO link falló: {error_link}"
    chat_destino = ADMIN_ID
    if query and query.message:
        chat_destino = query.message.chat_id
        try:
            if getattr(query.message, "photo", None):
                try:
                    await query.edit_message_caption(caption=texto_confirm, reply_markup=None)
                except Exception as e:
                    print(f"edit caption fallo: {e}")
            else:
                try:
                    await query.edit_message_text(texto_confirm)
                except Exception as e:
                    print(f"edit text fallo: {e}")
        except Exception as e:
            print(f"edit fallo: {e}")
    await enviar_seguro(context.bot, chat_destino, texto_confirm, None)
    if chat_destino != ADMIN_ID:
        await enviar_seguro(context.bot, ADMIN_ID, texto_confirm, None)
    try:
        if getattr(context, "job_queue", None):
            try:
                jobs = context.job_queue.get_jobs_by_name(f"exp_{target_id}")
                for j in jobs:
                    j.schedule_removal()
            except Exception:
                pass
            context.job_queue.run_once(expirar_vip, when=dias*24*3600, data=target_id, name=f"exp_{target_id}")
    except Exception as e:
        print(e)

async def reenviar_link_vip(context, target_id, query=None):
    datos = vip_activos.get(target_id)
    if not datos:
        try:
            link_obj = await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID, member_limit=1, expire_date=datetime.now() + timedelta(hours=24), name=f"REENVIO {target_id}")
            texto_link = link_obj.invite_link
        except Exception as e:
            await enviar_seguro(context.bot, ADMIN_ID, f"❌ No pude reenviar link a {target_id}: {e}", None)
            return
        await enviar_seguro(context.bot, target_id, f"🎉 ¡YUJUU, AMOR! ¡Aquí tienes tu nuevo enlace! 😈💋\n\n👇 ¡Aquí tienes tu enlace para entrar a mi Grupo VIP!\n\n🔗 {texto_link}\n\n⚠️ IMPORTANTE:\n\n* El enlace solo se puede utilizar UNA SOLA VEZ.\n* Tienes 24 horas para utilizarlo.\n* Si el enlace vence, escribe “LINK” para solicitar uno nuevo.\n\n💜 ¡Disfruta mucho tu estancia en mi VIP, amor! 😘🎀\n\nMich Ivy 💋", None, disable_web_page_preview=True)
        await enviar_seguro(context.bot, ADMIN_ID, f"✅ Reenviado link a {target_id} (sin fecha guardada, bot reiniciado).", None)
        return
    fin = datos.get("fin")
    dias = datos.get("dias", 30)
    viejo = datos.get("link")
    if viejo:
        try:
            await context.bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID, invite_link=viejo)
        except Exception:
            pass
    fecha_texto = formatear_fecha(fin) if fin else "fecha guardada"
    try:
        link_obj = await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID, member_limit=1, expire_date=datetime.now() + timedelta(hours=24), name=f"REENVIO {target_id}")
        texto_link = link_obj.invite_link
        vip_activos[target_id]["link"] = texto_link
    except Exception as e:
        await enviar_seguro(context.bot, ADMIN_ID, f"❌ No pude reenviar link a {target_id}: {e}", None)
        return
    mensaje_cliente = mensaje_ya_eres_vip(dias, fecha_texto, texto_link, es_reenvio=True)
    await enviar_seguro(context.bot, target_id, mensaje_cliente, None, disable_web_page_preview=True)
    texto_confirm = f"✅ Reenviado link a {target_id}.\n📅 Su VIP sigue venciendo el: {fecha_texto}\n🔗 nuevo acceso enviado - NO se le cobró de nuevo"
    chat_destino = ADMIN_ID
    if query and query.message:
        chat_destino = query.message.chat_id
        try:
            if getattr(query.message, "photo", None):
                try:
                    await query.edit_message_caption(caption=texto_confirm, reply_markup=None)
                except Exception:
                    pass
            else:
                try:
                    await query.edit_message_text(texto_confirm)
                except Exception:
                    pass
        except Exception:
            pass
    await enviar_seguro(context.bot, chat_destino, texto_confirm, None)
    if chat_destino != ADMIN_ID:
        await enviar_seguro(context.bot, ADMIN_ID, texto_confirm, None)

async def hacer_vencimiento(context_bot, target_id):
    datos = vip_activos.get(target_id)
    if not datos:
        return
    link_viejo = datos.get("link")
    try:
        if link_viejo:
            try:
                await context_bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID, invite_link=link_viejo)
            except Exception as e:
                print(f"No revocar: {e}")
        try:
            await context_bot.ban_chat_member(chat_id=GROUP_VIP_ID, user_id=target_id)
        except Exception as e:
            print(f"Ban: {e}")
        try:
            await context_bot.unban_chat_member(chat_id=GROUP_VIP_ID, user_id=target_id)
        except Exception as e:
            print(f"Unban: {e}")
        await enviar_seguro(context_bot, target_id, TEXTO_VENCIDO, None)
        await enviar_seguro(context_bot, ADMIN_ID, f"⏰ VIP vencido de {target_id}.\nLink revocado y eliminado del grupo.", None)
        vip_activos.pop(target_id, None)
    except Exception as e:
        print(f"Error vencimiento: {e}")

async def expirar_vip(context):
    await hacer_vencimiento(context.bot, context.job.data)

async def revision_diaria(context):
    ahora = datetime.now()
    for uid, datos in list(vip_activos.items()):
        try:
            if ahora >= datos.get("fin"):
                await hacer_vencimiento(context.bot, uid)
        except Exception:
            pass

async def cmd_agregar(update, context):
    if not update.message:
        return
    texto_completo = (update.message.text or "").strip()
    args = context.args
    if not args and texto_completo:
        partes = texto_completo.split()
        if len(partes) >= 3:
            args = partes[1:]
    try:
        target = int(args[0])
        dias = int(args[1])
        if dias <= 0 or dias > 365:
            await update.message.reply_text("Los días deben ser entre 1 y 365. Ejemplo: /agregar 123456 6")
            return
        admin_esperando_dias.clear()
        await agregar_vip(context, target, dias, None)
    except Exception:
        await update.message.reply_text("Uso: /agregar ID DIAS\nEjemplo: /agregar 123456 6\nEjemplo: /agregar 8864303511 20")

async def cmd_quitar(update, context):
    if not update.message:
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
        await update.message.reply_text(f"✅ Quitado {target}. Link revocado.")
    except Exception:
        await update.message.reply_text("Uso: /quitar ID")

async def cmd_aprobar(update, context):
    if not update.message:
        return
    try:
        target = int(context.args[0])
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ AGREGAR 1 MES - VIP", callback_data=f"agregar_1mes_{target}")], [InlineKeyboardButton("📅 AGREGAR OTROS DÍAS - VIP", callback_data=f"agregar_dias_{target}")], [InlineKeyboardButton("🔗 REENVIAR LINK - VIP", callback_data=f"reenviar_link_{target}")]])
        await update.message.reply_text(f"¿Agregar VIP a {target}?", reply_markup=kb)
    except Exception:
        await update.message.reply_text("Uso: /aprobar ID")

async def procesar_texto_cliente(context, uid, nombre, texto, msg_photo, responder_func, es_sticker=False, photo_file_id=None):
    texto_norm = normalizar(texto)
    usuarios.setdefault(uid, {"nombre": nombre, "estado": "menu", "ultimo_tema": "vip"})
    usuarios[uid]["nombre"] = nombre
    if es_sticker:
        await responder_func(TEXTO_INFO_GENERAL, None)
        return
    if "ayuda" in texto_norm or "ayudar" in texto_norm or "duda" in texto_norm or "pregunta" in texto_norm:
        usuarios[uid]["estado"] = "ayuda"
        await avisar_admin(context, uid, nombre, "🆘 AYUDA", f"usuario: {texto}", photo_file_id=photo_file_id, es_vip_pago=False)
        await responder_func(TEXTO_AYUDA_LISTO, None)
        return
    if contiene(texto_norm, ["ya pague", "ya pagu", "ya page", "ya pag", "comprobante", "comprovante", "capture", "captura", "ticket", "transferi", "transferencia", "deposite", "pago hecho", "ya deposite"]) or msg_photo:
        ultimo = usuarios[uid].get("ultimo_tema", "vip")
        estado = usuarios[uid].get("estado", "")
        es_tanga = ("tanga" in estado or ultimo == "tanga")
        if es_tanga:
            await avisar_admin(context, uid, nombre, "🧾 COMPROBANTE - TANGA - NO ES VIP, NO AGREGAR", f"usuario: {texto} - Es de tanga, NO usar /aprobar", photo_file_id=photo_file_id, es_vip_pago=False)
            await responder_func(TEXTO_COMPROBANTE_TANGA, None)
            return
        else:
            await avisar_admin(context, uid, nombre, "🧾 COMPROBANTE / YA PAGUÉ - VIP", f"usuario: {texto}", photo_file_id=photo_file_id, es_vip_pago=True)
            await responder_func(TEXTO_COMPROBANTE_RECIBIDO, None)
            return
    if texto_norm == "link" or contiene(texto_norm, ["se me vencio el link", "vencido el link", "vencio mi link", "vencio el link", "no me sirve el link", "link vencido", "se vencio mi enlace", "mi link vencio", "quiero otro link", "otro link", "link nuevo", "no pude entrar link"]):
        usuarios[uid]["ultimo_tema"] = "vip"
        usuarios[uid]["estado"] = "vip_link"
        await avisar_admin(context, uid, nombre, "🔗 LINK VENCIDO - REENVIAR ACCESO - YA PAGÓ", f"usuario: {texto} - Se le venció su enlace sin usarlo.", photo_file_id=photo_file_id, es_link=True)
        await responder_func(TEXTO_LINK_CLIENTE, None)
        return
    if contiene(texto_norm, ["renovar", "renovacion", "renovo", "renue", "quiero renovar", "renovar vip"]):
        usuarios[uid]["ultimo_tema"] = "vip"
        usuarios[uid]["estado"] = "vip_renovar"
        await avisar_admin(context, uid, nombre, "🔄 QUIERE RENOVAR - VIP", f"usuario: {texto} - Quiere renovar su suscripción.", photo_file_id=photo_file_id, es_vip_pago=True)
        await responder_func(TEXTO_RENOVAR_CLIENTE, None)
        await responder_func(TEXTO_PAGOS_MEXICO, None, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        await responder_func(TEXTO_PAGOS_USA, None, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        return
    if "remitly" in texto_norm or "remitli" in texto_norm or "remit" in texto_norm:
        usuarios[uid]["estado"] = "espera_comprobante_remitly"
        await avisar_admin(context, uid, nombre, "💸 " + REM_NOMBRE + " - VIP", f"usuario: {texto}", photo_file_id=photo_file_id, es_vip_pago=False)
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
    await responder_func(TEXTO_MENU_REINTEGRACION, None)
    return

# --- FUNCIÓN ÚNICA PARA ADMIN: LA USAN LOS 2 TIPOS DE MENSAJE ---
async def manejar_mensaje_admin(context, user, chat_id, texto_raw, reply_to_text, responder_directo):
    texto_norm = normalizar(texto_raw)
    print(f"ADMIN MSG de {user.id} chat {chat_id} esperando={admin_esperando_dias} texto={texto_raw!r}")
    if texto_norm == "cancelar":
        if admin_esperando_dias.get("target"):
            admin_esperando_dias.clear()
            await responder_directo("❌ Cancelado. No se agregó a nadie.")
        else:
            await responder_directo("❌ Cancelado. No había nadie esperando días.")
        return True
    if texto_raw.lower().startswith("/agregar"):
        partes = texto_raw.split()
        try:
            target = int(partes[1]); dias = int(partes[2])
            if dias <= 0 or dias > 365:
                await responder_directo("Los días deben ser entre 1 y 365. Ejemplo: /agregar 8864303511 6")
                return True
            admin_esperando_dias.clear()
            await agregar_vip(context, target, dias, None)
            return True
        except Exception:
            await responder_directo("Uso: /agregar ID DIAS\nEjemplo: /agregar 8864303511 6")
            return True
    if texto_raw.lower().startswith("/quitar"):
        try:
            target = int(texto_raw.split()[1])
            await context.bot.ban_chat_member(chat_id=GROUP_VIP_ID, user_id=target)
            await context.bot.unban_chat_member(chat_id=GROUP_VIP_ID, user_id=target)
            vip_activos.pop(target, None)
            await responder_directo(f"✅ Quitado {target}")
            return True
        except Exception:
            pass
    target_por_respuesta = None
    if reply_to_text:
        m = re.search(r"agregar a\s*(\d+)", reply_to_text)
        if m:
            try:
                target_por_respuesta = int(m.group(1))
            except Exception:
                target_por_respuesta = None
    target_esperando = admin_esperando_dias.get("target") or target_por_respuesta
    if target_esperando:
        if texto_raw.strip().isdigit():
            dias = int(texto_raw.strip())
            if dias <= 0 or dias > 365:
                await responder_directo(f"⚠️ Ese número no es válido.\n\nEscríbeme SOLO un número entre 1 y 365, por ejemplo 6 o 20.\n\nO escribe CANCELAR si te equivocaste.")
                if not admin_esperando_dias.get("target"):
                    admin_esperando_dias["target"] = target_esperando
                    admin_esperando_dias["chat"] = chat_id
                return True
            admin_esperando_dias.clear()
            await agregar_vip(context, target_esperando, dias, None)
            return True
        else:
            await responder_directo(f"⚠️ Ese número no es válido.\n\nEscríbeme SOLO el número, por ejemplo 6 o 20, sin letras ni puntos.\n\nPara {target_esperando} sigo esperando.\n\nO escribe CANCELAR si te equivocaste.")
            if not admin_esperando_dias.get("target"):
                admin_esperando_dias["target"] = target_esperando
                admin_esperando_dias["chat"] = chat_id
            return True
    if texto_raw.strip().isdigit():
        await responder_directo("No estoy esperando días para nadie.\n\nPícale primero a AGREGAR OTROS DÍAS en el comprobante y luego escríbeme el número.\n\nO usa directo: /agregar ID DIAS\nEjemplo: /agregar 8864303511 6")
        return True
    return False

async def recibir_mensaje(update, context):
    msg = update.message
    if not msg or getattr(msg.chat, "type", "") != "private":
        return
    user = msg.from_user
    if not user:
        return
    es_admin = (user.id == ADMIN_ID or msg.chat_id == ADMIN_ID or admin_esperando_dias.get("chat") == msg.chat_id or admin_esperando_dias.get("user") == user.id)
    if es_admin:
        texto_raw = (getattr(msg, "text", "") or "").strip()
        reply_txt = ""
        rm = getattr(msg, "reply_to_message", None)
        if rm:
            reply_txt = getattr(rm, "text", "") or getattr(rm, "caption", "") or ""
        async def resp(t):
            await msg.reply_text(t)
        await manejar_mensaje_admin(context, user, msg.chat_id, texto_raw, reply_txt, resp)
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
    if not user:
        return
    bc_id = getattr(bm, "business_connection_id", None)
    # --- ARREGLO CLAVE: YA NO IGNORAMOS AL ADMIN AQUÍ ---
    # Si eres tú quien le escribe al bot, también se procesa como admin
    es_admin_b = (user.id == ADMIN_ID or admin_esperando_dias.get("user") == user.id or admin_esperando_dias.get("chat") == getattr(bm, "chat_id", None))
    # En Business, el chat_id del mensaje es el del cliente, pero si el remitente eres tú, lo tratamos como admin
    if es_admin_b:
        texto_raw = (getattr(bm, "text", "") or getattr(bm, "caption", "") or "").strip()
        reply_txt = ""
        rm = getattr(bm, "reply_to_message", None)
        if rm:
            reply_txt = getattr(rm, "text", "") or getattr(rm, "caption", "") or ""
        async def resp_admin(t):
            try:
                await context.bot.send_message(chat_id=ADMIN_ID, text=t)
            except Exception as e:
                print(f"Error resp admin business: {e}")
        await manejar_mensaje_admin(context, user, ADMIN_ID, texto_raw, reply_txt, resp_admin)
        return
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
    app.add_handler(CallbackQueryHandler(botones))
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
    app.add_handler(CommandHandler("id", cmd_id))
    app.add_handler(CommandHandler("renovar", cmd_renovar))
    app.add_handler(CommandHandler("link", cmd_link))
    app.add_handler(CommandHandler("agregar", cmd_agregar))
    app.add_handler(CommandHandler("quitar", cmd_quitar))
    app.add_handler(CommandHandler("aprobar", cmd_aprobar))
    app.add_handler(MessageHandler(filters.TEXT | filters.PHOTO | filters.Sticker.ALL, recibir_mensaje))
    try:
        if getattr(app, "job_queue", None):
            app.job_queue.run_daily(revision_diaria, time=dt_time(hour=6, minute=0, second=0), name="revision_diaria")
    except Exception as e:
        print(f"No revision: {e}")
    print("Bot VIP Directo - Live")
    app.run_polling(allowed_updates=["message", "business_message", "business_connection", "edited_business_message", "callback_query"])

if __name__ == "__main__":
    main()
