import os
import threading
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
HISTORIAL_CHAT_ID = int(os.environ.get("HISTORIAL_CHAT_ID", "8737553272"))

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

TEXTO_MENU = "💜 *¡Holi! Soy Mich* 💜\n\nBienvenido a mi espacio privado 🔒\n\n¿Qué quieres hacer hoy, amor?\n\n👑 VIP - Acceso a mi canal privado\n👙 Tangas - Tangas usadas\n🔄 RENOVAR - Renovar tu VIP\n🆘 AYUDA - Hablar conmigo"
TEXTO_VIP = "👑 *VIP - Acceso Privado* 👑\n\nAcceso a mi canal privado por 1 mes.\n\n💰 *Precio:*\n🇲🇽 $200 MXN\n🇺🇸 $15 USD\n\n¿Cómo quieres pagar, amor?"
TEXTO_PAGOS = "💳 *Métodos de Pago* 💳\n\nElige cómo quieres pagar, amor:"
TEXTO_TANGAS = "👙 *Tangas Usadas* 👙\n\nTangas usadas por mí, con tu nombre y video de entrega 💋\n\n💰 *Precio:*\n🇲🇽 $900 MXN\n🇺🇸 $130 USD\n" + PP_NOMBRE + ": $140 USD\n\n¿Cómo quieres pagar?"
TEXTO_AYUDA = "🆘 *Ayuda* 🆘\n\nEscríbeme tu duda aquí mismo, amor, yo te leo 💜\n\nTe contesto en cuanto pueda."
TEXTO_NO_ENCUENTROS = "💜 Holi amor, por el momento no hago encuentros, solo contenido privado 🔒\n\nPero tengo mi VIP y mis tangas, ¿te interesa algo de eso? 😏"
TEXTO_REMITLY = "✅ *" + REM_NOMBRE + "* ✅\n\nPerfecto amor, yo reviso personalmente los pagos de " + REM_NOMBRE + " 💜\n\nMándame captura de tu pago y tu nombre con el que lo enviaste para confirmarlo."

def menu_principal():
    return InlineKeyboardMarkup([[InlineKeyboardButton("👑 VIP", callback_data="vip")], [InlineKeyboardButton("👙 TANGAS", callback_data="tangas")], [InlineKeyboardButton("🔄 RENOVAR", callback_data="renovar")], [InlineKeyboardButton("🆘 AYUDA", callback_data="ayuda")]])

def menu_pagos(tipo):
    return InlineKeyboardMarkup([[InlineKeyboardButton("🏦 Transferencia / CLABE", callback_data=f"pago_clabe_{tipo}")], [InlineKeyboardButton("🏪 " + TIENDA_NOMBRE, callback_data=f"pago_oxxo_{tipo}")], [InlineKeyboardButton("💙 " + PP_NOMBRE, callback_data=f"pago_paypal_{tipo}")], [InlineKeyboardButton("💸 " + REM_NOMBRE, callback_data=f"pago_remitly_{tipo}")], [InlineKeyboardButton("⬅️ Volver", callback_data="menu")]])

async def enviar_seguro(bot, chat_id, texto, markup=None, **kwargs):
    bc_id = usuarios.get(chat_id, {}).get("bc_id")
    extra = {}
    if bc_id:
        extra["business_connection_id"] = bc_id
    try:
        await bot.send_message(chat_id=chat_id, text=texto, parse_mode=ParseMode.MARKDOWN, reply_markup=markup, **extra, **kwargs)
    except Exception:
        try:
            await bot.send_message(chat_id=chat_id, text=texto, reply_markup=markup, **extra, **kwargs)
        except Exception as e:
            print(f"Error enviar: {e}")

async def actualizar_historial(context, user_id, nombre, texto_nuevo):
    try:
        datos = usuarios.get(user_id, {})
        hist_id = datos.get("hist_id")
        historial_previo = datos.get("historial", "")
        nombre_limpio = str(nombre).replace("*", "").replace("_", "").replace("[", "").replace("]", "")
        nuevo = (historial_previo + f"\n[{datetime.now().strftime('%d/%m %H:%M')}] {texto_nuevo}")[-3500:]
        datos["historial"] = nuevo
        usuarios[user_id] = datos
        texto = f"Historial - {nombre_limpio} (ID: {user_id})\n\n{nuevo}"
        if hist_id:
            try:
                await context.bot.edit_message_text(chat_id=HISTORIAL_CHAT_ID, message_id=hist_id, text=texto)
                return
            except Exception:
                pass
        m = await context.bot.send_message(chat_id=HISTORIAL_CHAT_ID, text=texto)
        datos["hist_id"] = m.message_id
        usuarios[user_id] = datos
    except Exception as e:
        print(f"Error historial: {e}")

