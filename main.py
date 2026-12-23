import os,threading,unicodedata,re,json,asyncio,urllib.request
from datetime import datetime,timedelta,time as dt_time,timezone
from zoneinfo import ZoneInfo
from flask import Flask
from telegram import Update,InlineKeyboardButton,InlineKeyboardMarkup,MessageEntity,User
from telegram.ext import Application,CommandHandler,MessageHandler,CallbackQueryHandler,ChatMemberHandler,filters,TypeHandler
from telegram.constants import ParseMode
try:
 from telegram.ext import BusinessMessageHandler,BusinessConnectionHandler
 TIENE_BUSINESS=True
except Exception:
 TIENE_BUSINESS=False
BOT_TOKEN=os.environ.get("BOT_TOKEN")
ADMIN_ID=int(os.environ.get("ADMIN_ID","8737553272"))
GROUP_VIP_ID=int(os.environ.get("GROUP_VIP_ID","-1002176820843"))
SUPABASE_URL=os.environ.get("SUPABASE_URL","https://rzfcxaxzjlisnxhfcqiw.supabase.co").rstrip("/")
SUPABASE_KEY=os.environ.get("SUPABASE_KEY","")
app_web=Flask(__name__)
@app_web.route("/")
def home(): return "Bot VIP Directo - Live",200
def run_web(): app_web.run(host="0.0.0.0",port=int(os.environ.get("PORT","10000")))
usuarios={};vip_activos={};dias_borrador={};proceso={}
VIP_SEMILLA=[(2075558298,"2027-01-14"),(6884053773,"2027-01-14"),(8808890380,"2027-01-16"),(5296689543,"2027-01-16"),(5045004673,"2027-01-16"),(7619825175,"2027-01-16"),(5350106984,"2027-01-16"),(2022991019,"2027-01-16"),(7630298223,"2027-01-16"),(8843562528,"2027-01-16"),(5458118958,"2027-01-16"),(7889022623,"2027-01-16"),(5365848234,"2027-01-16"),(6074276881,"2027-01-17"),(6069781068,"2027-01-17"),(7663243695,"2027-01-17"),(1599865613,"2027-01-17"),(1425420111,"2027-01-17"),(6487729397,"2027-01-17"),(5941843704,"2027-01-17"),(387924301,"2027-01-17"),(1008070446,"2027-01-17"),(5060435059,"2027-01-17"),(1690691438,"2027-01-17"),(7420182979,"2027-01-17"),(1605360137,"2027-01-17"),(6575557657,"2027-01-17"),(6648974768,"2027-01-17"),(1606501093,"2027-01-17"),(9011311133,"2027-01-17"),(7212771754,"2027-01-17"),(8692043450,"2027-01-17"),(1597662973,"2027-01-17"),(7250145893,"2027-01-17"),(8998483214,"2027-01-17"),(1524471817,"2027-01-17"),(1705391829,"2027-01-17"),(6511925353,"2027-01-17"),(1839070137,"2027-01-17"),(8109641585,"2027-01-17"),(6789155734,"2027-01-17"),(6660059713,"2027-01-17"),(670107648,"2027-01-18"),(7860348698,"2027-01-18"),(7474911241,"2027-01-18"),(7887440033,"2027-01-18"),(6089392529,"2027-01-18"),(8445601549,"2027-01-18"),(7309739584,"2027-01-18"),(5389636677,"2027-01-18"),(5519556297,"2027-01-18"),(6843106891,"2027-01-18"),(6573156610,"2027-01-18"),(6619663320,"2027-01-18"),(7601381090,"2027-01-18")]
CLABE="014470140190434923";TARJETA="4915669550533218"
PP_LINK="https://www.pay"+"pal.me/soyandiwin";REM_LINK="https://remit.ly/pay/michelleh9002"
BANCO_NOMBRE="Sant"+"ander";TIENDA_NOMBRE="OX"+"XO";REM_NOMBRE="Rem"+"itly";PP_NOMBRE="Pay"+"Pal"
MESES_ES=["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"]
ZONA_MEXICO=ZoneInfo("America/Mexico_City")
CORTE_PROMO=datetime(2026,12,25,1,0,0,tzinfo=ZONA_MEXICO)
INICIO_ULTIMA_HORA=datetime(2026,12,25,0,0,0,tzinfo=ZONA_MEXICO)
def en_promo(): return datetime.now(ZONA_MEXICO)<CORTE_PROMO
def en_ultima_hora(): return INICIO_ULTIMA_HORA<=datetime.now(ZONA_MEXICO)<CORTE_PROMO
def aviso_promo():
 return "🔥🚨 ¡ÚLTIMA HORA DE PROMO! 🚨🔥\n⏰ Se acaba hoy a las 12:59 AM, después regresa a precio normal.\n\n" if en_ultima_hora() else "🔥 PROMO hasta el 25 a las 12:59 AM 🔥\n\n"
def formatear_fecha(f):
 if f.tzinfo is not None: f=f.astimezone(ZONA_MEXICO)
 return f"{f.day} de {MESES_ES[f.month-1].lower()} de {f.year}"
def normalizar(s):
 if not s: return ""
 s="".join(c for c in unicodedata.normalize("NFD",s.lower().strip()) if unicodedata.category(c)!="Mn")
 return re.sub(r"\s+"," ",re.sub(r"[^a-z0-9 ]"," ",s)).strip()
def contiene(t,p): return any(x in t for x in p)
def texto_dias(d): return "1 día" if d==1 else f"{d} días"
def _sb(metodo,ruta,datos=None):
 if not SUPABASE_KEY: return None
 req=urllib.request.Request(f"{SUPABASE_URL}/rest/v1/{ruta}",data=json.dumps(datos).encode() if datos is not None else None,method=metodo)
 req.add_header("apikey",SUPABASE_KEY);req.add_header("Authorization",f"Bearer {SUPABASE_KEY}")
 req.add_header("Content-Type","application/json");req.add_header("Prefer","resolution=merge-duplicates,return=representation")
 try:
  with urllib.request.urlopen(req,timeout=15) as r:
   t=r.read().decode();return json.loads(t) if t else []
 except Exception as e:
  print(f"Error Supabase {metodo} {ruta}: {e}",flush=True);return None
