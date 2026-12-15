 import os
import threading
import time
from datetime import datetime, timedelta
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, TypeHandler, ContextTypes, filters
from telegram.constants import ParseMode

BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8737553272"))
GROUP_VIP_ID = int(os.environ.get("GROUP_VIP_ID", "-1002176820843"))
HISTORIAL_CHAT_ID = int(os.environ.get("HISTORIAL_CHAT_ID", "8737553272"))

# --- Flask para que Render no lo apague / UptimeRobot ---
app_web = Flask(__name__)

@app_web.route("/")
def home():
    return "Bot VIP Directo - Live", 200

def run_web():
    port = int(os.environ.get("PORT", "10000"))
    app_web.run(host="0.0.0.0", port=port)

# --- Memoria ---
# {user_id: {"nombre": str, "estado": str, "tanga": str, "dias": int, "hist_id": int}}
usuarios = {}
# {user_id: {"fin": datetime, "job": job}}
vip_activos = {}

CLABE = "014470140190434923"
TARJETA = "4915669550533218"
【entity-PAYPAL¦canonical_name=PayPal】 = "https://www.paypal.me/soyandiwin"

# --- Textos exactos ---
TEXTO_MENU = (
    "💜 *¡Holi! Soy Mich* 💜\n\n"
    "Bienvenido a mi espacio privado 🔒\n\n"
    "¿Qué quieres hacer hoy?\n\n"
    "👑 VIP - Acceso a mi canal privado\n"
    "👙 Tangas - Tangas usadas\n"
    "🔄 RENOVAR - Renovar tu VIP\n"
    "🆘 AYUDA - Hablar conmigo"
)

TEXTO_VIP = (
    "👑 *VIP - Acceso Privado* 👑\n\n"
    "Acceso a mi canal privado por 1 mes.\n\n"
    "💰 *Precio:*\n"
    "🇲🇽 $200 MXN\n"
    "🇺🇸 $15 USD\n\n"
    "¿Cómo quieres pagar?"
)

TEXTO_PAGOS = (
    "💳 *Métodos de Pago* 💳\n\n"
    "Elige cómo quieres pagar:"
)

TEXTO_TANGAS = (
    "👙 *Tangas Usadas* 👙\n\n"
    "Tangas usadas por mí, con tu nombre y video de entrega 💋\n\n"
    "💰 *Precio:*\n"
    "🇲🇽 $900 MXN\n"
    "🇺🇸 $130 USD\n"
    "【entity-PayPal¦canonical_name=PayPal】: $140 USD\n\n"
    "¿Cómo quieres pagar?"
)

TEXTO_AYUDA = (
    "🆘 *Ayuda* 🆘\n\n"
    "Escríbeme tu pregunta y Mich te va a contestar en cuanto pueda 💜\n\n"
    "Si es urgente, escribe tu duda aquí mismo."
)

TEXTO_NO_ENCUENTROS = (
    "💜 Holi, por el momento no hago encuentros, solo contenido privado 🔒\n\n"
    "Pero tengo mi VIP y mis tangas, ¿te interesa algo de eso? 😏"
)

TEXTO_REMITLY = (
    "✅ *【entity-Remitly¦canonical_name=Remitly】* ✅\n\n"
    "Perfecto, Mich revisa personalmente los pagos de 【entity-Remitly¦canonical_name=Remitly】 💜\n\n"
    "Mándame captura de tu pago y tu nombre con el que lo enviaste para confirmarlo."
)

def menu_principal():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👑 VIP", callback_data="vip")],
        [InlineKeyboardButton("👙 TANGAS", callback_data="tangas")],
        [InlineKeyboardButton("🔄 RENOVAR", callback_data="renovar")],
        [InlineKeyboardButton("🆘 AYUDA", callback_data="ayuda")],
    ])

def menu_pagos(tipo):
    # tipo = "vip" o "tanga"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏦 Transferencia / CLABE", callback_data=f"pago_clabe_{tipo}")],
        [InlineKeyboardButton("🏪 【entity-OXXO¦canonical_name=OXXO】", callback_data=f"pago_oxxo_{tipo}")],
        [InlineKeyboardButton("💙 【entity-PayPal¦canonical_name=PayPal】", callback_data=f"pago_paypal_{tipo}")],
        [InlineKeyboardButton("💸 Remitly", callback_data=f"pago_remitly_{tipo}")],
        [InlineKeyboardButton("⬅️ Volver", callback_data="menu")],
    ])

