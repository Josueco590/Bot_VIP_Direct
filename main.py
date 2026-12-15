import os
import threading
import json
import unicodedata
from datetime import datetime, timedelta
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters, TypeHandler

BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = 8737553272
GROUP_VIP_ID = -1002176820843
try:
    HISTORIAL_CHAT_ID = int(os.environ.get("HISTORIAL_CHAT_ID", "8737553272"))
except:
    HISTORIAL_CHAT_ID = 8737553272

usuarios = {}
historial = []
historial_chat = {}
log_msg_id = {}
ultimo_texto_log = {}
actualizando = set()
esperando_dias = set()
app_flask = Flask(__name__)

@app_flask.route("/")
def index():
    return "Bot VIP Directo Activo", 200

def guardar():
    try:
        with open("datos.json", "w") as f:
            json.dump({"usuarios": usuarios, "historial": historial, "historial_chat": historial_chat, "log_msg_id": log_msg_id}, f)
    except:
        pass

def cargar():
    global usuarios, historial, historial_chat, log_msg_id
    try:
        with open("datos.json") as f:
            d = json.load(f)
            usuarios = d.get("usuarios", {})
            historial = d.get("historial", [])
            historial_chat = d.get("historial_chat", {})
            log_msg_id = d.get("log_msg_id", {})
    except:
        pass

def limpiar(texto):
    try:
        texto = (texto or "").lower()
        texto = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
        return texto
    except:
        return ""

def contiene(texto, palabras):
    t = limpiar(texto)
    for p in palabras:
        if limpiar(p) in t:
            return True
    return False

MENU_VIP = """🤖 HOLA, SOY EL BOT DE MICH IVY 🤖

Yo NO soy Mich, soy su BOT para que COMPRES rápido.

Aquí NO se platica, aquí se COMPRA. 💋

¿QUÉ QUIERES COMPRAR HOY?

1. 💎 GRUPO VIP - $200 MXN / $15 USD
Escribe: PAGAR

2. 🎀 TANGAS USADAS - $900 MXN / $130 USD
Escribe: TANGAS

3. 🔄 YA FUISTE VIP Y QUIERES VOLVER
Escribe: RENOVAR

4. 💬 ¿OTRA DUDA? ¿QUIERES HABLAR CON MICH?
Escribe: AYUDA + tu pregunta
Ejemplo: AYUDA puedo comprar contenido individual?

---
⚠️ NO HAGO ENCUENTROS
⚠️ NO HAGO VIDEOLLAMADAS
Solo contenido digital.

👇 Escribe PAGAR para empezar a comprar 👇

━━━━━━━━━━━━━━

💕 ¡Holaaa, amor! 💕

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

━━━━━━━━━━━━━━

🔄 ¿QUIERES VOLVER A MI GRUPO VIP? 💕

¿Ya fuiste parte de mi VIP y quieres regresar para disfrutar nuevamente de todo mi contenido exclusivo? 😈💋

👉 Escribe “RENOVAR” para recibir la información y volver a tener acceso. 🎀

━━━━━━━━━━━━━━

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
🔢 CLABE:
<code>014470140190434923</code>
👤 Beneficiario: Michelle Heras
📝 Concepto: Tu nombre de usuario de Telegram.

💰 Precio Grupo VIP: $200 MXN

📍 2. PAGO EN EFECTIVO — 【entity-OXXO¦canonical_name=OXXO】

💳 Número de tarjeta:
<code>4915669550533218</code>

💰 Precio Grupo VIP: $200 MXN

━━━━━━━━━━━━━━

🇺🇸 MÉTODOS DE PAGO — USA

💸 1. 【entity-REMITLY¦canonical_name=Remitly】

💕 Escribe la palabra 【entity-REMITLY¦canonical_name=Remitly】 y Mich Ivy te proporcionará personalmente los datos para realizar tu pago.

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

MENU_TANGAS = """🎀 ¡CLARO QUE SÍ, AMOR! 😈💕

Mis tanguitas, claro que son usadas por mí. Duermo con ellas para que se mojen y conserven ese aroma tan rico y especial que sé que te encantará. 💦💋

✨ ¿CÓMO REALIZAR TU COMPRA?

💳 1. Realiza tu pago.

