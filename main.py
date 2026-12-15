import os
import json
import logging
from datetime import datetime, timedelta, timezone
from flask import Flask, request
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8737553272"))
GROUP_VIP_ID = int(os.environ.get("GROUP_VIP_ID", "-1002176820843"))
PORT = int(os.environ.get("PORT", "10000"))
WEBHOOK_URL = os.environ.get("RENDER_EXTERNAL_URL", "")
if WEBHOOK_URL and not WEBHOOK_URL.startswith("http"):
    WEBHOOK_URL = "https://" + WEBHOOK_URL

DB_FILE = "subs.json"
app_flask = Flask(__name__)
application = None

def cargar():
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def guardar(data):
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Error guardando: {e}")

def es_admin(user_id):
    return int(user_id) == int(ADMIN_ID)

def formato_fecha(dt):
    return dt.strftime("%d/%m/%Y %H:%M")

def botones_vip(uid):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ AGREGAR 1 MES", callback_data=f"add_{uid}_30")],
        [InlineKeyboardButton("✏️ AGREGAR OTROS DÍAS", callback_data=f"custom_{uid}")],
        [InlineKeyboardButton("💬 ABRIR CHAT", url=f"tg://user?id={uid}")],
        [InlineKeyboardButton("❌ RECHAZAR", callback_data=f"rej_{uid}")],
    ])

async def avisar_admin(context, user, texto, tipo="MENSAJE"):
    try:
        nombre = user.first_name or "Sin nombre"
        username = f"@{user.username}" if user.username else "@sin_usuario"
        uid = user.id
        mensaje = f"📩 <b>{tipo}</b>\n\nDe: {nombre} ({username})\nID: <code>{uid}</code>\n\n{texto}"
        await context.bot.send_message(chat_id=ADMIN_ID, text=mensaje, parse_mode="HTML", reply_markup=botones_vip(uid))
    except Exception as e:
        logger.error(f"Error avisando admin: {e}")

async def agregar_usuario_real(context, uid, dias, nombre_cliente=""):
    subs = cargar()
    vence = datetime.now(timezone.utc) + timedelta(days=dias)
    subs[str(uid)] = {"nombre": nombre_cliente, "dias": dias, "inicio": datetime.now(timezone.utc).isoformat(), "vence": vence.isoformat()}
    guardar(subs)
    link = ""
    error_agregar = ""
    try:
        invite = await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID, member_limit=1, expire_date=vence, name=f"VIP {uid} {dias}d")
        link = invite.invite_link
    except Exception as e:
        error_agregar = str(e)
        logger.error(f"No se pudo crear link: {e}")
    try:
        if link:
            if dias == 30:
                texto_cliente = f"🎉 ¡Listo amor! Ya estás dentro del VIP por 1 MES 🔥\n\n👉 Entra aquí: {link}\n\nVence el: {formato_fecha(vence)}"
            elif dias == 1:
                texto_cliente = f"🎉 ¡Listo amor! Ya estás dentro del VIP por 1 DÍA 🔥\n\n👉 Entra aquí: {link}\n\nVence el: {formato_fecha(vence)}"
            else:
                texto_cliente = f"🎉 ¡Listo amor! Ya estás dentro del VIP por {dias} DÍAS 🔥\n\n👉 Entra aquí: {link}\n\nVence el: {formato_fecha(vence)}"
            await context.bot.send_message(chat_id=uid, text=texto_cliente, parse_mode="HTML")
        else:
            await context.bot.send_message(chat_id=uid, text=f"🎉 ¡Listo amor! Ya estás aceptado en el VIP por {dias} días 🔥\n\nEscríbenos aquí para pasarte el acceso.", parse_mode="HTML")
    except Exception as e:
        logger.error(f"No se pudo avisar al cliente: {e}")
    return link, error_agregar, vence

async def quitar_usuario_real(context, uid):
    subs = cargar()
    if str(uid) in subs:
        del subs[str(uid)]
        guardar(subs)
    try:
        await context.bot.ban_chat_member(chat_id=GROUP_VIP_ID, user_id=int(uid))
        await context.bot.unban_chat_member(chat_id=GROUP_VIP_ID, user_id=int(uid))
    except Exception as e:
        logger.error(f"No se pudo sacar: {e}")
    try:
        await context.bot.send_message(chat_id=int(uid), text="Hola amor, tu acceso VIP terminó / fue retirado. Si quieres renovar, escribe Pagar 💖")
    except:
        pass

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if es_admin(update.effective_user.id):
        await update.message.reply_text("👑 Panel Admin\n\n/agregar ID DIAS - Ej: /agregar 8864303511 30 = 1 mes\n/agregar ID DIAS - Ej: /agregar 8864303511 5 = otros días\n/quitar ID\n/ver ID\n/historial")
        return
    await update.message.reply_text("¿Ya quieres entrar al VIP? 🔥\n\nEscribe:\n• Pagar - para ver los datos de pago\n• Ya pagué - si ya hiciste tu pago\n• Ayuda - si tienes una duda")