# --- Historial: un solo mensaje editable por persona en tu chat personal ---
async def actualizar_historial(context: ContextTypes.DEFAULT_TYPE, user_id, nombre, texto_nuevo):
    try:
        datos = usuarios.get(user_id, {})
        hist_id = datos.get("hist_id")
        historial_previo = datos.get("historial", "")
        nuevo = (historial_previo + f"\n[{datetime.now().strftime('%d/%m %H:%M')}] {texto_nuevo}")[-3500:]
        datos["historial"] = nuevo
        usuarios[user_id] = datos
        texto = f"📩 *Historial - {nombre}* (ID: `{user_id}`)\n\n{nuevo}"
        if hist_id:
            try:
                await context.bot.edit_message_text(chat_id=HISTORIAL_CHAT_ID, message_id=hist_id, text=texto, parse_mode=ParseMode.MARKDOWN)
                return
            except Exception:
                pass
        m = await context.bot.send_message(chat_id=HISTORIAL_CHAT_ID, text=texto, parse_mode=ParseMode.MARKDOWN)
        datos["hist_id"] = m.message_id
        usuarios[user_id] = datos
    except Exception as e:
        print(f"Error historial: {e}")

async def avisar_admin(context, user_id, nombre, motivo, texto_cliente):
    try:
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📩 VER HISTORIAL", callback_data=f"hist_{user_id}")],
            [InlineKeyboardButton("💬 ABRIR CHAT", url=f"tg://user?id={user_id}")],
        ])
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"🔔 *{motivo}*\n\n👤 {nombre} (ID: `{user_id}`)\n💬 {texto_cliente}",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=kb
        )
    except Exception as e:
        print(f"Error avisar admin: {e}")

# --- Handlers directos ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    user = msg.from_user
    usuarios.setdefault(user.id, {"nombre": user.first_name, "estado": "menu", "historial": ""})
    usuarios[user.id]["nombre"] = user.first_name
    await msg.reply_text(TEXTO_MENU, parse_mode=ParseMode.MARKDOWN, reply_markup=menu_principal())