async def guardar_vip_supabase(uid):
 d=vip_activos.get(uid)
 if not d or not d.get("fin"): return False
 fin=d["fin"]
 if fin.tzinfo is None: fin=fin.replace(tzinfo=timezone.utc)
 fila={"user_id":uid,"nombre":usuarios.get(uid,{}).get("nombre",""),"vence":fin.astimezone(timezone.utc).isoformat(),"link":d.get("link"),"bc_id":d.get("bc_id") or usuarios.get(uid,{}).get("bc_id"),"dias":d.get("dias",30),"actualizado":datetime.now(timezone.utc).isoformat()}
 return await asyncio.to_thread(_sb,"POST","vip_activos?on_conflict=user_id",fila) is not None
async def borrar_vip_supabase(uid): await asyncio.to_thread(_sb,"DELETE",f"vip_activos?user_id=eq.{uid}",None)
async def cargar_vip_supabase(app):
 filas=await asyncio.to_thread(_sb,"GET","vip_activos?select=*",None)
 if not filas: return 0
 ahora=datetime.now(timezone.utc);n=0
 for fila in filas:
  try:
   uid=int(fila["user_id"]);vence=datetime.fromisoformat(str(fila["vence"]).replace("Z","+00:00"))
   if vence.tzinfo is None: vence=vence.replace(tzinfo=timezone.utc)
   vip_activos[uid]={"fin":vence,"link":fila.get("link"),"dias":fila.get("dias",30),"bc_id":fila.get("bc_id")}
   if fila.get("bc_id"): usuarios.setdefault(uid,{})["bc_id"]=fila["bc_id"]
   if fila.get("nombre"): usuarios.setdefault(uid,{})["nombre"]=fila["nombre"]
   if getattr(app,"job_queue",None): app.job_queue.run_once(expirar_vip,when=max(1,int((vence-ahora).total_seconds())),data=uid,name=f"exp_{uid}")
   n+=1
  except Exception as e: print(e,flush=True)
 return n
async def sembrar_vip(app):
 ahora=datetime.now(ZONA_MEXICO);nuevos=fallos=0
 for uid,fecha in VIP_SEMILLA:
  if uid in vip_activos: continue
  fin=datetime.strptime(fecha+" 23:59","%Y-%m-%d %H:%M").replace(tzinfo=ZONA_MEXICO)
  if fin<=ahora: continue
  vip_activos[uid]={"fin":fin.astimezone(timezone.utc),"link":None,"dias":30,"bc_id":usuarios.get(uid,{}).get("bc_id")}
  if await guardar_vip_supabase(uid): nuevos+=1
  else: fallos+=1
  if getattr(app,"job_queue",None): app.job_queue.run_once(expirar_vip,when=max(1,int((fin-ahora).total_seconds())),data=uid,name=f"exp_{uid}")
 return nuevos,fallos
def teclado_dias(t,b):
 return InlineKeyboardMarkup([[InlineKeyboardButton(x,callback_data=f"dias_d_{t}_{x}") for x in "123"],[InlineKeyboardButton(x,callback_data=f"dias_d_{t}_{x}") for x in "456"],[InlineKeyboardButton(x,callback_data=f"dias_d_{t}_{x}") for x in "789"],[InlineKeyboardButton("C",callback_data=f"dias_c_{t}"),InlineKeyboardButton("0",callback_data=f"dias_d_{t}_0"),InlineKeyboardButton("⌫",callback_data=f"dias_b_{t}")],[InlineKeyboardButton("❌ CANCELAR",callback_data=f"dias_x_{t}")],[InlineKeyboardButton("✅ CONFIRMAR",callback_data=f"dias_ok_{t}")]])
def texto_dias_pantalla(t,b): return f"📅 ¿Por cuántos días quieres agregar a {t}?\n\nDías: {b or '0'}\n\n✍️ Pícale a los números:\n\n❌ Si te equivocaste pícale CANCELAR"
def mensaje_ya_eres_vip(dias,fecha,link,reenvio=False):
 titulo="🎉 ¡YUJUU, AMOR! ¡Ya eres VIP! 😈💋" if not reenvio else "🎉 ¡YUJUU, AMOR! ¡Aquí tienes tu nuevo enlace! 😈💋"
 return f"{titulo}\n\n💕 Tienes {texto_dias(dias)} para disfrutar de todo mi contenido exclusivo.\n\n📅 Tu VIP vence el {fecha}.\n\n👇 ¡Aquí tienes tu enlace para entrar a mi Grupo VIP!\n\n🔗 {link}\n\n⚠️ IMPORTANTE:\n\n* El enlace solo se puede utilizar UNA SOLA VEZ.\n* Tienes 24 horas para utilizarlo.\n* Si el enlace vence, escribe “LINK” para solicitar uno nuevo.\n\n💜 ¡Disfruta mucho tu estancia en mi VIP, amor! 😘🎀\n\nMich Ivy 💋"
def texto_info_general():
 linea=(aviso_promo()+"🎀 GRUPO VIP — $100 MXN / $7 USD\n🌸 Acceso por 1 mes. Precio normal $200 MXN / $15 USD.") if en_promo() else "🎀 GRUPO VIP — $200 MXN / $15 USD\n🌸 Acceso por 1 mes."
 return "💕 ¡Holaaa, amor! 💕\n\n"+linea+"\n\n¿Qué incluye mi Grupo VIP? ⭐️\n\n💋 Videos de sexo oral\n🍑 Videos de sexo anal\n🔥 Videos cogiendo\n💕 Videos de colaboraciones\n🎀 Fotos en lencería\n❤️‍🔥 Fotos sin censura\n🔴 Lives en vivo\n\n✨ ¡Y MUCHO MÁS!\n\n😍 Más de 100 videos y 400 fotografías disponibles para disfrutar.\n\n💎 Contenido exclusivo y actualizaciones constantes para que siempre tengas algo nuevo que ver.\n\n━━━━━━━━━━━━━━\n\n🎀 VENTA DE TANGAS USADAS 🎀\n\n🇲🇽 México: $900 MXN\n🇺🇸 USA: $130 USD\n\n📦 ¡Envío incluido!\n\n━━━━━━━━━━━━━━\n\n💌 ¿QUIERES UNIRTE?\n\n👉 Escribe la palabra “PAGAR” para recibir mis métodos de pago. 💖\n\n⚠️ IMPORTANTE:\n🚫 NO REALIZO ENCUENTROS.\n🚫 NO HAGO VIDEOLLAMADAS.\n\n💋 Gracias por tu interés, amor. ¡Te espero en mi VIP! 💕"