async def avisar_admin(context, user_id, nombre, motivo, texto_cliente):
    try:
        username = usuarios.get(user_id, {}).get("username")
        if username:
            url_chat = f"https://t.me/{username}"
        else:
            url_chat = f"tg://user?id={user_id}"
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("📩 VER HISTORIAL", callback_data=f"hist_{user_id}")], [InlineKeyboardButton("💬 ABRIR CHAT", url=url_chat)]])
        await enviar_seguro(context.bot, ADMIN_ID, f"🔔 {motivo}\n\n👤 {nombre} (ID: {user_id})\n💬 {texto_cliente}", kb)
    except Exception as e:
        print(f"Error avisar admin: {e}")

async def start(update, context):
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu", "historial": ""})
    usuarios[user.id]["nombre"] = user.first_name
    usuarios[user.id]["username"] = getattr(user, "username", None)
    await enviar_seguro(msg.bot, msg.chat_id, TEXTO_MENU, menu_principal())

async def botones(update, context):
    q = update.callback_query
    try:
        await q.answer()
    except Exception:
        pass
    user = q.from_user
    uid = user.id
    data = q.data or ""
    usuarios.setdefault(uid, {"nombre": user.first_name, "estado": "menu", "historial": ""})
    usuarios[uid]["username"] = getattr(user, "username", None)
    bc_id = getattr(q, "business_connection_id", None) or usuarios.get(uid, {}).get("bc_id")
    if bc_id:
        usuarios[uid]["bc_id"] = bc_id
    async def editar(texto, markup=None, **kw):
        if bc_id:
            try:
                await context.bot.edit_message_text(chat_id=uid, message_id=q.message.message_id, text=texto, parse_mode=ParseMode.MARKDOWN, reply_markup=markup, business_connection_id=bc_id, **kw)
                return
            except Exception:
                try:
                    await context.bot.edit_message_text(chat_id=uid, message_id=q.message.message_id, text=texto, reply_markup=markup, business_connection_id=bc_id, **kw)
                    return
                except Exception as e:
                    print(f"Error editar business: {e}")
                    return
        try:
            await q.edit_message_text(texto, parse_mode=ParseMode.MARKDOWN, reply_markup=markup, **kw)
        except Exception:
            try:
                await q.edit_message_text(texto, reply_markup=markup, **kw)
            except Exception as e:
                print(f"Error editar: {e}")
    if data == "menu":
        usuarios[uid]["estado"] = "menu"
        await editar(TEXTO_MENU, menu_principal())
        return
    if data == "vip":
        usuarios[uid]["estado"] = "vip"
        usuarios[uid]["tanga"] = "no"
        await editar(TEXTO_VIP, InlineKeyboardMarkup([[InlineKeyboardButton("💳 Pagar VIP", callback_data="pagos_vip")], [InlineKeyboardButton("⬅️ Volver", callback_data="menu")]]))
        return
    if data == "pagos_vip":
        await editar(TEXTO_PAGOS, menu_pagos("vip"))
        return
    if data == "tangas":
        usuarios[uid]["estado"] = "tanga"
        usuarios[uid]["tanga"] = "si"
        await editar(TEXTO_TANGAS, InlineKeyboardMarkup([[InlineKeyboardButton("💳 Pagar Tanga", callback_data="pagos_tanga")], [InlineKeyboardButton("⬅️ Volver", callback_data="menu")]]))
        return
    if data == "pagos_tanga":
        await editar(TEXTO_PAGOS, menu_pagos("tanga"))
        return
    if data == "renovar":
        usuarios[uid]["estado"] = "renovar"
        await editar("🔄 *RENOVAR VIP* 🔄\n\nTu VIP dura 1 mes, amor. Si ya se te venció o se te va a vencer, paga de nuevo y te vuelvo a agregar 💜\n\n¿Con qué quieres pagar?", menu_pagos("vip"))
        return
    if data == "ayuda":
        usuarios[uid]["estado"] = "ayuda"
        await editar(TEXTO_AYUDA, InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Volver", callback_data="menu")]]))
        return
    if data.startswith("pago_clabe_"):
        tipo = data.replace("pago_clabe_", "")
        usuarios[uid]["estado"] = f"espera_comprobante_{tipo}"
        precio = "$200 MXN / $15 USD" if tipo == "vip" else "$900 MXN / $130 USD"
        await editar(f"🏦 *Transferencia - {'VIP' if tipo=='vip' else 'Tanga'}* 🏦\n\n💰 Precio: {precio}\n\n👤 Beneficiario: Michelle Heras\n🏦 Banco: {BANCO_NOMBRE}\nCLABE:\n`{CLABE}`\n\n1. Haz la transferencia\n2. Mándame captura aquí mismo, amor\n3. Escribe *Ya pagué*", InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Volver", callback_data="menu")]]))
        return
    if data.startswith("pago_oxxo_"):
        tipo = data.replace("pago_oxxo_", "")
        usuarios[uid]["estado"] = f"espera_comprobante_{tipo}"
        precio = "$200 MXN" if tipo == "vip" else "$900 MXN"
        await editar(f"🏪 *{TIENDA_NOMBRE} - {'VIP' if tipo=='vip' else 'Tanga'}* 🏪\n\n💰 Precio: {precio}\n\nTarjeta:\n`{TARJETA}`\n\n1. Deposita en {TIENDA_NOMBRE}\n2. Mándame foto del ticket aquí, amor\n3. Escribe *Ya pagué*", InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Volver", callback_data="menu")]]))
        return
    if data.startswith("pago_paypal_"):
        tipo = data.replace("pago_paypal_", "")
        usuarios[uid]["estado"] = f"espera_comprobante_{tipo}"
        precio = "$17 USD" if tipo == "vip" else "$140 USD"
        await editar(f"💙 *{PP_NOMBRE} - {'VIP' if tipo=='vip' else 'Tanga'}* 💙\n\n💰 Precio: {precio}\n\nLink:\n{PP_LINK}\n\n1. Paga en el link\n2. Mándame captura aquí, amor\n3. Escribe *Ya pagué*", InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Volver", callback_data="menu")]]), disable_web_page_preview=True)
        return
    if data.startswith("pago_remitly_"):
        tipo = data.replace("pago_remitly_", "")
        usuarios[uid]["estado"] = f"espera_comprobante_{tipo}"
        await editar(TEXTO_REMITLY, InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Volver", callback_data="menu")]]))
        await avisar_admin(context, uid, user.first_name, "💸 " + REM_NOMBRE, f"Quiere pagar por {REM_NOMBRE} - {tipo}")
        return
    if data.startswith("hist_"):
        try:
            target = int(data.replace("hist_", ""))
            h = usuarios.get(target, {}).get("historial", "Sin historial")
            nombre = usuarios.get(target, {}).get("nombre", "Cliente")
            await enviar_seguro(context.bot, ADMIN_ID, f"📩 Historial - {nombre} (ID: {target})\n\n{h}")
        except Exception:
            pass
        return
    if data.startswith("agregar_"):
        parts = data.split("_")
        try:
            target = int(parts[2])
            if parts[1] == "1mes":
                await agregar_vip(context, target, 30, q, bc_id)
            else:
                await editar(f"Escribe: /agregar {target} DIAS\nEjemplo: /agregar {target} 7")
        except Exception as e:
            print(e)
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
    await enviar_seguro(context.bot, target_id, f"🎉 *¡Listo, amor! Ya eres VIP* 🎉\n\nTe agregué por {dias} días 💜\n\nEntra aquí:\n{texto_link}\n\nSi se te vence, dale a RENOVAR.", None, disable_web_page_preview=True)
    await enviar_seguro(context.bot, ADMIN_ID, f"✅ VIP agregado: ID {target_id} por {dias} días. Vence: {fin.strftime('%d/%m/%Y %H:%M')}")
    if query:
        try:
            if bc_id:
                await context.bot.edit_message_text(chat_id=query.from_user.id, message_id=query.message.message_id, text=f"✅ Agregado {target_id} por {dias} días.\nLink enviado al cliente.", business_connection_id=bc_id)
            else:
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
        await enviar_seguro(context.bot, target_id, "💜 Holi amor, tu VIP ya se venció. Si quieres seguir, dale a RENOVAR 🔄")
        await enviar_seguro(context.bot, ADMIN_ID, f"⏰ VIP vencido y expulsado: ID {target_id}")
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

async def procesar_texto_cliente(context, uid, nombre, texto, msg_photo, responder_func):
    texto_low = texto.lower()
    usuarios.setdefault(uid, {"nombre": nombre, "estado": "menu", "historial": ""})
    usuarios[uid]["nombre"] = nombre
    if texto:
        await actualizar_historial(context, uid, nombre, texto)
    if "ayuda" in texto_low or "ayudar" in texto_low or "duda" in texto_low or "pregunta" in texto_low:
        usuarios[uid]["estado"] = "ayuda"
        await avisar_admin(context, uid, nombre, "🆘 AYUDA", texto)
        await responder_func("💜 Holi amor, ya vi tu mensaje, te contesto en cuanto pueda, ¿algo más?", None)
        return
    if any(p in texto_low for p in ["encuentro", "ver nos", "vernos", "salir", "cita", "hotel", "motel", "en persona"]):
        await responder_func(TEXTO_NO_ENCUENTROS, menu_principal())
        return
    if "remitly" in texto_low:
        await avisar_admin(context, uid, nombre, "💸 " + REM_NOMBRE, texto)
        await responder_func(TEXTO_REMITLY, None)
        return
    if "ya pag" in texto_low or "ya pague" in texto_low or "comprobante" in texto_low or msg_photo:
        estado = usuarios[uid].get("estado", "")
        tipo = "tanga" if "tanga" in estado else "vip"
        await avisar_admin(context, uid, nombre, "🧾 COMPROBANTE / YA PAGUÉ", f"{texto} - Tipo: {tipo}")
        await responder_func("✅ ¡Gracias amor! Ya lo estoy checando yo, en cuanto lo vea te agrego 💜", menu_principal())
        return
    if texto_low in ["hola", "hi", "hello", "menu", "menú", "/start"]:
        await responder_func(TEXTO_MENU, menu_principal())
        return
    if "vip" in texto_low:
        await responder_func(TEXTO_VIP, InlineKeyboardMarkup([[InlineKeyboardButton("💳 Pagar VIP", callback_data="pagos_vip")], [InlineKeyboardButton("⬅️ Volver", callback_data="menu")]]))
        return
    if "tanga" in texto_low or "tangas" in texto_low or "panty" in texto_low or "panties" in texto_low:
        await responder_func(TEXTO_TANGAS, InlineKeyboardMarkup([[InlineKeyboardButton("💳 Pagar Tanga", callback_data="pagos_tanga")], [InlineKeyboardButton("⬅️ Volver", callback_data="menu")]]))
        return
    if "renovar" in texto_low:
        await responder_func("🔄 *RENOVAR VIP* 🔄\n\n¿Con qué quieres pagar, amor?", menu_pagos("vip"))
        return
    if "pagar" in texto_low or "pago" in texto_low or "precio" in texto_low or "cuanto" in texto_low or "cuánto" in texto_low:
        await responder_func(TEXTO_PAGOS, menu_pagos("vip"))
        return
    if usuarios[uid].get("estado") == "ayuda":
        await avisar_admin(context, uid, nombre, "🆘 AYUDA", texto)
        await responder_func("💜 Ya lo vi yo, amor, ahorita te respondo.", None)
        return
    await responder_func(TEXTO_MENU, menu_principal())

async def recibir_mensaje(update, context):
    msg = update.message
    if not msg or getattr(msg.chat, "type", "") != "private":
        return
    user = msg.from_user
    if not user or user.id == ADMIN_ID:
        return
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu", "historial": ""})
    usuarios[user.id]["username"] = getattr(user, "username", None)
    texto = (getattr(msg, "text", "") or getattr(msg, "caption", "") or "").strip()
    async def responder(texto_resp, markup=None):
        try:
            await msg.reply_text(texto_resp, parse_mode=ParseMode.MARKDOWN, reply_markup=markup)
        except Exception:
            try:
                await msg.reply_text(texto_resp, reply_markup=markup)
            except Exception as e:
                print(e)
    await procesar_texto_cliente(context, user.id, user.first_name, texto, bool(getattr(msg, "photo", None)), responder)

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
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu", "historial": ""})
    usuarios[user.id]["bc_id"] = bc_id
    usuarios[user.id]["nombre"] = user.first_name
    usuarios[user.id]["username"] = getattr(user, "username", None)
    texto = (getattr(bm, "text", "") or getattr(bm, "caption", "") or "").strip()
    async def responder(texto_resp, markup=None):
        try:
            await context.bot.send_message(chat_id=user.id, text=texto_resp, parse_mode=ParseMode.MARKDOWN, reply_markup=markup, business_connection_id=bc_id)
        except Exception:
            try:
                await context.bot.send_message(chat_id=user.id, text=texto_resp, reply_markup=markup, business_connection_id=bc_id)
            except Exception as e:
                print(f"Error responder business: {e}")
    await procesar_texto_cliente(context, user.id, user.first_name, texto, bool(getattr(bm, "photo", None)), responder)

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
    app.add_handler(CallbackQueryHandler(botones))
    app.add_handler(MessageHandler(filters.TEXT | filters.PHOTO, recibir_mensaje))
    print("Bot VIP Directo - Live")
    app.run_polling(allowed_updates=["message", "business_message", "business_connection", "edited_business_message", "callback_query"])

if __name__ == "__main__":
    main()