📸 2. Una vez realizado, escribe “YA PAGUÉ” y envíame tu comprobante.

👙 3. Mich Ivy te atenderá personalmente, te mostrará las tanguitas disponibles para que puedas elegir tu favorita.

📦 4. Te solicitará tus datos de envío para hacerte llegar tu paquete hasta tu domicilio o para recogerlo en una paquetería cercana.

💕 ¡Elige tu favorita y recibe un paquetito muy especial de Mich Ivy! 😘🎀

📦 ¡Envío incluido!

💰 México: $900 MXN
💰 USA: $130 USD / 【entity-PayPal¦canonical_name=PAYPAL】 $140 USD

👉 Escribe PAGAR para recibir los métodos de pago."""

MENU_AYUDA_GENERAL = """💕 ¡Holaaa, amor! 💖

Soy el asistente virtual de Mich Ivy 🎀 Estoy aquí para ayudarte y hacer todo más fácil.

✨ ¿QUÉ INFORMACIÓN BUSCAS?

💎 “Información VIP”
Para conocer todo lo que incluye mi Grupo VIP, precios y contenido exclusivo.

💳 “Pagar”
Para consultar mis métodos de pago y obtener los datos para realizar tu compra.

🔄 “Renovar”
Si ya fuiste VIP y quieres volver.

🎀 “Tangas”
Para comprar tanguitas usadas.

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

MENU_REMITLY_CLIENTE = """💕 ¡Perfecto, amor! 💖

Mich Ivy ya recibió tu solicitud. 🎀

💸 En breve te enviará personalmente los datos necesarios para realizar tu pago a través de 【entity-Remitly¦canonical_name=Remitly】.

✨ ¡Gracias por tu paciencia! 💋"""

MENU_NO_ENCUENTROS = """💕 ¡Hola, amor! 💖

Gracias por tu interés, pero quiero aclararte que:

🚫 No realizo encuentros personales.
🚫 No ofrezco servicios de escort.
🚫 No realizo videollamadas.

🎀 Mi contenido es exclusivamente digital y está disponible a través de mi Grupo VIP.

¡Gracias por comprenderlo! 💋💕"""

async def actualizar_log_grupo(context, u):
    try:
        if HISTORIAL_CHAT_ID == 0 or not u:
            return None
        uid_str = str(u.id)
        if uid_str in actualizando:
            return log_msg_id.get(uid_str)
        actualizando.add(uid_str)
        try:
            h = historial_chat.get(uid_str, [])
            texto_log = "📂 CHAT COMO LO VE EL BOT\n\n" + str(getattr(u, "first_name", "") or "") + "\nUsername: @" + str(getattr(u, "username", "") or "") + "\nID: " + uid_str + "\nTema: " + str(usuarios.get(uid_str, {}).get("tema", "VIP")) + "\n\n━━━━━━━━━━━━━━\n\n" + "\n".join(h[-60:])
            texto_log = texto_log[:4000]
            if ultimo_texto_log.get(uid_str) == texto_log:
                return log_msg_id.get(uid_str)
            mid = log_msg_id.get(uid_str)
            if mid:
                try:
                    await context.bot.edit_message_text(texto_log, chat_id=HISTORIAL_CHAT_ID, message_id=int(mid))
                    ultimo_texto_log[uid_str] = texto_log
                    return int(mid)
                except Exception as e:
                    err = str(e).lower()
                    if "not modified" in err or "message is not modified" in err:
                        ultimo_texto_log[uid_str] = texto_log
                        return int(mid)
                    if "not found" in err or "message to edit not found" in err or "bad request" in err:
                        log_msg_id.pop(uid_str, None)
                    else:
                        return log_msg_id.get(uid_str)
            try:
                m = await context.bot.send_message(HISTORIAL_CHAT_ID, texto_log)
                log_msg_id[uid_str] = str(m.message_id)
                ultimo_texto_log[uid_str] = texto_log
                guardar()
                return m.message_id
            except Exception:
                return None
        finally:
            actualizando.discard(uid_str)
    except Exception:
        return None