def texto_pagos_mexico():
 precio="$100 MXN" if en_promo() else "$200 MXN";promo=aviso_promo() if en_promo() else ""
 return "💖 ¡MÉTODOS DE PAGO - MÉXICO! 💖\n\n"+promo+"Solo para Grupo VIP, amor. 💋\n\n━━━━━━━━━━━━━━\n\n💳 1. TRANSFERENCIA\n\n🏦 Banco: "+BANCO_NOMBRE+"\n👤 Beneficiario: Michelle Heras\n📝 Concepto: Tu usuario de Telegram\n\n🔢 CLABE - Toca para copiar:\n<code>"+CLABE+"</code>\n\n💰 Grupo VIP: "+precio+"\n\n━━━━━━━━━━━━━━\n\n📍 2. EFECTIVO EN "+TIENDA_NOMBRE+"\n\n🔢 Tarjeta - Toca para copiar:\n<code>"+TARJETA+"</code>\n\n💰 Grupo VIP: "+precio
def texto_pagos_usa():
 if en_promo(): pr,pp,promo="$7 USD","$9 USD",aviso_promo().replace("12:59 AM","12:59 AM hora México")
 else: pr,pp,promo="$15 USD","$17 USD",""
 return "🇺🇸 MÉTODOS DE PAGO - USA\n\n"+promo+"Solo para Grupo VIP.\n\n━━━━━━━━━━━━━━\n\n💸 1. "+REM_NOMBRE+"\n\n🔗 "+REM_LINK+"\n\n💰 Grupo VIP: "+pr+"\n\n━━━━━━━━━━━━━━\n\n💳 2. "+PP_NOMBRE+"\n\n🔗 "+PP_LINK+"\n\n💰 Grupo VIP: "+pp+"\n\n✨ Precios finales con comisión incluida.\n\n━━━━━━━━━━━━━━\n\n💌 DESPUÉS DE PAGAR:\n\n1. 💖 Escribe “YA PAGUÉ”\n2. 📸 Manda foto de tu comprobante aquí mismo\n3. 🎀 Espera la confirmación\n\n💋 Gracias por apoyar mi contenido, amor."
TEXTO_RENOVAR_CLIENTE="💕 ¡Claro que sí, amor! ¡Vamos a renovar tu VIP! 💖\n\nTe mando de nuevo mis métodos de pago, es lo mismo que la primera vez. 🎀\n\nDespués de pagar, manda tu comprobante aquí mismo y Mich te vuelve a agregar. 💋"
TEXTO_LINK_CLIENTE="💕 ¡Claro que sí, amor! 💖\n\nYa le avisé a Mich Ivy que se te venció tu enlace sin usarlo. 🎀\n\n✨ En breve te manda uno nuevo, no tienes que pagar otra vez porque tú ya pagaste.\n\n💋 ¡Gracias por avisarme!"
TEXTO_MENU_REINTEGRACION="💕 ¡Holaaa, amor! 💖\n\nSoy el asistente virtual de Mich Ivy 🎀 Estoy aquí para ayudarte.\n\n✨ ¿QUÉ INFORMACIÓN BUSCAS?\n\n💎 Información VIP: Descubre qué contenido exclusivo encontrarás en mi Grupo VIP: fotos, videos y mucho más. 🔥\n\n💳 Pagar: Consulta mis métodos de pago y solicita los datos para realizar tu compra.\n\n🔄 Renovar: Si tu suscripción venció, escribe RENOVAR para volver a entrar.\n\n🔗 Link: Si ya pagaste, pero tu enlace venció sin utilizarlo, escribe LINK para solicitar uno nuevo.\n\n💌 Ayuda: Escribe AYUDA + tu pregunta para recibir atención personalizada.\n\n📝 Ejemplo: AYUDA, ¿puedo comprar contenido individual?\n\n💕 Mich Ivy te responderá personalmente en cuanto esté disponible.\n\n🎀 ¡Gracias por escribirme, amor! 😘"
TEXTO_AYUDA_LISTO="💕 ¡Listo, amor! 💖\n\nMich Ivy ya fue notificada de tu pregunta y te responderá personalmente en cuanto esté disponible. 🎀\n\n✨ Gracias por tu paciencia y por esperar un poquito.\n\n💋 ¡En breve estaremos contigo!"
TEXTO_ENCUENTROS="💕 ¡Hola, amor! 💖\n\nGracias por tu interés, pero quiero aclararte que:\n\n🚫 No realizo encuentros personales.\n🚫 No ofrezco servicios de escort.\n🚫 No realizo videollamadas.\n\n🎀 Mi contenido es exclusivamente digital y está disponible a través de mi Grupo VIP.\n\n¡Gracias por comprenderlo! 💋💕"
TEXTO_TANGAS_INFO="🎀 ¡Claro que sí, amor! 💕\n\nLo de las tanguitas lo ve Mich Ivy personalmente, no es por el Grupo VIP.\n\n💌 Escríbele a Mich con tu pregunta y ella te atiende, te muestra las disponibles y te pasa los datos de envío.\n\n✨ Si lo que quieres es entrar al Grupo VIP, escribe “PAGAR” y te mando los métodos de pago del VIP."
TEXTO_COMPROBANTE_RECIBIDO="💕 ¡Comprobante recibido, amor! 💖\n\nTu pago se está verificando. 🎀\n\n✨ En breve, Mich Ivy te confirmará y te agregará personalmente al Grupo VIP para que puedas disfrutar de todo el contenido exclusivo. 😈💋\n\n¡Gracias por tu compra! 💕"
TEXTO_COMPROBANTE_TANGA="💕 ¡Comprobante recibido, amor! 💖\n\nMich Ivy ya lo recibió. 🎀\n\n✨ Ella te va a atender personalmente para lo de tu pedido, no es por el Grupo VIP.\n\n¡Gracias, amor! 💋"
TEXTO_VENCIDO="¡Holiii, amor! 💕\n\nTu suscripción VIP ha vencido. 🥺\n\n¿Te gustaría volver a disfrutar de mi contenido exclusivo? 💋\n\n👉 Escribe “RENOVAR” y vuelve a entrar a mi Grupo VIP. 🎀"
TEXTO_PIDE_COMPROBANTE="💜 ¡Hola, amor! Por favor, envíame tu comprobante de pago para verificarlo y agregarte a mi Grupo VIP. 🥰\n\n¡En cuanto confirme tu pago, te daré acceso a todo mi contenido exclusivo! 💋🎀"
TEXTO_VERIFICACION="💕 ¡Hola, amor! 💖\n\nTu pago ya está en verificación. 🎀\n\nEn cuanto Mich Ivy lo confirme, te manda tu acceso a mi Grupo VIP. 💋\n\n¡Gracias por tu paciencia, amor! 🥰"
TEXTO_YA_ADENTRO="💕 ¡Hola, amor! 💖\n\nTú ya estás adentro de mi Grupo VIP. 🎀\n\nTu enlace era de un solo uso, por eso ya no abre otra vez, pero no lo necesitas porque ya entraste.\n\n🔍 Busca “Mich Ivy Grupo VIP” en tus chats, ahí está. 💋\n\n¡Disfruta mi contenido, amor! 🥰"
TEXTO_LINK_VERIFICACION="💕 ¡Hola, amor! 💖\n\nTu pago aún está en verificación. 🎀\n\n✨ En breve, en cuanto Mich Ivy lo confirme, se te enviará tu link para entrar a mi Grupo VIP. 😈💋\n\n¡Gracias por tu paciencia, amor! 🥰"
TEXTO_LINK_SIN_PAGO="💕 ¡Hola, amor! 💖\n\nTodavía no tienes un pago registrado para mi Grupo VIP. 🎀\n\n✨ Si quieres entrar, escribe PAGAR y te mando mis métodos de pago. 💋\n\n¡Te espero en mi VIP, amor! 😘"
async def enviar_seguro(bot,chat_id,texto,markup=None,parse_mode=None,**kw):
 try: await bot.send_message(chat_id=chat_id,text=texto,parse_mode=parse_mode,reply_markup=markup,**kw)
 except Exception:
  try: await bot.send_message(chat_id=chat_id,text=texto,reply_markup=markup,**kw)
  except Exception as e: print(e,flush=True)