async def botones(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    user = q.from_user
    uid = user.id
    data = q.data
    usuarios.setdefault(uid, {"nombre": user.first_name, "estado": "menu", "historial": ""})

    if data == "menu":
        usuarios[uid]["estado"] = "menu"
        await q.edit_message_text(TEXTO_MENU, parse_mode=ParseMode.MARKDOWN, reply_markup=menu_principal())
        return

    if data == "vip":
        usuarios[uid]["estado"] = "vip"
        usuarios[uid]["tanga"] = "no"
        await q.edit_message_text(TEXTO_VIP, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 Pagar VIP", callback_data="pagos_vip")],
            [InlineKeyboardButton("⬅️ Volver", callback_data="menu")],
        ]))
        return

    if data == "pagos_vip":
        await q.edit_message_text(TEXTO_PAGOS, parse_mode=ParseMode.MARKDOWN, reply_markup=menu_pagos("vip"))
        return

    if data == "tangas":
        usuarios[uid]["estado"] = "tanga"
        usuarios[uid]["tanga"] = "si"
        await q.edit_message_text(TEXTO_TANGAS, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 Pagar Tanga", callback_data="pagos_tanga")],
            [InlineKeyboardButton("⬅️ Volver", callback_data="menu")],
        ]))
        return

    if data == "pagos_tanga":
        await q.edit_message_text(TEXTO_PAGOS, parse_mode=ParseMode.MARKDOWN, reply_markup=menu_pagos("tanga"))
        return

    if data == "renovar":
        usuarios[uid]["estado"] = "renovar"
        await q.edit_message_text(
            "🔄 *RENOVAR VIP* 🔄\n\nTu VIP dura 1 mes. Si ya se te venció o se te va a vencer, paga de nuevo y te vuelvo a agregar 💜\n\n¿Con qué quieres pagar?",
            parse_mode=ParseMode.MARKDOWN, reply_markup=menu_pagos("vip"))
        return

    if data == "ayuda":
        usuarios[uid]["estado"] = "ayuda"
        await q.edit_message_text(TEXTO_AYUDA, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Volver", callback_data="menu")],
        ]))
        return

    # Pagos
    if data.startswith("pago_clabe_"):
        tipo = data.replace("pago_clabe_", "")
        usuarios[uid]["estado"] = f"espera_comprobante_{tipo}"
        precio = "$200 MXN / $15 USD" if tipo == "vip" else "$900 MXN / $130 USD"
        await q.edit_message_text(
            f"🏦 *Transferencia - {'VIP' if tipo=='vip' else 'Tanga'}* 🏦\n\n"
            f"💰 Precio: {precio}\n\n"
            f"👤 Beneficiario: Michelle Heras\n"
            f"🏦 Banco: Santander\n"
            f"CLABE:\n`{CLABE}`\n\n"
            f"1. Haz la transferencia\n"
            f"2. Mándame captura aquí mismo\n"
            f"3. Escribe *Ya pagué*",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Volver", callback_data="menu")]])
        )
        return

    if data.startswith("pago_oxxo_"):
        tipo = data.replace("pago_oxxo_", "")
        usuarios[uid]["estado"] = f"espera_comprobante_{tipo}"
        precio = "$200 MXN" if tipo == "vip" else "$900 MXN"
        await q.edit_message_text(
            f"🏪 *OXXO - {'VIP' if tipo=='vip' else 'Tanga'}* 🏪\n\n"
            f"💰 Precio: {precio}\n\n"
            f"Tarjeta:\n`{TARJETA}`\n\n"
            f"1. Deposita en OXXO\n"
            f"2. Mándame foto del ticket aquí\n"
            f"3. Escribe *Ya pagué*",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Volver", callback_data="menu")]])
        )
        return

    if data.startswith("pago_paypal_"):
        tipo = data.replace("pago_paypal_", "")
        usuarios[uid]["estado"] = f"espera_comprobante_{tipo}"
        if tipo == "vip":
            precio = "$17 USD"
        else:
            precio = "$140 USD"
        await q.edit_message_text(
            f"💙 *【entity-PayPal¦canonical_name=PayPal】 - {'VIP' if tipo=='vip' else 'Tanga'}* 💙\n\n"
            f"💰 Precio: {precio}\n\n"
            f"Link:\n{PAYPAL}\n\n"
            f"1. Paga en el link\n"
            f"2. Mándame captura aquí\n"
            f"3. Escribe *Ya pagué*",
            parse_mode=ParseMode.MARKDOWN, disable_web_page_preview=True,
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Volver", callback_data="menu")]])
        )
        return

    if data.startswith("pago_remitly_"):
        tipo = data.replace("pago_remitly_", "")
        usuarios[uid]["estado"] = f"espera_comprobante_{tipo}"
        await q.edit_message_text(TEXTO_REMITLY, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Volver", callback_data="menu")]]))
        # Avisa a admin
        await avisar_admin(context, uid, user.first_name, "💸 REMITLY", f"Quiere pagar por Remitly - {tipo}")
        return

    # Admin: historial
    if data.startswith("hist_"):
        target = int(data.replace("hist_", ""))
        h = usuarios.get(target, {}).get("historial", "Sin historial")
        nombre = usuarios.get(target, {}).get("nombre", "Cliente")
        await q.answer()
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"📩 *Historial - {nombre}* (ID: `{target}`)\n\n{h}", parse_mode=ParseMode.MARKDOWN)
        return

    # Admin: agregar VIP
    if data.startswith("agregar_"):
        # agregar_1mes_USERID o agregar_dias_USERID
        parts = data.split("_")
        # formato: agregar / 1mes / USERID  o agregar / dias / USERID
        try:
            target = int(parts[2])
            if parts[1] == "1mes":
                await agregar_vip(context, target, 30, q)
            else:
                # pedir días por comando /agregar
                await q.edit_message_text(f"Escribe: /agregar {target} DÍAS\nEjemplo: /agregar {target} 7", parse_mode=ParseMode.MARKDOWN)
        except Exception as e:
            print(e)
        return