async def revisar_vencidos(context):
    try:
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
                await context.bot.send_message(ADMIN_ID, "Se acabo su VIP y lo saque solo y lo quite de expulsados: " + str(nombre) + " ID " + str(uid))
            except:
                pass
            try:
                await context.bot.send_message(int(uid), "Tu acceso VIP termino. Si quieres renovar, escribe RENOVAR.")
            except:
                pass
    except Exception:
        pass

async def start(update, context):
    try:
        await update.message.reply_text(MENU_VIP, disable_web_page_preview=True)
    except:
        pass

async def id_cmd(update, context):
    try:
        u = update.effective_user
        await update.message.reply_text("Tu ID es: <code>" + str(u.id) + "</code>", parse_mode="HTML")
    except:
        pass

async def ver(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        if not usuarios:
            await update.message.reply_text("No hay usuarios VIP.")
            return
        txt = "VIP ACTIVOS:\n\n"
        for uid, d in usuarios.items():
            txt += str(d.get("nombre")) + " ID " + str(uid) + " Expira: " + str(d.get("expira")) + "\n"
        await update.message.reply_text(txt[:4000])
    except:
        pass

async def historial_cmd(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        if not historial:
            await update.message.reply_text("Historial vacio.")
            return
        txt = "HISTORIAL:\n\n"
        for h in historial[-30:]:
            txt += str(h.get("fecha")) + " " + str(h.get("accion")) + " " + str(h.get("nombre")) + "\n"
        await update.message.reply_text(txt[:4000])
    except:
        pass

async def ver_chat_cmd(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        if not context.args:
            await update.message.reply_text("Uso: /verchat ID")
            return
        uid = context.args[0]
        h = historial_chat.get(str(uid), [])
        if not h:
            await update.message.reply_text("Sin historial para " + str(uid))
            return
        txt = "HISTORIAL CHAT " + str(uid) + ":\n\n" + "\n".join(h)
        await update.message.reply_text(txt[:4000])
    except:
        pass

async def quitar(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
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
        await update.message.reply_text("Quitado y sacado de expulsados: " + str(nombre))
    except:
        pass

async def agregar_cmd(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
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
    except:
        pass

async def agregar_usuario(context, uid, dias, update_or_query):
    try:
        expira = (datetime.now() + timedelta(days=dias)).strftime("%Y-%m-%d")
        nombre = usuarios.get(str(uid), {}).get("nombre", str(uid))
        username = usuarios.get(str(uid), {}).get("username", "")
        tema = usuarios.get(str(uid), {}).get("tema", "VIP")
        usuarios[str(uid)] = {"nombre": nombre, "username": username, "expira": expira, "tema": tema}
        historial.append({"fecha": datetime.now().strftime("%d/%m %H:%M"), "accion": "AGREGADO " + str(dias) + " DIAS", "nombre": str(nombre), "user_id": str(uid)})
        guardar()
        try:
            link = await context.bot.create_chat_invite_link(GROUP_VIP_ID, member_limit=1, name="VIP " + str(uid) + " " + expira)
            invite = link.invite_link
        except Exception:
            invite = "Error creando link. Revisa que el bot sea admin con permiso de invitar."
        try:
            msg = "Listo. Ya tienes VIP por " + str(dias) + " dias, hasta " + expira + ".\n\nEntra aqui con tu link nuevo de 1 solo uso:\n" + invite
            await context.bot.send_message(int(uid), msg, disable_web_page_preview=True)
            if str(uid) not in historial_chat:
                historial_chat[str(uid)] = []
            historial_chat[str(uid)].append("BOT: Envio link nuevo VIP")
            guardar()
            u_fake = type("obj", (object,), {"id": int(uid), "first_name": nombre, "username": username})()
            await actualizar_log_grupo(context, u_fake)
        except:
            pass
        msg2 = "Agregado " + str(nombre) + " por " + str(dias) + " dias hasta " + expira + ".\nLink NUEVO: " + invite
        try:
            if hasattr(update_or_query, "message") and update_or_query.message:
                await update_or_query.message.reply_text(msg2, disable_web_page_preview=True)
            else:
                await context.bot.send_message(ADMIN_ID, msg2, disable_web_page_preview=True)
        except:
            try:
                await context.bot.send_message(ADMIN_ID, msg2, disable_web_page_preview=True)
            except:
                pass
    except Exception:
        pass

async def chat_cmd(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        if len(context.args) < 2:
            await update.message.reply_text("Uso: /chat ID mensaje")
            return
        uid = context.args[0]
        texto = " ".join(context.args[1:])
        try:
            await context.bot.send_message(int(uid), texto)
            if str(uid) not in historial_chat:
                historial_chat[str(uid)] = []
            historial_chat[str(uid)].append("TU: " + texto[:200])
            guardar()
            u_fake = type("obj", (object,), {"id": int(uid), "first_name": usuarios.get(str(uid), {}).get("nombre", ""), "username": usuarios.get(str(uid), {}).get("username", "")})()
            await actualizar_log_grupo(context, u_fake)
            await update.message.reply_text("Mensaje enviado desde el bot.")
        except:
            await update.message.reply_text("No se pudo enviar. El cliente tiene que haberle dado /start al bot primero.")
    except:
        pass

def botones_vip(u):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("AGREGAR 1 MES", callback_data="add_30_" + str(u.id))],
        [InlineKeyboardButton("AGREGAR OTROS DIAS", callback_data="add_custom_" + str(u.id))],
        [InlineKeyboardButton("VER HISTORIAL", callback_data="hist_" + str(u.id))],
        [InlineKeyboardButton("ABRIR CHAT CON EL", url="tg://user?id=" + str(u.id))],
    ])

def botones_solo_chat(u):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("VER HISTORIAL", callback_data="hist_" + str(u.id))],
        [InlineKeyboardButton("ABRIR CHAT CON EL", url="tg://user?id=" + str(u.id))],
    ])