async def enviar_a_cliente_bot(bot,uid,texto,**kw):
 bc=usuarios.get(uid,{}).get("bc_id") or vip_activos.get(uid,{}).get("bc_id")
 if bc:
  try:
   await bot.send_message(chat_id=uid,text=texto,business_connection_id=bc,**kw);return True
  except Exception as e: print(e,flush=True)
 await enviar_seguro(bot,uid,texto,None,**kw);return False
async def enviar_a_cliente(context,uid,texto,**kw): return await enviar_a_cliente_bot(context.bot,uid,texto,**kw)
async def obtener_username(context,uid):
 u=usuarios.get(uid,{}).get("username")
 if u: return u
 try:
  chat=await context.bot.get_chat(uid);username=getattr(chat,"username",None)
  if username: usuarios.setdefault(uid,{})["username"]=username;return username
 except Exception: pass
 return None
async def avisar_admin(context,uid,nombre,motivo,texto_cliente,photo_file_id=None,es_vip_pago=False,es_link=False):
 username=await obtener_username(context,uid)
 linea=f"👤 {nombre} (@{username}) (ID: {uid})" if username else f"👤 {nombre} (ID: {uid})"
 filas=[]
 if username: filas.append([InlineKeyboardButton("💬 ABRIR CHAT",url=f"https://t.me/{username}")])
 else: filas.append([InlineKeyboardButton("💬 ABRIR CHAT",callback_data=f"abrir_chat_{uid}")])
 if es_link:
  filas.append([InlineKeyboardButton("🔗 REENVIAR LINK - VIP",callback_data=f"reenviar_link_{uid}")])
  filas.append([InlineKeyboardButton("✅ AGREGAR 1 MES - VIP",callback_data=f"agregar_1mes_{uid}")])
 elif es_vip_pago:
  filas.append([InlineKeyboardButton("✅ AGREGAR 1 MES - VIP",callback_data=f"agregar_1mes_{uid}")])
  filas.append([InlineKeyboardButton("📅 AGREGAR OTROS DÍAS - VIP",callback_data=f"agregar_dias_{uid}")])
 kb=InlineKeyboardMarkup(filas)
 texto=f"🔔 {motivo}\n\n{linea}\n💬 {texto_cliente}"
 if photo_file_id:
  try: await context.bot.send_photo(chat_id=ADMIN_ID,photo=photo_file_id,caption=texto,reply_markup=kb);return
  except Exception as e: print(f"avisar_admin foto+botones {uid}: {e}",flush=True)
  try: await context.bot.send_photo(chat_id=ADMIN_ID,photo=photo_file_id,caption=texto);return
  except Exception as e: print(f"avisar_admin foto sola {uid}: {e}",flush=True)
 try: await context.bot.send_message(chat_id=ADMIN_ID,text=texto,reply_markup=kb);return
 except Exception as e: print(f"avisar_admin texto+botones {uid}: {e}",flush=True)
 try: await context.bot.send_message(chat_id=ADMIN_ID,text=texto);return
 except Exception as e: print(f"avisar_admin texto solo {uid}: {e}",flush=True)
 await context.bot.send_message(chat_id=ADMIN_ID,text=f"🔔 {motivo}\n{linea}\n💬 {texto_cliente}")
async def editar_pantalla_dias(q,t,b):
 try:
  if getattr(q.message,"photo",None) or getattr(q.message,"caption",None): await q.edit_message_caption(caption=texto_dias_pantalla(t,b),reply_markup=teclado_dias(t,b))
  else: await q.edit_message_text(texto_dias_pantalla(t,b),reply_markup=teclado_dias(t,b))
 except Exception:
  try: await q.message.delete()
  except Exception: pass
  await q.message.reply_text(texto_dias_pantalla(t,b),reply_markup=teclado_dias(t,b))
async def start(update,context):
 msg=update.message
 if not msg: return
 usuarios.setdefault(msg.from_user.id,{"nombre":msg.from_user.first_name,"estado":"menu"})
 if getattr(msg.from_user,"username",None): usuarios[msg.from_user.id]["username"]=msg.from_user.username
 await enviar_seguro(msg.bot,msg.chat_id,texto_info_general(),None)
