import os, threading, unicodedata, re, json, asyncio
import urllib.request, urllib.error
from datetime import datetime, timedelta, time as dt_time, timezone
from zoneinfo import ZoneInfo
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters, TypeHandler
from telegram.constants import ParseMode

try:
    from telegram.ext import BusinessMessageHandler
    TIENE_BUSINESS = True
except Exception:
    TIENE_BUSINESS = False
try:
    from telegram.ext import BusinessConnectionHandler
    TIENE_CONEXION = True
except Exception:
    TIENE_CONEXION = False

BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8737553272"))
GROUP_VIP_ID = int(os.environ.get("GROUP_VIP_ID", "-1002176820843"))
SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://rzfcxaxzjlisnxhfcqiw.supabase.co").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

app_web = Flask(__name__)
@app_web.route("/")
def home():
    return "Bot VIP Directo - Live", 200
def run_web():
    port = int(os.environ.get("PORT", "10000"))
    app_web.run(host="0.0.0.0", port=port)

usuarios = {}
vip_activos = {}
dias_borrador = {}

# ===== LOS 55 QUE YA PAGARON - se registran solos al prender =====
VIP_SEMILLA = [
    (2075558298, "2027-01-14"), (6884053773, "2027-01-14"),
    (8808890380, "2027-01-16"), (5296689543, "2027-01-16"), (5045004673, "2027-01-16"),
    (7619825175, "2027-01-16"), (5350106984, "2027-01-16"), (2022991019, "2027-01-16"),
    (7630298223, "2027-01-16"), (8843562528, "2027-01-16"), (5458118958, "2027-01-16"),
    (7889022623, "2027-01-16"), (5365848234, "2027-01-16"),
    (6074276881, "2027-01-17"), (6069781068, "2027-01-17"), (7663243695, "2027-01-17"),
    (1599865613, "2027-01-17"), (1425420111, "2027-01-17"), (6487729397, "2027-01-17"),
    (5941843704, "2027-01-17"), (387924301, "2027-01-17"), (1008070446, "2027-01-17"),
    (5060435059, "2027-01-17"), (1690691438, "2027-01-17"), (7420182979, "2027-01-17"),
    (1605360137, "2027-01-17"), (6575557657, "2027-01-17"), (6648974768, "2027-01-17"),
    (1606501093, "2027-01-17"), (9011311133, "2027-01-17"), (7212771754, "2027-01-17"),
    (8692043450, "2027-01-17"), (1597662973, "2027-01-17"), (7250145893, "2027-01-17"),
    (8998483214, "2027-01-17"), (1524471817, "2027-01-17"), (1705391829, "2027-01-17"),
    (6511925353, "2027-01-17"), (1839070137, "2027-01-17"), (8109641585, "2027-01-17"),
    (6789155734, "2027-01-17"), (6660059713, "2027-01-17"),
    (670107648, "2027-01-18"), (7860348698, "2027-01-18"), (7474911241, "2027-01-18"),
    (7887440033, "2027-01-18"), (6089392529, "2027-01-18"), (8445601549, "2027-01-18"),
    (7309739584, "2027-01-18"), (5389636677, "2027-01-18"), (5519556297, "2027-01-18"),
    (6843106891, "2027-01-18"), (6573156610, "2027-01-18"), (6619663320, "2027-01-18"),
    (7601381090, "2027-01-18"),
]
# ===== FIN SEMILLA =====

CLABE = "014470140190434923"
TARJETA = "4915669550533218"
PP_LINK = "https://www.pay" + "pal.me/soyandiwin"
REM_LINK = "https://remit.ly/pay/michelleh9002"
BANCO_NOMBRE = "Sant" + "ander"
TIENDA_NOMBRE = "OX" + "XO"
REM_NOMBRE = "Rem" + "itly"
PP_NOMBRE = "Pay" + "Pal"
MESES_ES = ["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"]

ZONA_MEXICO = ZoneInfo("America/Mexico_City")
CORTE_PROMO = datetime(2026, 12, 25, 0, 0, 0, tzinfo=ZONA_MEXICO)
def en_promo():
    return datetime.now(ZONA_MEXICO) < CORTE_PROMO

def formatear_fecha(f):
    if f.tzinfo is not None:
        f = f.astimezone(ZONA_MEXICO)
    return f"{f.day} de {MESES_ES[f.month-1].lower()} de {f.year}"
def normalizar(s):
    if not s: return ""
    s = s.lower().strip()
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s
def contiene(t, palabras):
    return any(p in t for p in palabras)
def texto_dias(d):
    return "1 día" if d==1 else f"{d} días"

# ===== MEMORIA SUPABASE =====
def _sb_peticion(metodo, ruta, datos=None):
    if not SUPABASE_KEY:
        print("SUPABASE_KEY no puesta en Render, no guardo", flush=True)
        return None
    url = f"{SUPABASE_URL}/rest/v1/{ruta}"
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    req = urllib.request.Request(url, data=cuerpo, method=metodo)
    req.add_header("apikey", SUPABASE_KEY)
    req.add_header("Authorization", f"Bearer {SUPABASE_KEY}")
    req.add_header("Content-Type", "application/json")
    req.add_header("Prefer", "resolution=merge-duplicates,return=representation")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            texto = r.read().decode()
            return json.loads(texto) if texto else []
    except Exception as e:
        print(f"Error Supabase {metodo} {ruta}: {e}", flush=True)
        return None

async def guardar_vip_supabase(target_id):
    datos = vip_activos.get(target_id)
    if not datos or not datos.get("fin"):
        return False
    fin = datos["fin"]
    if fin.tzinfo is None:
        fin = fin.replace(tzinfo=timezone.utc)
    fila = {
        "user_id": target_id,
        "nombre": usuarios.get(target_id, {}).get("nombre", ""),
        "vence": fin.astimezone(timezone.utc).isoformat(),
        "link": datos.get("link"),
        "bc_id": datos.get("bc_id") or usuarios.get(target_id, {}).get("bc_id"),
        "dias": datos.get("dias", 30),
        "actualizado": datetime.now(timezone.utc).isoformat(),
    }
    resultado = await asyncio.to_thread(_sb_peticion, "POST", "vip_activos?on_conflict=user_id", fila)
    return resultado is not None