def botones_pregunta(u):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("VER HISTORIAL", callback_data="hist_" + str(u.id))],
        [InlineKeyboardButton("ABRIR CHAT CON EL", url="tg://user?id=" + str(u.id))],
    ])

async def avisar_admin_minimo(context, u, texto, tipo):
    try:
        kb = botones_pregunta(u)
        aviso = tipo + "\n\n" + texto + "\nID: " + str(u.id)
        await context.bot.send_message(ADMIN_ID, aviso, reply_markup=kb, disable_web_page_preview=True)
    except:
        pass

async def avisar_admin_comprobante(context, u, texto, tipo, es_vip=True):
    try:
        kb = botones_vip(u) if es_vip else botones_solo_chat(u)
        aviso = tipo + "\n\n" + texto + "\nID: " + str(u.id)
        await context.bot.send_message(ADMIN_ID, aviso, reply_markup=kb, disable_web_page_preview=True)
    except:
        pass

async def enviar_cliente(update, u, texto, es_pago=False):
    try:
        if es_pago:
            await update.message.reply_text(texto, parse_mode="HTML", disable_web_page_preview=True)
        else:
            await update.message.reply_text(texto, disable_web_page_preview=True)
    except Exception:
        try:
            await update.message.reply_text(texto, disable_web_page_preview=True)
        except:
            pass
    if str(u.id) not in historial_chat:
        historial_chat[str(u.id)] = []
    if es_pago:
        historial_chat[str(u.id)].append("BOT: Envio metodos de pago")
    elif "tanguitas" in texto:
        historial_chat[str(u.id)].append("BOT: Envio menu tangas")
    elif "GRUPO VIP" in texto:
        historial_chat[str(u.id)].append("BOT: Envio menu VIP")
    elif "Listo, amor" in texto:
        historial_chat[str(u.id)].append("BOT: Confirmo que ya te aviso")
    else:
        historial_chat[str(u.id)].append("BOT: Envio menu ayuda")
    guardar()