async def cmd_ping(update,context):
 if update.message: await update.message.reply_text("✅ Bot vivo y respondiendo")
async def cmd_agregar(update,context):
 msg=update.message
 if not msg or msg.from_user.id!=ADMIN_ID: return
 try:
  target=int(context.args[0]);dias=int(context.args[1]) if len(context.args)>1 else 30
  if dias<=0 or dias>365: raise ValueError
 except Exception: await msg.reply_text("Uso: /agregar ID 30\nEjemplo: /agregar 1395864758 30");return
 await agregar_vip(context,target,dias,None)
 link=vip_activos.get(target,{}).get("link")
 if link: await msg.reply_text(f"🔗 Link de respaldo de {target}:\n{link}\n\nSi no le llegó solo, cópiaselo tú en su chat.")
async def cmd_lista(update,context):
 msg=update.message
 if not msg or msg.from_user.id!=ADMIN_ID: return
 if not vip_activos: await msg.reply_text("📋 No hay VIP guardados en memoria.");return
 lineas=[f"📋 VIP guardados: {len(vip_activos)}",""]
 for uid,d in sorted(vip_activos.items(),key=lambda x:x[1].get("fin") or datetime.now(timezone.utc)):
  fin=d.get("fin");lineas.append(f"👤 {usuarios.get(uid,{}).get('nombre','')} (ID: {uid})\n📅 Vence: {formatear_fecha(fin) if fin else 'sin fecha'} {fin.astimezone(ZONA_MEXICO).strftime('%I:%M %p') if fin and fin.tzinfo else ''}")
 texto="\n\n".join(lineas)
 for i in range(0,len(texto),3500): await msg.reply_text(texto[i:i+3500])
async def cmd_registrar(update,context):
 msg=update.message
 if not msg or msg.from_user.id!=ADMIN_ID: return
 try:
  target=int(context.args[0]);fin=datetime.strptime(context.args[1]+" "+context.args[2],"%Y-%m-%d %H:%M").replace(tzinfo=ZONA_MEXICO);dias=int(context.args[3]) if len(context.args)>3 else 30
 except Exception: await msg.reply_text("Uso: /registrar ID 2027-01-15 18:30 30");return
 proceso.pop(target,None)
 viejo=vip_activos.get(target,{})
 if viejo.get("link"):
  try: await context.bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID,invite_link=viejo["link"])
  except Exception: pass
 vip_activos[target]={"fin":fin.astimezone(timezone.utc),"link":None,"dias":dias,"bc_id":viejo.get("bc_id") or usuarios.get(target,{}).get("bc_id")}
 error=None
 try:
  link=(await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID,member_limit=1,expire_date=datetime.now(timezone.utc)+timedelta(hours=24),name=f"VIP {target} {dias}d")).invite_link
  vip_activos[target]["link"]=link
 except Exception as e:
  error=str(e);link="No se pudo crear el link, agrégalo manual desde el grupo. Revisa que el bot sea ADMIN del grupo VIP con permiso de invitar."
 guardado=await guardar_vip_supabase(target)
 await enviar_a_cliente(context,target,mensaje_ya_eres_vip(dias,formatear_fecha(fin),link,False),disable_web_page_preview=True)
 if getattr(context,"job_queue",None):
  for j in context.job_queue.get_jobs_by_name(f"exp_{target}"): j.schedule_removal()
  context.job_queue.run_once(expirar_vip,when=max(1,int((fin-datetime.now(ZONA_MEXICO)).total_seconds())),data=target,name=f"exp_{target}")
 texto=f"✅ Registrado {target}\n📅 Vence: {formatear_fecha(fin)} {fin.strftime('%I:%M %p')} hora México\n{'💾 Guardado en Supabase ✅' if guardado else '⚠️ NO SE GUARDÓ EN SUPABASE ⚠️ avísame'}\n🔗 acceso enviado"
 if error: texto+=f"\n⚠️ OJO link falló: {error}"
 elif vip_activos[target].get("link"): texto+=f"\n\n🔗 Link de respaldo de {target}:\n{link}\n\nSi no le llegó solo, cópiaselo tú en su chat."
 await msg.reply_text(texto)
async def botones(update,context):
 q=update.callback_query
 if not q: return
 try: await q.answer()
 except Exception: pass
 data=q.data or ""
 try:
  if data.startswith("abrir_chat_"):
   t=int(data[11:]);nombre=usuarios.get(t,{}).get("nombre","Cliente")
   texto=f"👤 {nombre} (ID: {t})\n\n👆 Pícale a su nombre para abrir su chat"
   await context.bot.send_message(chat_id=q.message.chat_id,text=texto,entities=[MessageEntity(type=MessageEntity.TEXT_MENTION,offset=3,length=len(nombre),user=User(id=t,first_name=nombre,is_bot=False))])
   return
  if data.startswith("dias_d_"):
   p=data.split("_");t=int(p[2]);actual=dias_borrador.get(t,"")
   if len(actual)>=3 or (actual=="" and p[3]=="0") or int(actual+p[3])>365: return
   dias_borrador[t]=actual+p[3];await editar_pantalla_dias(q,t,dias_borrador[t]);return
  if data.startswith("dias_b_"):
   t=int(data.split("_")[2]);dias_borrador[t]=dias_borrador.get(t,"")[:-1];await editar_pantalla_dias(q,t,dias_borrador[t]);return
  if data.startswith("dias_c_"):
   t=int(data.split("_")[2]);dias_borrador[t]="";await editar_pantalla_dias(q,t,"");return
  if data.startswith("dias_x_"):
   t=int(data.split("_")[2]);dias_borrador.pop(t,None)
   if getattr(q.message,"photo",None) or getattr(q.message,"caption",None): await q.edit_message_caption(caption=f"❌ Cancelado. No se agregó a {t}.",reply_markup=None)
   else: await q.edit_message_text(f"❌ Cancelado. No se agregó a {t}.",reply_markup=None)
   return
  if data.startswith("dias_ok_"):
   t=int(data.split("_")[2]);b=dias_borrador.get(t,"")
   if not b or b=="0": await q.answer("Primero pícale a un número",show_alert=True);return
   dias_borrador.pop(t,None);await agregar_vip(context,t,int(b),q);return
  if data.startswith("reenviar_link_"): await reenviar_link_vip(context,int(data[14:]),q);return
  if data.startswith("agregar_dias_"):
   t=int(data[13:]);dias_borrador[t]=""
   if getattr(q.message,"photo",None) or getattr(q.message,"caption",None): await q.edit_message_caption(caption=texto_dias_pantalla(t,""),reply_markup=teclado_dias(t,""))
   else: await q.edit_message_text(texto_dias_pantalla(t,""),reply_markup=teclado_dias(t,""))
   return
  if data.startswith("agregar_1mes_"): await agregar_vip(context,int(data[13:]),30,q);return
 except Exception as e:
  print(e,flush=True);await enviar_seguro(context.bot,q.message.chat_id,f"❌ Error botón: {e}",None)