async def agregar_vip(context, target_id, dias, query=None):
    fin = datetime.now() + timedelta(days=dias)
    vip_activos[target_id] = {"fin": fin}
    # Crear link de un solo uso
    try:
        link = await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID, member_limit=1, name=f"VIP {target_id} {dias}d")
        texto_link = link.invite_link
    except Exception as e:
        print(f"Error link: {e}")
        texto_link = "No se pudo crear el link, agrégalo manual desde el canal."
    # Avisar al cliente
    try:
        await context.bot.send_message(chat_id=target_id, text=f"🎉 *¡Listo! Ya eres VIP* 🎉\n\nTe agregué por {dias} días 💜\n\nEntra aquí:\n{texto_link}\n\nSi se te vence, dale a RENOVAR.", parse_mode=ParseMode.MARKDOWN, disable_web_page_preview=True)
    except Exception as e:
        print(e)
    # Avisar admin
    try:
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"✅ VIP agregado: ID `{target_id}` por {dias} días. Vence: {fin.strftime('%d/%m/%Y %H:%M')}", parse_mode=ParseMode.MARKDOWN)
    except Exception:
        pass
    if query:
        try:
            await query.edit_message_text(f"✅ Agregado {target_id} por {dias} días.\nLink enviado al cliente.", parse_mode=ParseMode.MARKDOWN)
        except Exception:
            pass
    # Programar expiración
    try:
        context.job_queue.run_once(expirar_vip, when=dias*24*3600, data=target_id, name=f"exp_{target_id}")
    except Exception as e:
        print(e)

async def expirar_vip(context: ContextTypes.DEFAULT_TYPE):
    target_id = context.job.data
    try:
        # Ban y luego unban para sacarlo pero dejarlo renovar después
        await context.bot.ban_chat_member(chat_id=GROUP_VIP_ID, user_id=target_id)
        await context.bot.unban_chat_member(chat_id=GROUP_VIP_ID, user_id=target_id)
        await context.bot.send_message(chat_id=target_id, text="💜 Holi, tu VIP ya se venció. Si quieres seguir, dale a RENOVAR 🔄", parse_mode=ParseMode.MARKDOWN)
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"⏰ VIP vencido y expulsado: ID `{target_id}`", parse_mode=ParseMode.MARKDOWN)
        vip_activos.pop(target_id, None)
    except Exception as e:
        print(f"Error expirar: {e}")

async def cmd_agregar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Solo admin: /agregar ID DIAS
    if update.message.from_user.id != ADMIN_ID:
        return
    try:
        target = int(context.args[0])
        dias = int(context.args[1])
        await agregar_vip(context, target, dias, None)
        await update.message.reply_text(f"✅ Agregado {target} por {dias} días.")
    except Exception:
        await update.message.reply_text("Uso: /agregar ID DIAS\nEjemplo: /agregar 123456 7")

async def cmd_aprobar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Admin responde a un cliente: /aprobar o botones desde aviso
    # Se usa desde el chat del admin: /aprobar ID
    if update.message.from_user.id != ADMIN_ID:
        return
    try:
        target = int(context.args[0])
        # Botones para admin elegir
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ AGREGAR 1 MES", callback_data=f"agregar_1mes_{target}")],
            [InlineKeyboardButton("📅 AGREGAR OTROS DÍAS", callback_data=f"agregar_dias_{target}")],
        ])
        await update.message.reply_text(f"¿Agregar VIP a {target}?", reply_markup=kb)
    except Exception:
        await update.message.reply_text("Uso: /aprobar ID")