async def borrar_vip_supabase(target_id):
    await asyncio.to_thread(_sb_peticion, "DELETE", f"vip_activos?user_id=eq.{target_id}", None)

async def cargar_vip_supabase(app):
    filas = await asyncio.to_thread(_sb_peticion, "GET", "vip_activos?select=*", None)
    if not filas:
        print("Supabase: sin VIP guardados o sin clave", flush=True)
        return 0
    ahora = datetime.now(timezone.utc)
    cargados = 0
    for fila in filas:
        try:
            uid = int(fila["user_id"])
            vence = datetime.fromisoformat(str(fila["vence"]).replace("Z", "+00:00"))
            if vence.tzinfo is None:
                vence = vence.replace(tzinfo=timezone.utc)
            vip_activos[uid] = {"fin": vence, "link": fila.get("link"), "dias": fila.get("dias", 30), "bc_id": fila.get("bc_id")}
            if fila.get("bc_id"):
                usuarios.setdefault(uid, {})["bc_id"] = fila["bc_id"]
            if fila.get("nombre"):
                usuarios.setdefault(uid, {})["nombre"] = fila["nombre"]
            segundos = max(1, int((vence - ahora).total_seconds()))
            if getattr(app, "job_queue", None):
                app.job_queue.run_once(expirar_vip, when=segundos, data=uid, name=f"exp_{uid}")
            cargados += 1
        except Exception as e:
            print(f"Error cargando VIP {fila}: {e}", flush=True)
    print(f"Supabase: {cargados} VIP cargados", flush=True)
    return cargados

async def sembrar_vip(app):
    """Registra solos los 55 que ya pagaron. No duplica, no revive vencidos."""
    ahora_mex = datetime.now(ZONA_MEXICO)
    nuevos = 0
    fallos = 0
    for uid, fecha in VIP_SEMILLA:
        if uid in vip_activos:
            continue
        fin_mex = datetime.strptime(fecha + " 23:59", "%Y-%m-%d %H:%M").replace(tzinfo=ZONA_MEXICO)
        if fin_mex <= ahora_mex:
            continue
        vip_activos[uid] = {"fin": fin_mex.astimezone(timezone.utc), "link": None, "dias": 30, "bc_id": usuarios.get(uid, {}).get("bc_id")}
        if await guardar_vip_supabase(uid):
            nuevos += 1
        else:
            fallos += 1
        try:
            if getattr(app, "job_queue", None):
                segundos = max(1, int((fin_mex - ahora_mex).total_seconds()))
                app.job_queue.run_once(expirar_vip, when=segundos, data=uid, name=f"exp_{uid}")
        except Exception as e:
            print(f"Error programando {uid}: {e}", flush=True)
    print(f"Semilla: {nuevos} nuevos, {fallos} fallos, total {len(vip_activos)}", flush=True)
    return nuevos, fallos
# ===== FIN MEMORIA =====

def teclado_dias(target, borrador):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("1", callback_data=f"dias_d_{target}_1"), InlineKeyboardButton("2", callback_data=f"dias_d_{target}_2"), InlineKeyboardButton("3", callback_data=f"dias_d_{target}_3")],
        [InlineKeyboardButton("4", callback_data=f"dias_d_{target}_4"), InlineKeyboardButton("5", callback_data=f"dias_d_{target}_5"), InlineKeyboardButton("6", callback_data=f"dias_d_{target}_6")],
        [InlineKeyboardButton("7", callback_data=f"dias_d_{target}_7"), InlineKeyboardButton("8", callback_data=f"dias_d_{target}_8"), InlineKeyboardButton("9", callback_data=f"dias_d_{target}_9")],
        [InlineKeyboardButton("C", callback_data=f"dias_c_{target}"), InlineKeyboardButton("0", callback_data=f"dias_d_{target}_0"), InlineKeyboardButton("⌫", callback_data=f"dias_b_{target}")],
        [InlineKeyboardButton("❌ CANCELAR", callback_data=f"dias_x_{target}")],
        [InlineKeyboardButton("✅ CONFIRMAR", callback_data=f"dias_ok_{target}")],
    ])
def texto_dias_pantalla(target, borrador):
    b = borrador if borrador else "0"
    return f"📅 ¿Por cuántos días quieres agregar a {target}?\n\nDías: {b}\n\n✍️ Pícale a los números:\n\n❌ Si te equivocaste pícale CANCELAR"

def mensaje_ya_eres_vip(dias, fecha_texto, texto_link, es_reenvio=False):
    titulo = "🎉 ¡YUJUU, AMOR! ¡Ya eres VIP! 😈💋" if not es_reenvio else "🎉 ¡YUJUU, AMOR! ¡Aquí tienes tu nuevo enlace! 😈💋"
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