async def pagar_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto = "💖 <b>Datos para pagar VIP</b>\n\nCLABE:\n<code>014470140190434923</code>\n\nTARJETA:\n<code>4915669550533218</code>\n\nA nombre de: Michelle Heras Santander\n\nCuando pagues escribe <b>Ya pagué</b> y manda tu comprobante aquí."
    await update.message.reply_text(texto, parse_mode="HTML")
    if not es_admin(update.effective_user.id):
        await avisar_admin(context, update.effective_user, "Pidió datos de Pagar", "PAGAR")

async def id_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"ID de este chat: <code>{update.effective_chat.id}</code>\nTu ID: <code>{update.effective_user.id}</code>", parse_mode="HTML")

async def ayuda_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Escríbenos aquí tu duda amor, te contestamos lo más rápido posible 💖")
    if not es_admin(update.effective_user.id):
        await avisar_admin(context, update.effective_user, "Pidió Ayuda", "AYUDA")

async def agregar_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not es_admin(update.effective_user.id):
        return
    if len(context.args) < 1:
        await update.message.reply_text("Uso: /agregar ID DIAS\n/agregar 8864303511 30 = 1 mes\n/agregar 8864303511 5 = otros días, tú pones el número")
        return
    try:
        uid = int(context.args[0])
        dias = int(context.args[1]) if len(context.args) > 1 else 30
    except:
        await update.message.reply_text("ID o días inválidos. Ejemplo: /agregar 8864303511 30")
        return
    if dias < 1 or dias > 365:
        await update.message.reply_text("Pon entre 1 y 365 días.")
        return
    link, err, vence = await agregar_usuario_real(context, uid, dias)
    label = "1 MES" if dias == 30 else f"{dias} DÍAS"
    if link:
        await update.message.reply_text(f"✅ Agregado por {label}\nID: {uid}\nVence: {formato_fecha(vence)}\nLink enviado al cliente: {link}")
    else:
        await update.message.reply_text(f"✅ Registrado por {label}\nID: {uid}\nVence: {formato_fecha(vence)}\n⚠️ No se pudo crear link automático ({err})")

async def quitar_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not es_admin(update.effective_user.id):
        return
    if len(context.args) < 1:
        await update.message.reply_text("Uso: /quitar ID\nEjemplo: /quitar 8864303511")
        return
    try:
        uid = int(context.args[0])
    except:
        await update.message.reply_text("ID inválido")
        return
    await quitar_usuario_real(context, uid)
    await update.message.reply_text(f"❌ Quitado del VIP\nID: {uid}\nYa se sacó del canal si el bot es admin.")

async def ver_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not es_admin(update.effective_user.id):
        return
    if len(context.args) < 1:
        await update.message.reply_text("Uso: /ver ID")
        return
    subs = cargar()
    uid = context.args[0]
    if uid not in subs:
        await update.message.reply_text(f"ID {uid} no está en VIP.")
        return
    info = subs[uid]
    vence = datetime.fromisoformat(info["vence"])
    ahora = datetime.now(timezone.utc)
    dias_rest = (vence - ahora).days
    await update.message.reply_text(f"👤 {info.get('nombre','')}\nID: {uid}\nDías contratados: {info.get('dias')}\nVence: {formato_fecha(vence)}\nLe quedan aprox: {dias_rest} días")

async def historial_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not es_admin(update.effective_user.id):
        return
    subs = cargar()
    if not subs:
        await update.message.reply_text("No hay nadie en VIP todavía.")
        return
    texto = "📋 <b>VIP ACTIVOS</b>\n\n"
    for uid, info in subs.items():
        vence = datetime.fromisoformat(info["vence"])
        texto += f"• {info.get('nombre','')} - ID: <code>{uid}</code> - Vence: {formato_fecha(vence)} - {info.get('dias')} días\n"
    await update.message.reply_text(texto, parse_mode="HTML")

async def chat_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not es_admin(update.effective_user.id):
        return
    if len(context.args) < 1:
        await update.message.reply_text("Uso: /chat ID")
        return
    uid = context.args[0]
    await update.message.reply_text(f"Para abrir el chat de {uid}, dale click aquí: tg://user?id={uid}")