async def recibir_mensaje(update, context):
    try:
        u = update.effective_user
        msg = update.message
        if not msg or not u:
            return
        if msg.chat.type != "private":
            return
        if u.id == ADMIN_ID and u.id in esperando_dias:
            if msg.text and msg.text.strip().isdigit():
                esperando_dias.discard(u.id)
                uid_p = context.bot_data.get("pendiente_uid")
                if uid_p:
                    await agregar_usuario(context, uid_p, int(msg.text.strip()), update)
                    return
                await msg.reply_text("Sin usuario pendiente.")
                return
        if u.id == ADMIN_ID:
            return
        texto = (msg.text or msg.caption or "").strip()
        if str(u.id) not in usuarios:
            usuarios[str(u.id)] = {"nombre": u.first_name or "Sin nombre", "username": u.username or "", "expira": "PENDIENTE", "tema": "VIP"}
        if str(u.id) not in historial_chat:
            historial_chat[str(u.id)] = []
        if texto:
            historial_chat[str(u.id)].append("CLIENTE: " + texto)
        elif msg.photo:
            historial_chat[str(u.id)].append("CLIENTE: [FOTO COMPROBANTE]")
        elif msg.video:
            historial_chat[str(u.id)].append("CLIENTE: [VIDEO]")
        else:
            historial_chat[str(u.id)].append("CLIENTE: [MENSAJE SIN TEXTO]")
        guardar()

        if contiene(texto, ["ayuda", "ayudame", "duda", "pregunta"]):
            usuarios[str(u.id)]["tema"] = "AYUDA"
            guardar()
            await enviar_cliente(update, u, MENU_AYUDA_LISTO)
            await avisar_admin_minimo(context, u, texto, "PREGUNTA NO CONTEMPLADA")
            await actualizar_log_grupo(context, u)
            return

        if contiene(texto, ["encuentro", "encontrarnos", "vernos", "scort", "escort", "escolt", "videollamada", "video llamada", "videollamadas", "llamada", "cita", "salir contigo", "hotel", "motel"]):
            await enviar_cliente(update, u, MENU_NO_ENCUENTROS)
            await actualizar_log_grupo(context, u)
            return

        if msg.photo:
            tema = usuarios[str(u.id)].get("tema", "VIP")
            await enviar_cliente(update, u, MENU_AYUDA_LISTO)
            if tema == "TANGA":
                kb = botones_solo_chat(u)
                aviso = "PAGO TANGA - NO AGREGAR AL VIP\n\n" + texto + "\nID: " + str(u.id)
                try:
                    await context.bot.send_photo(ADMIN_ID, msg.photo[-1].file_id, caption=aviso, reply_markup=kb)
                except:
                    pass
            else:
                kb = botones_vip(u)
                aviso = "COMPROBANTE RECIBIDO - PAGO VIP / RENOVAR\n\n" + texto + "\nID: " + str(u.id)
                try:
                    await context.bot.send_photo(ADMIN_ID, msg.photo[-1].file_id, caption=aviso, reply_markup=kb)
                except:
                    pass
            await actualizar_log_grupo(context, u)
            return

        if contiene(texto, ["ya pag", "ya page", "ya paghe", "pague", "page", "paghe", "comprobante", "deposite", "deposito", "transfer", "ya quedo", "ya te mande", "listo ya"]):
            tema = usuarios[str(u.id)].get("tema", "VIP")
            if tema == "TANGA":
                await enviar_cliente(update, u, "💕 ¡Listo, amor! 💖\n\nManda aquí mismo la foto de tu comprobante de tu tanguita para que Mich Ivy te atienda personalmente. 🎀")
                await avisar_admin_comprobante(context, u, texto, "DICE QUE YA PAGO POR TANGA", es_vip=False)
            else:
                await enviar_cliente(update, u, "💕 ¡Listo, amor! 💖\n\nManda aquí mismo la foto de tu comprobante para que Mich Ivy te confirme. 🎀\n\n" + MENU_PAGO, es_pago=True)
                await avisar_admin_comprobante(context, u, texto, "DICE QUE YA PAGO VIP / RENOVAR", es_vip=True)
            await actualizar_log_grupo(context, u)
            return

        if contiene(texto, ["remitly", "remitli", "remiti"]):
            usuarios[str(u.id)]["tema"] = "REMITLY"
            guardar()
            await enviar_cliente(update, u, MENU_REMITLY_CLIENTE)
            await avisar_admin_minimo(context, u, texto, "SOLICITA INFORMACION DE PAGO - REMITLY")
            await actualizar_log_grupo(context, u)
            return

        if contiene(texto, ["tanga", "tanguita", "tanguitas", "tangas", "tangita", "paquetito", "calzon", "calzones", "ropa interior usada", "usada"]):
            usuarios[str(u.id)]["tema"] = "TANGA"
            guardar()
            await enviar_cliente(update, u, MENU_TANGAS)
            await actualizar_log_grupo(context, u)
            return

        if contiene(texto, ["renovar", "renuevo", "renovacion", "volver al vip", "regresar al vip", "volver a entrar"]):
            usuarios[str(u.id)]["tema"] = "VIP"
            guardar()
            await enviar_cliente(update, u, MENU_PAGO, es_pago=True)
            await avisar_admin_minimo(context, u, texto, "QUIERE RENOVAR")
            await actualizar_log_grupo(context, u)
            return

        if contiene(texto, ["pagar", "pago", "como pago", "metodos de pago", "metodo de pago", "quiero pagar", "me quiero unir", "unirme", "comprar vip", "cuanto cuesta", "cuanto sale", "precio vip"]):
            usuarios[str(u.id)]["tema"] = "VIP"
            guardar()
            await enviar_cliente(update, u, MENU_PAGO, es_pago=True)
            await actualizar_log_grupo(context, u)
            return

        if contiene(texto, ["vip", "informacion", "info", "contenido", "grupo", "que incluye", "que tiene", "fotos", "videos", "lives", "en vivo", "hola", "buenas"]):
            await enviar_cliente(update, u, MENU_VIP)
            await actualizar_log_grupo(context, u)
            return

        if contiene(texto, ["colaboracion", "colaborar", "campana", "campaña", "publicidad", "negocio", "contenido individual", "personalizado"]):
            usuarios[str(u.id)]["tema"] = "AYUDA"
            guardar()
            await enviar_cliente(update, u, MENU_AYUDA_LISTO)
            await avisar_admin_minimo(context, u, texto, "PREGUNTA NO CONTEMPLADA")
            await actualizar_log_grupo(context, u)
            return

        await enviar_cliente(update, u, MENU_AYUDA_GENERAL)
        await actualizar_log_grupo(context, u)
    except Exception:
        pass