def texto_info_general():
    if en_promo():
        linea_precio = "🔥 PROMO hasta el 24 a las 11:59 PM 🔥\n🎀 GRUPO VIP — $100 MXN / $7 USD\n🌸 Acceso por 1 mes. Precio normal $200 MXN / $15 USD."
    else:
        linea_precio = "🎀 GRUPO VIP — $200 MXN / $15 USD\n🌸 Acceso por 1 mes."
    return "💕 ¡Holaaa, amor! 💕\n\n" + linea_precio + "\n\n¿Qué incluye mi Grupo VIP? ⭐️\n\n💋 Videos de sexo oral\n🍑 Videos de sexo anal\n🔥 Videos cogiendo\n💕 Videos de colaboraciones\n🎀 Fotos en lencería\n❤️‍🔥 Fotos sin censura\n🔴 Lives en vivo\n\n✨ ¡Y MUCHO MÁS!\n\n😍 Más de 100 videos y 400 fotografías disponibles para disfrutar.\n\n💎 Contenido exclusivo y actualizaciones constantes para que siempre tengas algo nuevo que ver.\n\n━━━━━━━━━━━━━━\n\n🎀 VENTA DE TANGAS USADAS 🎀\n\n🇲🇽 México: $900 MXN\n🇺🇸 USA: $130 USD\n\n📦 ¡Envío incluido!\n\n━━━━━━━━━━━━━━\n\n💌 ¿QUIERES UNIRTE?\n\n👉 Escribe la palabra “PAGAR” para recibir mis métodos de pago. 💖\n\n⚠️ IMPORTANTE:\n🚫 NO REALIZO ENCUENTROS.\n🚫 NO HAGO VIDEOLLAMADAS.\n\n💋 Gracias por tu interés, amor. ¡Te espero en mi VIP! 💕"

def texto_pagos_mexico():
    precio = "$100 MXN" if en_promo() else "$200 MXN"
    promo = "🔥 PROMO hasta el 24 a las 11:59 PM 🔥\n\n" if en_promo() else ""
    return "💖 ¡MÉTODOS DE PAGO - MÉXICO! 💖\n\n" + promo + "Solo para Grupo VIP, amor. 💋\n\n━━━━━━━━━━━━━━\n\n💳 1. TRANSFERENCIA\n\n🏦 Banco: " + BANCO_NOMBRE + "\n👤 Beneficiario: Michelle Heras\n📝 Concepto: Tu usuario de Telegram\n\n🔢 CLABE - Toca para copiar:\n<code>" + CLABE + "</code>\n\n💰 Grupo VIP: " + precio + "\n\n━━━━━━━━━━━━━━\n\n📍 2. EFECTIVO EN " + TIENDA_NOMBRE + "\n\n🔢 Tarjeta - Toca para copiar:\n<code>" + TARJETA + "</code>\n\n💰 Grupo VIP: " + precio

def texto_pagos_usa():
    if en_promo():
        precio_rem = "$7 USD"; precio_pp = "$9 USD"; promo = "🔥 PROMO hasta el 24 a las 11:59 PM hora México 🔥\n\n"
    else:
        precio_rem = "$15 USD"; precio_pp = "$17 USD"; promo = ""
    return "🇺🇸 MÉTODOS DE PAGO - USA\n\n" + promo + "Solo para Grupo VIP.\n\n━━━━━━━━━━━━━━\n\n💸 1. " + REM_NOMBRE + "\n\n🔗 " + REM_LINK + "\n\n💰 Grupo VIP: " + precio_rem + "\n\n━━━━━━━━━━━━━━\n\n💳 2. " + PP_NOMBRE + "\n\n🔗 " + PP_LINK + "\n\n💰 Grupo VIP: " + precio_pp + "\n\n✨ Precios finales con comisión incluida.\n\n━━━━━━━━━━━━━━\n\n💌 DESPUÉS DE PAGAR:\n\n1. 💖 Escribe “YA PAGUÉ”\n2. 📸 Manda foto de tu comprobante aquí mismo\n3. 🎀 Espera la confirmación\n\n💋 Gracias por apoyar mi contenido, amor."

TEXTO_RENOVAR_CLIENTE = "💕 ¡Claro que sí, amor! ¡Vamos a renovar tu VIP! 💖\n\nTe mando de nuevo mis métodos de pago, es lo mismo que la primera vez. 🎀\n\nDespués de pagar, manda tu comprobante aquí mismo y Mich te vuelve a agregar. 💋"
TEXTO_LINK_CLIENTE = "💕 ¡Claro que sí, amor! 💖\n\nYa le avisé a Mich Ivy que se te venció tu enlace sin usarlo. 🎀\n\n✨ En breve te manda uno nuevo, no tienes que pagar otra vez porque tú ya pagaste.\n\n💋 ¡Gracias por avisarme!"
TEXTO_MENU_REINTEGRACION = "💕 ¡Holaaa, amor! 💖\n\nSoy el asistente virtual de Mich Ivy 🎀 Estoy aquí para ayudarte y hacer todo más fácil.\n\n✨ ¿QUÉ INFORMACIÓN BUSCAS?\n\n💎 “Información VIP”\nPara conocer todo lo que incluye mi Grupo VIP, precios y contenido exclusivo.\n\n💳 “Pagar”\nPara consultar mis métodos de pago del Grupo VIP y obtener los datos para realizar tu compra.\n\n🔄 “Renovar”\nSi ya fuiste VIP y se te venció tu mes, escribe RENOVAR para volver a entrar.\n\n🔗 “Link”\nSi ya pagaste pero se te venció tu enlace sin usarlo, escribe LINK para que te mandemos uno nuevo.\n\n💌 “Ayuda + tu pregunta”\n¿Tienes alguna otra duda, necesitas atención personalizada o quieres tratar algún asunto diferente?\n\n📝 Ejemplo: “Ayuda, ¿puedo comprar contenido individual?”\n\n💕 Escribe tu pregunta y Mich Ivy te responderá personalmente en cuanto esté disponible.\n\n━━━━━━━━━━━━━━\n\n😘 ¡Gracias por escribirme, amor!\n\n🎀 Mich Ivy te espera. 💖"
TEXTO_AYUDA_LISTO = "💕 ¡Listo, amor! 💖\n\nMich Ivy ya fue notificada de tu pregunta y te responderá personalmente en cuanto esté disponible. 🎀\n\n✨ Gracias por tu paciencia y por esperar un poquito.\n\n💋 ¡En breve estaremos contigo!"
TEXTO_ENCUENTROS = "💕 ¡Hola, amor! 💖\n\nGracias por tu interés, pero quiero aclararte que:\n\n🚫 No realizo encuentros personales.\n🚫 No ofrezco servicios de escort.\n🚫 No realizo videollamadas.\n\n🎀 Mi contenido es exclusivamente digital y está disponible a través de mi Grupo VIP.\n\n¡Gracias por comprenderlo! 💋💕"
TEXTO_TANGAS_INFO = "🎀 ¡Claro que sí, amor! 💕\n\nLo de las tanguitas lo ve Mich Ivy personalmente, no es por el Grupo VIP.\n\n💌 Escríbele a Mich con tu pregunta y ella te atiende, te muestra las disponibles y te pasa los datos de envío.\n\n✨ Si lo que quieres es entrar al Grupo VIP, escribe “PAGAR” y te mando los métodos de pago del VIP."
TEXTO_COMPROBANTE_RECIBIDO = "💕 ¡Comprobante recibido, amor! 💖\n\nTu pago ha sido recibido correctamente. 🎀\n\n✨ En breve, Mich Ivy te agregará personalmente al Grupo VIP para que puedas disfrutar de todo el contenido exclusivo. 😈💋\n\n¡Gracias por tu compra! 💕"
TEXTO_COMPROBANTE_TANGA = "💕 ¡Comprobante recibido, amor! 💖\n\nMich Ivy ya lo recibió. 🎀\n\n✨ Ella te va a atender personalmente para lo de tu pedido, no es por el Grupo VIP.\n\n¡Gracias, amor! 💋"
TEXTO_VENCIDO = "¡Holiii, amor! 💕\n\nTu suscripción VIP ha vencido. 🥺\n\n¿Te gustaría volver a disfrutar de mi contenido exclusivo? 💋\n\n👉 Escribe “RENOVAR” y vuelve a entrar a mi Grupo VIP. 🎀"