async def agregar_vip(context,uid,dias,query=None):
 proceso.pop(uid,None)
 viejo=vip_activos.get(uid,{}).get("link")
 if viejo:
  try: await context.bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID,invite_link=viejo)
  except Exception: pass
 fin=datetime.now(timezone.utc)+timedelta(days=dias);fecha=formatear_fecha(fin);error=None
 try:
  link=(await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID,member_limit=1,expire_date=datetime.now(timezone.utc)+timedelta(hours=24),name=f"VIP {uid} {dias}d")).invite_link
 except Exception as e:
  error=str(e);link="No se pudo crear el link, agrégalo manual desde el grupo. Revisa que el bot sea ADMIN del grupo VIP con permiso de invitar."
 vip_activos[uid]={"fin":fin,"link":link if not error else None,"dias":dias,"bc_id":usuarios.get(uid,{}).get("bc_id")}
 guardado=await guardar_vip_supabase(uid)
 await enviar_a_cliente(context,uid,mensaje_ya_eres_vip(dias,fecha,link,False),disable_web_page_preview=True)
 texto=f"✅ Agregado {uid} por {texto_dias(dias)}.\n📅 Termina: {fecha}\n🔗 acceso enviado\n{'💾 Guardado en Supabase ✅' if guardado else '⚠️ NO SE GUARDÓ EN SUPABASE ⚠️'}"
 if error: texto+=f"\n⚠️ OJO link falló: {error}"
 if query and query.message:
  try:
   if getattr(query.message,"photo",None) or getattr(query.message,"caption",None): await query.edit_message_caption(caption=texto,reply_markup=None)
   else: await query.edit_message_text(texto)
  except Exception: await enviar_seguro(context.bot,query.message.chat_id,texto,None)
 else: await enviar_seguro(context.bot,ADMIN_ID,texto,None)
 if getattr(context,"job_queue",None):
  for j in context.job_queue.get_jobs_by_name(f"exp_{uid}"): j.schedule_removal()
  context.job_queue.run_once(expirar_vip,when=dias*24*3600,data=uid,name=f"exp_{uid}")
async def reenviar_link_vip(context,uid,query=None):
 proceso.pop(uid,None);d=vip_activos.get(uid)
 try:
  if d and d.get("link"):
   try: await context.bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID,invite_link=d["link"])
   except Exception: pass
  link=(await context.bot.create_chat_invite_link(chat_id=GROUP_VIP_ID,member_limit=1,expire_date=datetime.now(timezone.utc)+timedelta(hours=24),name=f"REENVIO {uid}")).invite_link
 except Exception as e: await enviar_seguro(context.bot,ADMIN_ID,f"❌ No pude reenviar link a {uid}: {e}",None);return
 if d:
  d["link"]=link;await guardar_vip_supabase(uid)
  await enviar_a_cliente(context,uid,mensaje_ya_eres_vip(d.get("dias",30),formatear_fecha(d["fin"]) if d.get("fin") else "fecha guardada",link,True),disable_web_page_preview=True)
  texto=f"✅ Reenviado link a {uid}.\n📅 Su VIP sigue venciendo el: {formatear_fecha(d['fin']) if d.get('fin') else 'fecha guardada'}\n🔗 nuevo acceso enviado - NO se le cobró de nuevo"
 else:
  await enviar_a_cliente(context,uid,mensaje_ya_eres_vip(30,"fecha guardada",link,True),disable_web_page_preview=True)
  texto=f"✅ Reenviado link a {uid} (sin fecha guardada)."
 if query and query.message:
  try:
   if getattr(query.message,"photo",None) or getattr(query.message,"caption",None): await query.edit_message_caption(caption=texto,reply_markup=None)
   else: await query.edit_message_text(texto)
  except Exception: await enviar_seguro(context.bot,query.message.chat_id,texto,None)
 else: await enviar_seguro(context.bot,ADMIN_ID,texto,None)
async def hacer_vencimiento(bot,uid):
 d=vip_activos.get(uid)
 if not d: return
 if d.get("bc_id"): usuarios.setdefault(uid,{})["bc_id"]=d["bc_id"]
 if d.get("link"):
  try: await bot.revoke_chat_invite_link(chat_id=GROUP_VIP_ID,invite_link=d["link"])
  except Exception: pass
 try: await bot.ban_chat_member(chat_id=GROUP_VIP_ID,user_id=uid)
 except Exception: pass
 try: await bot.unban_chat_member(chat_id=GROUP_VIP_ID,user_id=uid)
 except Exception: pass
 await enviar_a_cliente_bot(bot,uid,TEXTO_VENCIDO)
 await enviar_seguro(bot,ADMIN_ID,f"⏰ VIP vencido de {uid}.\nLink revocado y eliminado del grupo.",None)
 vip_activos.pop(uid,None);proceso.pop(uid,None);await borrar_vip_supabase(uid)
async def expirar_vip(context): await hacer_vencimiento(context.bot,context.job.data)
async def revision_diaria(context):
 ahora=datetime.now(timezone.utc)
 for uid,d in list(vip_activos.items()):
  fin=d.get("fin")
  if fin and fin.tzinfo is None: fin=fin.replace(tzinfo=timezone.utc)
  if fin and ahora>=fin: await hacer_vencimiento(context.bot,uid)