# --- Mensajes de clientes (directo) ---
async def recibir_mensaje(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg or msg.chat.type != "private":
        return
    user = msg.from_user
    uid = user.id
    if uid == ADMIN_ID:
        return
    texto = (msg.text or msg.caption or "").strip()
    texto_low = texto.lower()
    usuarios.setdefault(uid, {"nombre": user.first_name, "estado": "menu", "historial": ""})
    usuarios[uid]["nombre"] = user.first_name

    # Guardar historial
    if texto:
        await actualizar_historial(context, uid, user.first_name, texto)

    # AYUDA tiene prioridad
    if "ayuda" in texto_low or "ayudar" in texto_low or "duda" in texto_low or "pregunta" in texto_low:
        usuarios[uid]["estado"] = "ayuda"
        await avisar_admin(context, uid, user.first_name, "🆘 AYUDA", texto)
        await msg.reply_text("💜 Ya le avisé a Mich, te contesta en cuanto pueda. ¿Algo más?", parse_mode=ParseMode.MARKDOWN)
        return

    # No encuentros
    if any(p in texto_low for p in ["encuentro", "ver nos", "vernos", "salir", "cita", "hotel", "motel", "en persona"]):
        await msg.reply_text(TEXTO_NO_ENCUENTROS, parse_mode=ParseMode.MARKDOWN, reply_markup=menu_principal())
        return

    # Remitly
    if "remitly" in texto_low:
        await avisar_admin(context, uid, user.first_name, "💸 REMITLY", texto)
        await msg.reply_text(TEXTO_REMITLY, parse_mode=ParseMode.MARKDOWN)
        return

    # Ya pagué / comprobante
    if "ya pag" in texto_low or "ya pague" in texto_low or "comprobante" in texto_low or msg.photo:
        estado = usuarios[uid].get("estado", "")
        tipo = "tanga" if "tanga" in estado else "vip"
        await avisar_admin(context, uid, user.first_name, "🧾 COMPROBANTE / YA PAGUÉ", f"{texto} - Tipo: {tipo}")
        await msg.reply_text("✅ ¡Gracias! Ya le avisé a Mich, en cuanto lo revise te agrega 💜\n\nMientras, ¿quieres ver algo más?", parse_mode=ParseMode.MARKDOWN, reply_markup=menu_principal())
        return

    # Menú por palabras
    if texto_low in ["hola", "hi", "hello", "menu", "menú", "/start"]:
        await msg.reply_text(TEXTO_MENU, parse_mode=ParseMode.MARKDOWN, reply_markup=menu_principal())
        return
    if "vip" in texto_low:
        await msg.reply_text(TEXTO_VIP, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 Pagar VIP", callback_data="pagos_vip")],
            [InlineKeyboardButton("⬅️ Volver", callback_data="menu")],
        ]))
        return
    if "tanga" in texto_low or "tangas" in texto_low or "panty" in texto_low or "panties" in texto_low:
        await msg.reply_text(TEXTO_TANGAS, parse_mode=ParseMode.MARKDOWN, reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 Pagar Tanga", callback_data="pagos_tanga")],
            [InlineKeyboardButton("⬅️ Volver", callback_data="menu")],
        ]))
        return
    if "renovar" in texto_low:
        await msg.reply_text("🔄 *RENOVAR VIP* 🔄\n\n¿Con qué quieres pagar?", parse_mode=ParseMode.MARKDOWN, reply_markup=menu_pagos("vip"))
        return
    if "pagar" in texto_low or "pago" in texto_low or "precio" in texto_low or "cuanto" in texto_low or "cuánto" in texto_low:
        await msg.reply_text(TEXTO_PAGOS, parse_mode=ParseMode.MARKDOWN, reply_markup=menu_pagos("vip"))
        return

    # Si está en estado ayuda, reenviar a admin
    if usuarios[uid].get("estado") == "ayuda":
        await avisar_admin(context, uid, user.first_name, "🆘 AYUDA", texto)
        await msg.reply_text("💜 Ya se lo pasé a Mich.", parse_mode=ParseMode.MARKDOWN)
        return

    # Default: menú
    await msg.reply_text(TEXTO_MENU, parse_mode=ParseMode.MARKDOWN, reply_markup=menu_principal())