async def enviar_seguro(bot, chat_id, texto, markup=None, parse_mode=None, **kwargs):
    try:
        await bot.send_message(chat_id=chat_id, text=texto, parse_mode=parse_mode, reply_markup=markup, **kwargs)
    except Exception:
        try:
            await bot.send_message(chat_id=chat_id, text=texto, reply_markup=markup, **kwargs)
        except Exception as e:
            print(f"Error enviar: {e}", flush=True)

async def enviar_a_cliente_bot(bot, target_id, texto, **kwargs):
    bc_id = usuarios.get(target_id, {}).get("bc_id") or vip_activos.get(target_id, {}).get("bc_id")
    if bc_id:
        try:
            await bot.send_message(chat_id=target_id, text=texto, business_connection_id=bc_id, **kwargs)
            return True
        except Exception as e:
            print(f"No se pudo por business, mando por bot: {e}", flush=True)
    await enviar_seguro(bot, target_id, texto, None, **kwargs)
    return False

async def enviar_a_cliente(context, target_id, texto, **kwargs):
    return await enviar_a_cliente_bot(context.bot, target_id, texto, **kwargs)

async def obtener_username(context, user_id):
    u = usuarios.get(user_id, {}).get("username")
    if u: return u
    try:
        chat = await context.bot.get_chat(user_id)
        username = getattr(chat, "username", None)
        if username:
            usuarios.setdefault(user_id, {})["username"] = username
            return username
    except Exception as e:
        print(f"No username: {e}", flush=True)
    return None

async def avisar_admin(context, user_id, nombre, motivo, texto_cliente, photo_file_id=None, es_vip_pago=False, es_link=False):
    try:
        username = await obtener_username(context, user_id)
        if username:
            linea_usuario = f"👤 {nombre} (@{username}) (ID: {user_id})"
            boton_chat = [InlineKeyboardButton("💬 ABRIR CHAT", url=f"https://t.me/{username}")]
        else:
            linea_usuario = f"👤 {nombre} (ID: {user_id})"
            boton_chat = None
        if es_link:
            filas = []
            if boton_chat: filas.append(boton_chat)
            filas.append([InlineKeyboardButton("🔗 REENVIAR LINK - VIP", callback_data=f"reenviar_link_{user_id}")])
            filas.append([InlineKeyboardButton("✅ AGREGAR 1 MES - VIP", callback_data=f"agregar_1mes_{user_id}")])
            await enviar_seguro(context.bot, ADMIN_ID, f"🔔 {motivo}\n\n{linea_usuario}\n💬 {texto_cliente}", InlineKeyboardMarkup(filas))
            return
        if es_vip_pago:
            filas = []
            if boton_chat: filas.append(boton_chat)
            filas.append([InlineKeyboardButton("✅ AGREGAR 1 MES - VIP", callback_data=f"agregar_1mes_{user_id}")])
            filas.append([InlineKeyboardButton("📅 AGREGAR OTROS DÍAS - VIP", callback_data=f"agregar_dias_{user_id}")])
            kb = InlineKeyboardMarkup(filas)
            texto_final = f"🔔 {motivo}\n\n{linea_usuario}\n💬 {texto_cliente}"
            if photo_file_id:
                try:
                    await context.bot.send_photo(chat_id=ADMIN_ID, photo=photo_file_id, caption=texto_final, reply_markup=kb)
                    return
                except Exception as e:
                    print(f"Error foto: {e}", flush=True)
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
        print(f"Error avisar admin: {e}", flush=True)

async def editar_pantalla_dias(q, target, borrador):
    txt = texto_dias_pantalla(target, borrador)
    kb = teclado_dias(target, borrador)
    try:
        if getattr(q.message, "photo", None) or getattr(q.message, "caption", None):
            await q.edit_message_caption(caption=txt, reply_markup=kb)
        else:
            await q.edit_message_text(txt, reply_markup=kb)
    except Exception as e:
        print(f"Editar dias fallo, mando nuevo: {e}", flush=True)
        try:
            await q.message.delete()
        except Exception:
            pass
        try:
            await q.message.reply_text(txt, reply_markup=kb)
        except Exception as e2:
            print(f"Reenviar dias fallo: {e2}", flush=True)