async def manejar_texto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
    user = update.effective_user
    texto = update.message.text.strip()
    bajo = texto.lower()
    if es_admin(user.id) and update.effective_chat.type == "private":
        if texto.startswith("/"):
            return
        await update.message.reply_text("Eres admin 👑 Usa /agregar ID DIAS o los botones de los avisos.")
        return
    if "pagar" in bajo or bajo == "pago":
        await pagar_cmd(update, context)
        return
    if "ya pag" in bajo:
        await update.message.reply_text("Perfecto amor 💖 Mándame foto de tu comprobante aquí mismo para revisarlo.")
        await avisar_admin(context, user, "Dijo: Ya pagué - Esperando comprobante", "YA PAGUÉ")
        return
    if "ayuda" in bajo:
        await ayuda_cmd(update, context)
        return
    await update.message.reply_text("Recibido amor 💖 Te contestamos en un momento.")
    await avisar_admin(context, user, texto, "MENSAJE")

async def manejar_foto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if es_admin(user.id):
        return
    await update.message.reply_text("Gracias amor 💖 Ya recibimos tu comprobante, lo revisamos y te avisamos.")
    try:
        caption = f"📸 <b>COMPROBANTE NUEVO</b>\n\nDe: {user.first_name} (@{user.username or 'sin_usuario'})\nID: <code>{user.id}</code>"
        await context.bot.send_photo(chat_id=ADMIN_ID, photo=update.message.photo[-1].file_id, caption=caption, parse_mode="HTML", reply_markup=botones_vip(user.id))
    except Exception as e:
        logger.error(f"Error reenviando foto: {e}")
        await avisar_admin(context, user, "Mandó comprobante pero no se pudo reenviar la foto", "COMPROBANTE")

async def manejar_boton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not es_admin(query.from_user.id):
        await query.edit_message_text("Solo la admin puede usar este botón.")
        return
    data = query.data
    try:
        if data.startswith("add_"):
            _, uid_str, dias_str = data.split("_")
            uid = int(uid_str)
            dias = int(dias_str)
            link, err, vence = await agregar_usuario_real(context, uid, dias)
            label = "1 MES" if dias == 30 else f"{dias} DÍAS"
            if link:
                await query.edit_message_text(f"✅ AGREGADO POR {label}\nID: {uid}\nVence: {formato_fecha(vence)}\nLink: {link}")
            else:
                await query.edit_message_text(f"✅ REGISTRADO POR {label}\nID: {uid}\nVence: {formato_fecha(vence)}\n⚠️ No se pudo crear link: {err}")
        elif data.startswith("custom_"):
            uid = int(data.split("_")[1])
            await query.edit_message_text(f"✏️ Para agregar con otros días escribe:\n\n/agregar {uid} DIAS\n\nTú pones los días que te pagó, ejemplo:\n/agregar {uid} 2\n/agregar {uid} 10")
        elif data.startswith("rej_"):
            uid = int(data.split("_")[1])
            try:
                await context.bot.send_message(chat_id=uid, text="Hola amor, no pudimos validar tu comprobante. Mándanos un comprobante más claro o escríbenos aquí para ayudarte 💖")
            except:
                pass
            await query.edit_message_text(f"❌ RECHAZADO\nID: {uid}")
    except Exception as e:
        logger.error(f"Error boton: {e}")
        await query.edit_message_text(f"Error: {e}")

@app_flask.route("/", methods=["GET"])
def home():
    return "Bot VIP Directo OK", 200

@app_flask.route("/webhook", methods=["POST"])
async def webhook():
    if application is None:
        return "No app", 500
    data = request.get_json(force=True)
    update = Update.de_json(data, application.bot)
    await application.process_update(update)
    return "OK", 200

def crear_app():
    global application
    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("pagar", pagar_cmd))
    application.add_handler(CommandHandler("ayuda", ayuda_cmd))
    application.add_handler(CommandHandler("id", id_cmd))
    application.add_handler(CommandHandler("agregar", agregar_cmd))
    application.add_handler(CommandHandler("quitar", quitar_cmd))
    application.add_handler(CommandHandler("ver", ver_cmd))
    application.add_handler(CommandHandler("historial", historial_cmd))
    application.add_handler(CommandHandler("chat", chat_cmd))
    application.add_handler(CallbackQueryHandler(manejar_boton))
    application.add_handler(MessageHandler(filters.PHOTO, manejar_foto))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, manejar_texto))
    return application

if __name__ == "__main__":
    import asyncio
    async def main():
        crear_app()
        await application.initialize()
        if WEBHOOK_URL:
            url = WEBHOOK_URL.rstrip("/") + "/webhook"
            await application.bot.set_webhook(url)
            logger.info(f"Webhook: {url}")
        else:
            await application.bot.delete_webhook(drop_pending_updates=False)
            await application.start()
            await application.updater.start_polling()
    asyncio.run(main())
    app_flask.run(host="0.0.0.0", port=PORT)