async def ya_esta_en_grupo(context,uid):
 try:
  m=await context.bot.get_chat_member(chat_id=GROUP_VIP_ID,user_id=uid)
  return getattr(m,"status","") in ("member","administrator","creator","restricted")
 except Exception: return False
async def revisar_entrada_grupo(update,context):
 cm=getattr(update,"chat_member",None)
 if not cm or getattr(cm.chat,"id",None)!=GROUP_VIP_ID: return
 viejo=getattr(getattr(cm,"old_chat_member",None),"status","")
 nuevo_miembro=getattr(cm,"new_chat_member",None)
 nuevo=getattr(nuevo_miembro,"status","")
 if viejo not in ("left","kicked") or nuevo not in ("member","restricted"): return
 user=getattr(nuevo_miembro,"user",None)
 if not user or user.id==ADMIN_ID or getattr(user,"is_bot",False): return
 d=vip_activos.get(user.id);fin=d.get("fin") if d else None
 if fin and fin.tzinfo is None: fin=fin.replace(tzinfo=timezone.utc)
 if d and fin and fin>datetime.now(timezone.utc): return
 try: await context.bot.ban_chat_member(chat_id=GROUP_VIP_ID,user_id=user.id)
 except Exception as e: print(f"revisar_entrada_grupo ban {user.id}: {e}",flush=True);return
 try: await context.bot.unban_chat_member(chat_id=GROUP_VIP_ID,user_id=user.id)
 except Exception: pass
 nombre=getattr(user,"first_name","") or ""
 await enviar_seguro(context.bot,ADMIN_ID,f"🚫 Entró al VIP sin estar registrado y lo saqué.\n👤 {nombre} (ID: {user.id})",None)
def es_link(t): return t=="link" or contiene(t,["se me vencio el link","vencido el link","vencio mi link","vencio el link","no me sirve el link","link vencido","se vencio mi enlace","mi link vencio","quiero otro link","otro link","link nuevo","no pude entrar link"])
async def procesar_texto_cliente(context,uid,nombre,texto,msg_photo,responder,es_sticker=False,photo_file_id=None,bc_id=None):
 t=normalizar(texto)
 usuarios.setdefault(uid,{"nombre":nombre,"estado":"menu","ultimo_tema":"vip"});usuarios[uid]["nombre"]=nombre
 if bc_id:
  usuarios[uid]["bc_id"]=bc_id
  if uid in vip_activos and vip_activos[uid].get("bc_id")!=bc_id:
   vip_activos[uid]["bc_id"]=bc_id;await guardar_vip_supabase(uid)
 if proceso.get(uid) in ("verificacion","esperando_comprobante") and es_link(t) and not msg_photo:
  await responder(TEXTO_LINK_VERIFICACION,None);return
 if proceso.get(uid)=="verificacion":
  await responder(TEXTO_VERIFICACION,None);return
 if es_sticker: await responder(texto_info_general(),None);return
 es_tanga=usuarios[uid].get("ultimo_tema")=="tanga" or usuarios[uid].get("estado")=="tanga"
 if msg_photo:
  if es_tanga:
   await avisar_admin(context,uid,nombre,"🧾 COMPROBANTE - TANGA - NO ES VIP, NO AGREGAR",f"usuario: {texto} - Es de tanga, NO usar /aprobar",photo_file_id=photo_file_id,es_vip_pago=False)
   await responder(TEXTO_COMPROBANTE_TANGA,None);return
  proceso[uid]="verificacion"
  await avisar_admin(context,uid,nombre,"🧾 COMPROBANTE / YA PAGUÉ - VIP",f"usuario: {texto}",photo_file_id=photo_file_id,es_vip_pago=True)
  await responder(TEXTO_COMPROBANTE_RECIBIDO,None);return
 if contiene(t,["ya pague","ya pagu","ya page","ya pag","comprobante","comprovante","capture","captura","ticket","transferi","deposite","pago hecho","ya deposite"]):
  if es_tanga: await responder(TEXTO_TANGAS_INFO,None);return
  proceso[uid]="esperando_comprobante";await responder(TEXTO_PIDE_COMPROBANTE,None);return
 if "ayuda" in t or "ayudar" in t or "duda" in t or "pregunta" in t:
  usuarios[uid]["estado"]="ayuda"
  await avisar_admin(context,uid,nombre,"🆘 AYUDA",f"usuario: {texto}",photo_file_id=photo_file_id,es_vip_pago=False)
  await responder(TEXTO_AYUDA_LISTO,None);return
 if es_link(t):
  if uid in vip_activos and await ya_esta_en_grupo(context,uid):
   await responder(TEXTO_YA_ADENTRO,None);return
  if uid not in vip_activos:
   await responder(TEXTO_LINK_SIN_PAGO,None);return
  usuarios[uid]["ultimo_tema"]="vip";usuarios[uid]["estado"]="vip_link"
  await avisar_admin(context,uid,nombre,"🔗 LINK VENCIDO - REENVIAR ACCESO - YA PAGÓ",f"usuario: {texto} - Se le venció su enlace sin usarlo.",photo_file_id=photo_file_id,es_link=True)
  await responder(TEXTO_LINK_CLIENTE,None);return
 if contiene(t,["renovar","renovacion","renovo","renue","quiero renovar","renovar vip"]):
  usuarios[uid]["ultimo_tema"]="vip";usuarios[uid]["estado"]="vip_renovar"
  await responder(TEXTO_RENOVAR_CLIENTE,None)
  await responder(texto_pagos_mexico(),None,parse_mode=ParseMode.HTML,disable_web_page_preview=True)
  await responder(texto_pagos_usa(),None,parse_mode=ParseMode.HTML,disable_web_page_preview=True);return
 if "remit" in t:
  usuarios[uid]["ultimo_tema"]="vip";usuarios[uid]["estado"]="espera_comprobante_remitly"
  await responder(texto_pagos_usa(),None,parse_mode=ParseMode.HTML,disable_web_page_preview=True);return
 if contiene(t,["encuentro","vernos","ver nos","salir","cita","hotel","motel","en persona","videollamada","video llamada","videollamadas","escort","scort","servicio","sexo en vivo","llamada"]):
  await responder(TEXTO_ENCUENTROS,None);return
 if contiene(t,["tanga","tangas","panty","panties","pantis","calzon","ropa interior","usada","usadas"]):
  usuarios[uid]["ultimo_tema"]="tanga";usuarios[uid]["estado"]="tanga";await responder(TEXTO_TANGAS_INFO,None);return
 if contiene(t,["pagar","pagr","pagoo","pago","como pago","quiero pagar","quiero pagr","comprar","compro","quiero comprar","donde pago","metodos de pago","metodo de pago","formas de pago","como le hago para pagar"]):
  if es_tanga: await responder(TEXTO_TANGAS_INFO,None);return
  usuarios[uid]["ultimo_tema"]="vip";usuarios[uid]["estado"]="vip"
  await responder(texto_pagos_mexico(),None,parse_mode=ParseMode.HTML,disable_web_page_preview=True)
  await responder(texto_pagos_usa(),None,parse_mode=ParseMode.HTML,disable_web_page_preview=True);return
 if contiene(t,["grupo vip","contenido vip","informacion","info","vip","precio","cuanto cuesta","cuanto vale","que incluye","que trae","que hay","quiero info","dame info","inf","hola","hi","hello","buenas","menu","start","informe","informacion grupo vip"]):
  usuarios[uid]["ultimo_tema"]="vip";await responder(texto_info_general(),None);return
 await responder(TEXTO_MENU_REINTEGRACION,None)