async def start(update, context):
    msg = update.message
    if not msg: return
    user = msg.from_user
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu"})
    usuarios[user.id]["nombre"] = user.first_name
    if getattr(user, "username", None):
        usuarios[user.id]["username"] = user.username
    await enviar_seguro(msg.bot, msg.chat_id, texto_info_general(), None)

async def cmd_ping(update, context):
    if update.message:
        await update.message.reply_text("✅ Bot vivo y respondiendo")

async def cmd_lista(update, context):
    msg = update.message
    if not msg or msg.from_user.id != ADMIN_ID: return
    if not vip_activos:
        await msg.reply_text("📋 No hay VIP guardados en memoria.")
        return
    lineas = [f"📋 VIP guardados: {len(vip_activos)}", ""]
    for uid, datos in sorted(vip_activos.items(), key=lambda x: x[1].get("fin") or datetime.now(timezone.utc)):
        nombre = usuarios.get(uid, {}).get("nombre", "")
        fin = datos.get("fin")
        fecha = formatear_fecha(fin) if fin else "sin fecha"
        hora = fin.astimezone(ZONA_MEXICO).strftime("%I:%M %p") if fin and fin.tzinfo else ""
        lineas.append(f"👤 {nombre} (ID: {uid})\n📅 Vence: {fecha} {hora}")
    texto = "\n\n".join(lineas)
    for i in range(0, len(texto), 3500):
        await msg.reply_text(texto[i:i+3500])

async def cmd_registrar(update, context):
    msg = update.message
    if not msg or msg.from_user.id != ADMIN_ID: return
    try:
        target = int(context.args[0])
        fin_mex = datetime.strptime(context.args[1] + " " + context.args[2], "%Y-%m-%d %H:%M").replace(tzinfo=ZONA_MEXICO)
        dias = int(context.args[3]) if len(context.args) > 3 else 30
    except Exception:
        await msg.reply_text("Uso: /registrar ID 2027-01-15 18:30 30\n(ID, fecha que vence, hora México, días que pagó)")
        return
    viejo = vip_activos.get(target, {})
    vip_activos[target] = {"fin": fin_mex.astimezone(timezone.utc), "link": viejo.get("link"), "dias": dias, "bc_id": viejo.get("bc_id") or usuarios.get(target, {}).get("bc_id")}
    guardado = await guardar_vip_supabase(target)
    try:
        if getattr(context, "job_queue", None):
            for j in context.job_queue.get_jobs_by_name(f"exp_{target}"):
                j.schedule_removal()
            segundos = max(1, int((fin_mex - datetime.now(ZONA_MEXICO)).total_seconds()))
            context.job_queue.run_once(expirar_vip, when=segundos, data=target, name=f"exp_{target}")
    except Exception as e:
        print(e, flush=True)
    aviso = "💾 Guardado en Supabase ✅" if guardado else "⚠️ NO SE GUARDÓ EN SUPABASE ⚠️ avísame"
    await msg.reply_text(f"✅ Registrado {target}\n📅 Vence: {formatear_fecha(fin_mex)} {fin_mex.strftime('%I:%M %p')} hora México\n{aviso}\nSin cobrarle ni mandarle link.")

async def botones(update, context):
    q = update.callback_query
    if not q: return
    try: await q.answer()
    except Exception: pass
    data = q.data or ""
    print(f"CALLBACK: {data} de {q.from_user.id}", flush=True)
    try:
        if data.startswith("dias_d_"):
            parts = data.split("_")
            target = int(parts[2]); digito = parts[3]
            actual = dias_borrador.get(target, "")
            if len(actual) >= 3:
                try: await q.answer("Máximo 365 días", show_alert=True)
                except Exception: pass
                return
            if actual == "" and digito == "0": return
            nuevo = actual + digito
            if int(nuevo) > 365:
                try: await q.answer("Máximo 365 días", show_alert=True)
                except Exception: pass
                return
            dias_borrador[target] = nuevo
            await editar_pantalla_dias(q, target, nuevo)
            return
        if data.startswith("dias_b_"):
            target = int(data.split("_")[2])
            actual = dias_borrador.get(target, "")
            nuevo = actual[:-1] if actual else ""
            dias_borrador[target] = nuevo
            await editar_pantalla_dias(q, target, nuevo)
            return
        if data.startswith("dias_c_"):
            target = int(data.split("_")[2])
            dias_borrador[target] = ""
            await editar_pantalla_dias(q, target, "")
            return
        if data.startswith("dias_x_"):
            target = int(data.split("_")[2])
            dias_borrador.pop(target, None)
            try:
                if getattr(q.message, "photo", None) or getattr(q.message, "caption", None):
                    await q.edit_message_caption(caption=f"❌ Cancelado. No se agregó a {target}.", reply_markup=None)
                else:
                    await q.edit_message_text(f"❌ Cancelado. No se agregó a {target}.", reply_markup=None)
            except Exception:
                await enviar_seguro(context.bot, q.message.chat_id, f"❌ Cancelado. No se agregó a {target}.", None)
            return
        if data.startswith("dias_ok_"):
            target = int(data.split("_")[2])
            borrador = dias_borrador.get(target, "")
            if not borrador or borrador == "0":
                try: await q.answer("Primero pícale a un número", show_alert=True)
                except Exception: pass
                return
            dias = int(borrador)
            dias_borrador.pop(target, None)
            await agregar_vip(context, target, dias, q)
            return
        if data.startswith("reenviar_link_"):
            target = int(data[len("reenviar_link_"):])
            await reenviar_link_vip(context, target, q)
            return
        if data.startswith("agregar_dias_"):
            target = int(data[len("agregar_dias_"):])
            dias_borrador[target] = ""
            try:
                if getattr(q.message, "photo", None) or getattr(q.message, "caption", None):
                    await q.edit_message_caption(caption=texto_dias_pantalla(target, ""), reply_markup=teclado_dias(target, ""))
                else:
                    await q.edit_message_text(texto_dias_pantalla(target, ""), reply_markup=teclado_dias(target, ""))
            except Exception:
                await enviar_seguro(context.bot, q.message.chat_id, texto_dias_pantalla(target, ""), teclado_dias(target, ""))
            return
        if data.startswith("agregar_1mes_"):
            target = int(data[len("agregar_1mes_"):])
            await agregar_vip(context, target, 30, q)
            return
    except Exception as e:
        print(f"Error botones: {e}", flush=True)
        try: await enviar_seguro(context.bot, q.message.chat_id, f"❌ Error botón: {e}", None)
        except Exception: pass