async def recibir_business(update, context):
    try:
        # En 20.7 no existe BusinessMessageHandler, por eso agarramos TODOS los updates y filtramos el de negocio
        msg = getattr(update, "business_message", None)
        if not msg:
            return
        # Lo pasamos a message para que lo procese el mismo codigo de siempre
        update.message = msg
        await recibir_mensaje(update, context)
    except Exception as e:
        print("Error business:", e)

async def botones(update, context):
    try:
        q = update.callback_query
        await q.answer()
        data = q.data or ""
        if data.startswith("add_30_"):
            uid = data.replace("add_30_", "")
            await agregar_usuario(context, uid, 30, q)
        elif data.startswith("add_custom_"):
            uid = data.replace("add_custom_", "")
            context.bot_data["pendiente_uid"] = uid
            esperando_dias.add(ADMIN_ID)
            await q.message.reply_text("Cuantos dias le agregas a " + str(uid) + "? Escribe solo el numero.")
        elif data.startswith("hist_"):
            uid = data.replace("hist_", "")
            h = historial_chat.get(str(uid), [])
            if not h:
                await q.message.reply_text("Sin historial para " + str(uid) + ". Si acabas de hacer deploy, el historial se resetea y empieza de nuevo desde ese deploy.")
                return
            txt = "HISTORIAL COMPLETO - ID " + str(uid) + ":\n\n" + "\n".join(h)
            await q.message.reply_text(txt[:4000])
    except Exception:
        pass

def main():
    cargar()
    port = int(os.environ.get("PORT", 10000))
    threading.Thread(target=lambda: app_flask.run(host="0.0.0.0", port=port, use_reloader=False), daemon=True).start()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("id", id_cmd))
    app.add_handler(CommandHandler("ver", ver))
    app.add_handler(CommandHandler("historial", historial_cmd))
    app.add_handler(CommandHandler("verchat", ver_chat_cmd))
    app.add_handler(CommandHandler("quitar", quitar))
    app.add_handler(CommandHandler("agregar", agregar_cmd))
    app.add_handler(CommandHandler("chat", chat_cmd))
    app.add_handler(CallbackQueryHandler(botones))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, recibir_mensaje))
    # En 20.7 esto es lo que reemplaza a BusinessMessageHandler
    app.add_handler(TypeHandler(Update, recibir_business))
    if app.job_queue:
        app.job_queue.run_repeating(revisar_vencidos, interval=3600, first=10)
    print("Bot VIP Directo + Secretaria corriendo...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