async def recibir_mensaje(update,context):
 msg=update.message
 if not msg or getattr(msg.chat,"type","")!="private": return
 user=msg.from_user
 if not user or user.id==ADMIN_ID: return
 usuarios.setdefault(user.id,{"nombre":user.first_name,"estado":"menu"})
 if getattr(user,"username",None): usuarios[user.id]["username"]=user.username
 texto=(getattr(msg,"text","") or getattr(msg,"caption","") or "").strip()
 es_sticker=bool(getattr(msg,"sticker",None))
 if es_sticker: texto="sticker"
 fotos=getattr(msg,"photo",None)
 async def responder(texto_resp,markup=None,**kw):
  pm=kw.pop("parse_mode",None)
  try: await msg.reply_text(texto_resp,parse_mode=pm,reply_markup=None,**kw)
  except Exception:
   try: await msg.reply_text(texto_resp,reply_markup=None,**kw)
   except Exception as e: print(e,flush=True)
 await procesar_texto_cliente(context,user.id,user.first_name,texto,bool(fotos),responder,es_sticker=es_sticker,photo_file_id=fotos[-1].file_id if fotos else None)
async def recibir_business(update,context):
 bm=getattr(update,"business_message",None)
 if not bm: return
 user=getattr(bm,"from_user",None)
 if not user or user.id==ADMIN_ID: return
 bc=getattr(bm,"business_connection_id",None)
 if not bc: return
 usuarios.setdefault(user.id,{"nombre":user.first_name,"estado":"menu"})
 usuarios[user.id]["bc_id"]=bc;usuarios[user.id]["nombre"]=user.first_name
 if getattr(user,"username",None): usuarios[user.id]["username"]=user.username
 texto=(getattr(bm,"text","") or getattr(bm,"caption","") or "").strip()
 es_sticker=bool(getattr(bm,"sticker",None))
 if es_sticker: texto="sticker"
 fotos=getattr(bm,"photo",None)
 async def responder(texto_resp,markup=None,**kw):
  pm=kw.pop("parse_mode",None)
  try: await context.bot.send_message(chat_id=user.id,text=texto_resp,parse_mode=pm,reply_markup=None,business_connection_id=bc,**kw)
  except Exception:
   try: await context.bot.send_message(chat_id=user.id,text=texto_resp,reply_markup=None,business_connection_id=bc,**kw)
   except Exception as e: print(e,flush=True)
 await procesar_texto_cliente(context,user.id,user.first_name,texto,bool(fotos),responder,es_sticker=es_sticker,photo_file_id=fotos[-1].file_id if fotos else None,bc_id=bc)
async def al_iniciar(app):
 nuevos=fallos=0
 try: await cargar_vip_supabase(app)
 except Exception as e: print(e,flush=True)
 try: nuevos,fallos=await sembrar_vip(app)
 except Exception as e: print(e,flush=True)
 aviso="" if SUPABASE_KEY else "\n⚠️⚠️ FALTA SUPABASE_KEY EN RENDER, NO SE ESTÁ GUARDANDO NADA ⚠️⚠️"
 if fallos: aviso+=f"\n⚠️⚠️ {fallos} NO SE GUARDARON EN SUPABASE ⚠️⚠️"
 try: await app.bot.send_message(chat_id=ADMIN_ID,text=f"✅ Bot reiniciado y vivo - ya responde\n💾 VIP en memoria: {len(vip_activos)}\n🌱 Registrados solos ahorita: {nuevos}{aviso}")
 except Exception as e: print(e,flush=True)
def main():
 threading.Thread(target=run_web,daemon=True).start()
 app=Application.builder().token(BOT_TOKEN).post_init(al_iniciar).build()
 app.add_handler(CallbackQueryHandler(botones))
 app.add_handler(ChatMemberHandler(revisar_entrada_grupo,ChatMemberHandler.CHAT_MEMBER))
 app.add_handler(CommandHandler("start",start));app.add_handler(CommandHandler("ping",cmd_ping))
 app.add_handler(CommandHandler("agregar",cmd_agregar))
 app.add_handler(CommandHandler("lista",cmd_lista));app.add_handler(CommandHandler("registrar",cmd_registrar))
 if TIENE_BUSINESS:
  app.add_handler(BusinessMessageHandler(recibir_business))
  try: app.add_handler(BusinessConnectionHandler(lambda u,c:None))
  except Exception: pass
 else:
  async def wrapper(update,context):
   if getattr(update,"business_message",None): await recibir_business(update,context)
  app.add_handler(TypeHandler(Update,wrapper))
 app.add_handler(MessageHandler(filters.TEXT|filters.PHOTO|filters.Sticker.ALL,recibir_mensaje))
 if getattr(app,"job_queue",None): app.job_queue.run_daily(revision_diaria,time=dt_time(hour=6,minute=0,second=0),name="revision_diaria")
 print("Bot VIP Directo - Live",flush=True)
 app.run_polling(allowed_updates=["message","business_message","business_connection","edited_business_message","callback_query","chat_member"])
if __name__=="__main__": main()