async def agregar_vip(context, target_id, dias, query=None):
    viejo = vip_activos.get(target_id, {}).get("link")
    if viejo:
        try: await context.bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID, invite_link=viejo)
        except Exception: pass
    fin = datetime.now(timezone.utc) + timedelta(days=dias)
    fecha_texto = formatear_fecha(fin)
    error_link = None
    try:
        link_obj = await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID, member_limit=1, expire_date=datetime.now(timezone.utc) + timedelta(hours=24), name=f"VIP {target_id} {dias}d")
        texto_link = link_obj.invite_link
        vip_activos[target_id] = {"fin": fin, "link": texto_link, "dias": dias, "bc_id": usuarios.get(target_id, {}).get("bc_id")}
    except Exception as e:
        print(f"Error link: {e}", flush=True)
        error_link = str(e)
        texto_link = "No se pudo crear el link, agrégalo manual desde el grupo. Revisa que el bot sea ADMIN del grupo VIP con permiso de invitar."
        vip_activos[target_id] = {"fin": fin, "link": None, "dias": dias, "bc_id": usuarios.get(target_id, {}).get("bc_id")}
    guardado = await guardar_vip_supabase(target_id)
    await enviar_a_cliente(context, target_id, mensaje_ya_eres_vip(dias, fecha_texto, texto_link, False), disable_web_page_preview=True)
    aviso_guardado = "💾 Guardado en Supabase ✅" if guardado else "⚠️ NO SE GUARDÓ EN SUPABASE ⚠️\nRegístralo manual con /registrar y avísame"
    texto_confirm = f"✅ Agregado {target_id} por {texto_dias(dias)}.\n📅 Termina: {fecha_texto}\n🔗 acceso enviado\n{aviso_guardado}"
    if error_link: texto_confirm += f"\n⚠️ OJO link falló: {error_link}"
    if query and query.message:
        try:
            if getattr(query.message, "photo", None) or getattr(query.message, "caption", None):
                await query.edit_message_caption(caption=texto_confirm, reply_markup=None)
            else:
                await query.edit_message_text(texto_confirm)
        except Exception as e:
            print(f"edit fallo: {e}", flush=True)
            await enviar_seguro(context.bot, query.message.chat_id, texto_confirm, None)
    else:
        await enviar_seguro(context.bot, ADMIN_ID, texto_confirm, None)
    try:
        if getattr(context, "job_queue", None):
            try:
                for j in context.job_queue.get_jobs_by_name(f"exp_{target_id}"):
                    j.schedule_removal()
            except Exception: pass
            context.job_queue.run_once(expirar_vip, when=dias*24*3600, data=target_id, name=f"exp_{target_id}")
    except Exception as e:
        print(e, flush=True)

async def reenviar_link_vip(context, target_id, query=None):
    datos = vip_activos.get(target_id)
    if not datos:
        try:
            link_obj = await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID, member_limit=1, expire_date=datetime.now(timezone.utc) + timedelta(hours=24), name=f"REENVIO {target_id}")
            texto_link = link_obj.invite_link
        except Exception as e:
            await enviar_seguro(context.bot, ADMIN_ID, f"❌ No pude reenviar link a {target_id}: {e}", None)
            return
        await enviar_a_cliente(context, target_id, f"🎉 ¡YUJUU, AMOR! ¡Aquí tienes tu nuevo enlace! 😈💋\n\n👇 ¡Aquí tienes tu enlace para entrar a mi Grupo VIP!\n\n🔗 {texto_link}\n\n⚠️ IMPORTANTE:\n\n* El enlace solo se puede utilizar UNA SOLA VEZ.\n* Tienes 24 horas para utilizarlo.\n* Si el enlace vence, escribe “LINK” para solicitar uno nuevo.\n\n💜 ¡Disfruta mucho tu estancia en mi VIP, amor! 😘🎀\n\nMich Ivy 💋", disable_web_page_preview=True)
        await enviar_seguro(context.bot, ADMIN_ID, f"✅ Reenviado link a {target_id} (sin fecha guardada).", None)
        return
    fin = datos.get("fin"); dias = datos.get("dias", 30); viejo = datos.get("link")
    if viejo:
        try: await context.bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID, invite_link=viejo)
        except Exception: pass
    fecha_texto = formatear_fecha(fin) if fin else "fecha guardada"
    try:
        link_obj = await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID, member_limit=1, expire_date=datetime.now(timezone.utc) + timedelta(hours=24), name=f"REENVIO {target_id}")
        texto_link = link_obj.invite_link
        vip_activos[target_id]["link"] = texto_link
    except Exception as e:
        await enviar_seguro(context.bot, ADMIN_ID, f"❌ No pude reenviar link a {target_id}: {e}", None)
        return
    await guardar_vip_supabase(target_id)
    await enviar_a_cliente(context, target_id, mensaje_ya_eres_vip(dias, fecha_texto, texto_link, True), disable_web_page_preview=True)
    texto_confirm = f"✅ Reenviado link a {target_id}.\n📅 Su VIP sigue venciendo el: {fecha_texto}\n🔗 nuevo acceso enviado - NO se le cobró de nuevo"
    if query and query.message:
        try:
            if getattr(query.message, "photo", None) or getattr(query.message, "caption", None):
                await query.edit_message_caption(caption=texto_confirm, reply_markup=None)
            else:
                await query.edit_message_text(texto_confirm)
        except Exception:
            await enviar_seguro(context.bot, query.message.chat_id, texto_confirm, None)
    else:
        await enviar_seguro(context.bot, ADMIN_ID, texto_confirm, None)