# --- SECRETARIA: mensajes que llegan a la personal de Mich ---
async def recibir_business(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Este handler atrapa los business_message de la cuenta personal
    if not update.business_message:
        return
    msg = update.business_message
    # Ignorar mensajes que salen de Mich misma
    if msg.from_user and msg.from_user.id == ADMIN_ID:
        return
    if not msg.from_user:
        return
    user = msg.from_user
    uid = user.id
    # Convertir a mensaje normal para reutilizar la lógica
    # Creamos un Update falso con message = business_message
    update.message = msg
    # Llamar a la misma lógica de cliente
    # Pero evitar loop: si el chat no es privado, salir
    if msg.chat.type != "private":
        return
    # Reusar recibir_mensaje con el update modificado
    # Para que reply_text funcione, usamos el bot directo:
    # Guardamos historial y respondemos vía bot
    texto = (msg.text or msg.caption or "").strip()
    texto_low = texto.lower()
    usuarios.setdefault(uid, {"nombre": user.first_name, "estado": "menu", "historial": ""})
    usuarios[uid]["nombre"] = user.first_name
    if texto:
        await actualizar_historial(context, uid, user.first_name, texto)

    # Helper para responder como secretaria (vía bot, a la persona)
    async def responder(texto_resp, markup=None, **kwargs):
        await context.bot.send_message(chat_id=uid, text=texto_resp, parse_mode=ParseMode.MARKDOWN, reply_markup=markup, **kwargs)

    if "ayuda" in texto_low or "ayudar" in texto_low or "duda" in texto_low or "pregunta" in texto_low:
        usuarios[uid]["estado"] = "ayuda"
        await avisar_admin(context, uid, user.first_name, "🆘 AYUDA", texto)
        await responder("💜 Ya le avisé a Mich, te contesta en cuanto pueda. ¿Algo más?")
        return
    if any(p in texto_low for p in ["encuentro", "ver nos", "vernos", "salir", "cita", "hotel", "motel", "en persona"]):
        await responder(TEXTO_NO_ENCUENTROS, menu_principal())
        return
    if "remitly" in texto_low:
        await avisar_admin(context, uid, user.first_name, "💸 REMITLY", texto)
        await responder(TEXTO_REMITLY)
        return
    if "ya pag" in texto_low or "ya pague" in texto_low or "comprobante" in texto_low or msg.photo:
        estado = usuarios[uid].get("estado", "")
        tipo = "tanga" if "tanga" in estado else "vip"
        await avisar_admin(context, uid, user.first_name, "🧾 COMPROBANTE / YA PAGUÉ", f"{texto} - Tipo: {tipo}")
        await responder("✅ ¡Gracias! Ya le avisé a Mich, en cuanto lo revise te agrega 💜", menu_principal())
        return
    if texto_low in ["hola", "hi", "hello", "menu", "menú", "/start"]:
        await responder(TEXTO_MENU, menu_principal())
        return
    if "vip" in texto_low:
        await responder(TEXTO_VIP, InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 Pagar VIP", callback_data="pagos_vip")],
            [InlineKeyboardButton("⬅️ Volver", callback_data="menu")],
        ]))
        return
    if "tanga" in texto_low or "tangas" in texto_low or "panty" in texto_low or "panties" in texto_low:
        await responder(TEXTO_TANGAS, InlineKeyboardMarkup([
            [InlineKeyboardButton("💳 Pagar Tanga", callback_data="pagos_tanga")],
            [InlineKeyboardButton("⬅️ Volver", callback_data="menu")],
        ]))
        return
    if "renovar" in texto_low:
        await responder("🔄 *RENOVAR VIP* 🔄\n\n¿Con qué quieres pagar?", menu_pagos("vip"))
        return
    if "pagar" in texto_low or "pago" in texto_low or "precio" in texto_low or "cuanto" in texto_low or "cuánto" in texto_low:
        await responder(TEXTO_PAGOS, menu_pagos("vip"))
        return
    if usuarios[uid].get("estado") == "ayuda":
        await avisar_admin(context, uid, user.first_name, "🆘 AYUDA", texto)
        await responder("💜 Ya se lo pasé a Mich.")
        return
    await responder(TEXTO_MENU, menu_principal())

def main():
    threading.Thread(target=run_web, daemon=True).start()
    app = Application.builder().token(BOT_TOKEN).build()
    # Secretaria primero: atrapa business_message
    app.add_handler