async def hacer_vencimiento(bot, target_id):
    datos = vip_activos.get(target_id)
    if not datos: return
    bc_id = datos.get("bc_id") or usuarios.get(target_id, {}).get("bc_id")
    if bc_id:
        usuarios.setdefault(target_id, {})["bc_id"] = bc_id
    link_viejo = datos.get("link")
    try:
        if link_viejo:
            try: await bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID, invite_link=link_viejo)
            except Exception as e: print(f"No revocar: {e}", flush=True)
        try: await bot.ban_chat_member(chat_id=GROUP_VIP_ID, user_id=target_id)
        except Exception as e: print(f"Ban: {e}", flush=True)
        try: await bot.unban_chat_member(chat_id=GROUP_VIP_ID, user_id=target_id)
        except Exception as e: print(f"Unban: {e}", flush=True)
        await enviar_a_cliente_bot(bot, target_id, TEXTO_VENCIDO)
        await enviar_seguro(bot, ADMIN_ID, f"⏰ VIP vencido de {target_id}.\nLink revocado y eliminado del grupo.", None)
        vip_activos.pop(target_id, None)
        await borrar_vip_supabase(target_id)
    except Exception as e:
        print(f"Error vencimiento: {e}", flush=True)

async def expirar_vip(context):
    await hacer_vencimiento(context.bot, context.job.data)
async def revision_diaria(context):
    ahora = datetime.now(timezone.utc)
    for uid, datos in list(vip_activos.items()):
        try:
            fin = datos.get("fin")
            if fin and fin.tzinfo is None:
                fin = fin.replace(tzinfo=timezone.utc)
            if fin and ahora >= fin:
                await hacer_vencimiento(context.bot, uid)
        except Exception: pass

async def procesar_texto_cliente(context, uid, nombre, texto, msg_photo, responder_func, es_sticker=False, photo_file_id=None, bc_id=None):
    texto_norm = normalizar(texto)
    usuarios.setdefault(uid, {"nombre": nombre, "estado": "menu", "ultimo_tema": "vip"})
    usuarios[uid]["nombre"] = nombre
    if bc_id:
        usuarios[uid]["bc_id"] = bc_id
        if uid in vip_activos and vip_activos[uid].get("bc_id") != bc_id:
            vip_activos[uid]["bc_id"] = bc_id
            await guardar_vip_supabase(uid)
    if es_sticker:
        await responder_func(texto_info_general(), None)
        return
    if "ayuda" in texto_norm or "ayudar" in texto_norm or "duda" in texto_norm or "pregunta" in texto_norm:
        usuarios[uid]["estado"] = "ayuda"
        await avisar_admin(context, uid, nombre, "🆘 AYUDA", f"usuario: {texto}", photo_file_id=photo_file_id, es_vip_pago=False)
        await responder_func(TEXTO_AYUDA_LISTO, None)
        return
    if contiene(texto_norm, ["ya pague", "ya pagu", "ya page", "ya pag", "comprobante", "comprovante", "capture", "captura", "ticket", "transferi", "transferencia", "deposite", "pago hecho", "ya deposite"]) or msg_photo:
        ultimo = usuarios[uid].get("ultimo_tema", "vip"); estado = usuarios[uid].get("estado", "")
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
        usuarios[uid]["ultimo_tema"] = "vip"; usuarios[uid]["estado"] = "vip_link"
        await avisar_admin(context, uid, nombre, "🔗 LINK VENCIDO - REENVIAR ACCESO - YA PAGÓ", f"usuario: {texto} - Se le venció su enlace sin usarlo.", photo_file_id=photo_file_id, es_link=True)
        await responder_func(TEXTO_LINK_CLIENTE, None)
        return
    if contiene(texto_norm, ["renovar", "renovacion", "renovo", "renue", "quiero renovar", "renovar vip"]):
        usuarios[uid]["ultimo_tema"] = "vip"; usuarios[uid]["estado"] = "vip_renovar"
        await avisar_admin(context, uid, nombre, "🔄 QUIERE RENOVAR - VIP", f"usuario: {texto} - Quiere renovar su suscripción.", photo_file_id=photo_file_id, es_vip_pago=True)
        await responder_func(TEXTO_RENOVAR_CLIENTE, None)
        await responder_func(texto_pagos_mexico(), None, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        await responder_func(texto_pagos_usa(), None, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        return
    if "remitly" in texto_norm or "remitli" in texto_norm or "remit" in texto_norm:
        usuarios[uid]["ultimo_tema"] = "vip"; usuarios[uid]["estado"] = "espera_comprobante_remitly"
        await responder_func(texto_pagos_usa(), None, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        return
    if contiene(texto_norm, ["encuentro", "vernos", "ver nos", "salir", "cita", "hotel", "motel", "en persona", "videollamada", "video llamada", "videollamadas", "escort", "scort", "servicio", "sexo en vivo", "llamada"]):
        await responder_func(TEXTO_ENCUENTROS, None)
        return
    if contiene(texto_norm, ["tanga", "tangas", "panty", "panties", "pantis", "calzon", "ropa interior", "usada", "usadas"]):
        usuarios[uid]["ultimo_tema"] = "tanga"; usuarios[uid]["estado"] = "tanga"
        await responder_func(TEXTO_TANGAS_INFO, None)
        return
    if contiene(texto_norm, ["pagar", "pagr", "pagoo", "pago", "como pago", "quiero pagar", "quiero pagr", "comprar", "compro", "quiero comprar", "donde pago", "metodos de pago", "metodo de pago", "formas de pago", "como le hago para pagar"]):
        if usuarios[uid].get("ultimo_tema") == "tanga" or usuarios[uid].get("estado") == "tanga":
            await responder_func(TEXTO_TANGAS_INFO, None)
            return
        usuarios[uid]["ultimo_tema"] = "vip"; usuarios[uid]["estado"] = "vip"
        await responder_func(texto_pagos_mexico(), None, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        await responder_func(texto_pagos_usa(), None, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        return
    if contiene(texto_norm, ["grupo vip", "contenido vip", "informacion", "info", "vip", "precio", "cuanto cuesta", "cuanto vale", "que incluye", "que trae", "que hay", "quiero info", "dame info", "inf", "hola", "hi", "hello", "buenas", "menu", "start", "informe", "informacion grupo vip"]):
        usuarios[uid]["ultimo_tema"] = "vip"
        await responder_func(texto_info_general(), None)
        return
    await responder_func(TEXTO_MENU_REINTEGRACION, None)
    return

async def recibir_mensaje(update, context):
    msg = update.message
    if not msg or getattr(msg.chat, "type", "") != "private": return
    user = msg.from_user
    if not user or user.id == ADMIN_ID: return
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu"})
    if getattr(user, "username", None): usuarios[user.id]["username"] = user.username
    texto = (getattr(msg, "text", "") or getattr(msg, "caption", "") or "").strip()
    es_sticker = bool(getattr(msg, "sticker", None))
    if es_sticker: texto = "sticker"
    fotos = getattr(msg, "photo", None)
    photo_file_id = fotos[-1].file_id if fotos else None
    async def responder(texto_resp, markup=None, **kw):
        pm = kw.pop("parse_mode", None)
        try: await msg.reply_text(texto_resp, parse_mode=pm, reply_markup=None, **kw)
        except Exception:
            try: await msg.reply_text(texto_resp, reply_markup=None, **kw)
            except Exception as e: print(e, flush=True)
    await procesar_texto_cliente(context, user.id, user.first_name, texto, bool(fotos), responder, es_sticker=es_sticker, photo_file_id=photo_file_id)

async def recibir_business(update, context):
    bm = getattr(update, "business_message", None)
    if not bm: return
    user = getattr(bm, "from_user", None)
    if not user or user.id == ADMIN_ID: return
    bc_id = getattr(bm, "business_connection_id", None)
    if not bc_id: return
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu"})
    usuarios[user.id]["bc_id"] = bc_id
    usuarios[user.id]["nombre"] = user.first_name
    if getattr(user, "username", None): usuarios[user.id]["username"] = user.username
    texto = (getattr(bm, "text", "") or getattr(bm, "caption", "") or "").strip()
    es_sticker = bool(getattr(bm, "sticker", None))
    if es_sticker: texto = "sticker"
    fotos = getattr(bm, "photo", None)
    photo_file_id = fotos[-1].file_id if fotos else None
    async def responder(texto_resp, markup=None, **kw):
        pm = kw.pop("parse_mode", None)
        try: await context.bot.send_message(chat_id=user.id, text=texto_resp, parse_mode=pm, reply_markup=None, business_connection_id=bc_id, **kw)
        except Exception:
            try: await context.bot.send_message(chat_id=user.id, text=texto_resp, reply_markup=None, business_connection_id=bc_id, **kw)
            except Exception as e: print(f"Error responder business: {e}", flush=True)
    await procesar_texto_cliente(context, user.id, user.first_name, texto, bool(fotos), responder, es_sticker=es_sticker, photo_file_id=photo_file_id, bc_id=bc_id)

async def al_iniciar(app):
    cargados = 0
    nuevos = 0
    fallos = 0
    try:
        cargados = await cargar_vip_supabase(app)
    except Exception as e:
        print(f"No pude cargar Supabase: {e}", flush=True)
    try:
        nuevos, fallos = await sembrar_vip(app)
    except Exception as e:
        print(f"No pude sembrar VIP: {e}", flush=True)
    aviso_clave = "" if SUPABASE_KEY else "\n⚠️⚠️ FALTA SUPABASE_KEY EN RENDER, NO SE ESTÁ GUARDANDO NADA ⚠️⚠️"
    aviso_fallos = f"\n⚠️⚠️ {fallos} NO SE GUARDARON EN SUPABASE ⚠️⚠️" if fallos else ""
    try:
        await app.bot.send_message(chat_id=ADMIN_ID, text=f"✅ Bot reiniciado y vivo - ya responde\n💾 VIP en memoria: {len(vip_activos)}\n🌱 Registrados solos ahorita: {nuevos}{aviso_clave}{aviso_fallos}")
    except Exception as e:
        print(f"No pude avisar reinicio: {e}", flush=True)

def main():
    threading.Thread(target=run_web, daemon=True).start()
    app = Application.builder().token(BOT_TOKEN).post_init(al_iniciar).build()
    # ORDEN QUE NO SE TOCA: botones, comandos, clientes business, mensajes normales.
    app.add_handler(CallbackQueryHandler(botones))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ping", cmd_ping))
    app.add_handler(CommandHandler("lista", cmd_lista))
    app.add_handler(CommandHandler("registrar", cmd_registrar))
    if TIENE_BUSINESS:
        app.add_handler(BusinessMessageHandler(recibir_business))
        if TIENE_CONEXION:
            try:
                app.add_handler(BusinessConnectionHandler(lambda u, c: None))
            except Exception:
                pass
    else:
        async def wrapper_business(update, context):
            if getattr(update, "business_message", None):
                await recibir_business(update, context)
        app.add_handler(TypeHandler(Update, wrapper_business))
    app.add_handler(MessageHandler(filters.TEXT | filters.PHOTO | filters.Sticker.ALL, recibir_mensaje))
    try:
        if getattr(app, "job_queue", None):
            app.job_queue.run_daily(revision_diaria, time=dt_time(hour=6, minute=0, second=0), name="revision_diaria")
    except Exception as e:
        print(f"No revision: {e}", flush=True)
    print("Bot VIP Directo - Live", flush=True)
    app.run_polling(allowed_updates=["message", "business_message", "business_connection", "edited_business_message", "callback_query"])

if __name__ == "__main__":
    main()
