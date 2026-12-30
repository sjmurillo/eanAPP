import hashlib
import json
import os
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

import feedparser
import requests
from pyproj import Transformer
from shapely.geometry import Point, Polygon
from shapely.ops import transform

from pywebpush import webpush, WebPushException

# ================= CONFIGURACIÓN =================
NTFY_TOPIC = "eanAPP-2411"
ARCHIVO_NOTIFICADOS_ACP = "notificados_acp.json"
RSS_ACP = "https://ssl.smn.gob.ar/feeds/CAP/avisocortoplazo/rss_acpCAP.xml"
TELEGRAM_CHAT_ID = "-1005675343317"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

RADIO_METROS = 10_000  # 10 km
TZ_AR = timezone(timedelta(hours=-3))

AEROPUERTOS = [
    {"oaci": "SARC", "nombre": "Corrientes", "lat": -27.445, "lon": -58.761667},
    {"oaci": "SARE", "nombre": "Resistencia", "lat": -27.45, "lon": -59.056111},
    {"oaci": "SARF", "nombre": "Formosa", "lat": -26.212778, "lon": -58.228056},
    {"oaci": "SARI", "nombre": "Cataratas del Iguazú", "lat": -25.737222, "lon": -54.473333},
    {"oaci": "SARL", "nombre": "Paso de los Libres", "lat": -29.688056, "lon": -57.152222},
    {"oaci": "SARP", "nombre": "Posadas", "lat": -27.385833, "lon": -55.970556},
    {"oaci": "SATG", "nombre": "Goya", "lat": -29.106944, "lon": -59.219444},
    {"oaci": "SATR", "nombre": "Reconquista", "lat": -29.210278, "lon": -59.68},
    {"oaci": "SACO", "nombre": "Cordoba", "lat": -31.31, "lon": -64.208333},
    {"oaci": "SANC", "nombre": "Catamarca", "lat": -28.593056, "lon": -65.751111},
    {"oaci": "SANE", "nombre": "Santiago del Estero", "lat": -27.765556, "lon": -64.31},
    {"oaci": "SANL", "nombre": "La Rioja", "lat": -29.380556, "lon": -66.795833},
    {"oaci": "SANT", "nombre": "Tucumán", "lat": -26.8375, "lon": -65.104167},
    {"oaci": "SAOS", "nombre": "Santa Rosa de Conlara", "lat": -32.384469, "lon": -65.185772},
    {"oaci": "SASA", "nombre": "Salta", "lat": -24.859722, "lon": -65.486944},
    {"oaci": "SASJ", "nombre": "Jujuy", "lat": -24.392778, "lon": -65.097836},
    {"oaci": "SANR", "nombre": "Río Hondo", "lat": -27.496667, "lon": -64.935833},
    {"oaci": "SAOC", "nombre": "Río Cuarto", "lat": -33.092222, "lon": -64.269444},
    {"oaci": "SANU", "nombre": "San Juan", "lat": -31.571389, "lon": -68.418333},
    {"oaci": "SAME", "nombre": "Mendoza", "lat": -32.831667, "lon": -68.792778},
    {"oaci": "SAMM", "nombre": "Malargüe", "lat": -35.493611, "lon": -69.574722},
    {"oaci": "SAMR", "nombre": "San Rafael", "lat": -34.587778, "lon": -68.403611},
    {"oaci": "SAOU", "nombre": "San Luis", "lat": -33.273333, "lon": -66.356389},
    {"oaci": "SAOR", "nombre": "Villa Reynolds", "lat": -33.725, "lon": -65.378056},
    {"oaci": "SAAC", "nombre": "Concordia", "lat": -31.296944, "lon": -57.996667},
    {"oaci": "SAAG", "nombre": "Gualeguaychú", "lat": -33.005556, "lon": -58.612778},
    {"oaci": "SAAJ", "nombre": "Junín", "lat": -34.545833, "lon": -60.930556},
    {"oaci": "SAAP", "nombre": "Paraná", "lat": -31.794722, "lon": -60.480278},
    {"oaci": "SAAR", "nombre": "Rosario", "lat": -32.903611, "lon": -60.784444},
    {"oaci": "SAAV", "nombre": "Sauce Viejo", "lat": -31.710833, "lon": -60.811389},
    {"oaci": "SABE", "nombre": "Aeroparque", "lat": -34.559722, "lon": -58.415},
    {"oaci": "SADJ", "nombre": "Moreno", "lat": -34.560556, "lon": -58.789444},
    {"oaci": "SADL", "nombre": "La Plata", "lat": -34.969444, "lon": -57.893056},
    {"oaci": "SADM", "nombre": "Morón", "lat": -34.678611, "lon": -58.643611},
    {"oaci": "SADF", "nombre": "San Fernando", "lat": -34.455, "lon": -58.591389},
    {"oaci": "SADP", "nombre": "Palomar", "lat": -34.61, "lon": -58.6125},
    {"oaci": "SAEZ", "nombre": "Ezeiza", "lat": -34.822222, "lon": -58.535833},
    {"oaci": "SAZB", "nombre": "Bahía Blanca", "lat": -38.727222, "lon": -62.153333},
    {"oaci": "SAZG", "nombre": "General Pico", "lat": -35.695833, "lon": -63.758333},
    {"oaci": "SAZM", "nombre": "Mar del Plata", "lat": -37.934167, "lon": -57.573333},
    {"oaci": "SAZN", "nombre": "Neuquén", "lat": -38.948889, "lon": -68.155833},
    {"oaci": "SAZR", "nombre": "Santa Rosa", "lat": -36.588056, "lon": -64.275556},
    {"oaci": "SAZS", "nombre": "San Carlos de Bariloche", "lat": -41.151111, "lon": -71.157778},
    {"oaci": "SAZT", "nombre": "Tandil", "lat": -37.234444, "lon": -59.228611},
    {"oaci": "SAZY", "nombre": "San Martín de Los Andes", "lat": -40.075278, "lon": -71.137222},
    {"oaci": "SAVC", "nombre": "Comodoro Rivadavia", "lat": -45.785278, "lon": -67.465556},
    {"oaci": "SAVE", "nombre": "Esquel", "lat": -42.903889, "lon": -71.135556},
    {"oaci": "SAVT", "nombre": "Trelew", "lat": -43.210556, "lon": -65.270278},
    {"oaci": "SAVV", "nombre": "Viedma", "lat": -40.87, "lon": -62.996667},
    {"oaci": "SAVY", "nombre": "Puerto Madryn", "lat": -42.759167, "lon": -65.102778},
    {"oaci": "SAWC", "nombre": "El Calafate", "lat": -50.280278, "lon": -72.053333},
    {"oaci": "SAWE", "nombre": "Río Grande", "lat": -53.7775, "lon": -67.749444},
    {"oaci": "SAWH", "nombre": "Ushuaia", "lat": -54.843333, "lon": -68.295556},
    {"oaci": "SAWG", "nombre": "Río Gallegos", "lat": -51.608611, "lon": -69.306944},
]

MESES_ES = {
    1: "enero", 2: "febrero", 3: "marzo", 4: "abril",
    5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
    9: "septiembre", 10: "octubre", 11: "noviembre", 12: "diciembre",
}

TO_METERS = Transformer.from_crs(
    "EPSG:4326",
    "+proj=aeqd +lat_0=-38 +lon_0=-64 +datum=WGS84 +units=m +no_defs",
    always_xy=True,
).transform

SESSION = requests.Session()
SESSION.headers.update(HEADERS)


def get_con_reintento(url, timeout=30, reintentos=3):
    """Realiza GET con reintentos y espera progresiva ante errores 429 o timeouts del SMN."""
    for intento in range(reintentos):
        try:
            resp = SESSION.get(url, timeout=timeout)
            if resp.status_code == 429:
                espera = 5 * (intento + 1)
                print(f"⏳ 429 del SMN en {url}. Reintentando en {espera}s...")
                time.sleep(espera)
                continue
            resp.raise_for_status()
            return resp
        except requests.exceptions.RequestException as e:
            if intento < reintentos - 1:
                espera = 5 * (intento + 1)
                print(f"⏳ Error de red en {url} ({e}). Reintentando en {espera}s...")
                time.sleep(espera)
                continue
            raise


def a_hora_ar(fecha_str: str):
    if not fecha_str:
        return None
    s = fecha_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=TZ_AR)
        if dt.utcoffset() == timedelta(0):
            return dt.astimezone(TZ_AR)
        return dt.astimezone(TZ_AR) - timedelta(hours=3)
    except ValueError:
        return None


def formatear_emision_es(dt):
    if not dt:
        return ""
    mes = MESES_ES.get(dt.month, "")
    return f"Actualizado el {dt.day} de {mes} a las {dt.strftime('%H:%M')}h."


def calcular_validez_txt(inicio_dt, expires_dt):
    if not inicio_dt or not expires_dt:
        return "Válido"
    minutos = int(round((expires_dt - inicio_dt).total_seconds() / 60))
    if minutos <= 0:
        return "Válido"
    horas = minutos // 60
    resto = minutos % 60
    if horas > 0 and resto == 0:
        return f"Válido por {horas}h"
    if horas > 0:
        return f"Válido por {horas}h {resto}m"
    return f"Válido por {resto}m"


def preparar_aeropuertos(lista_ads):
    ads = [dict(a) for a in lista_ads]
    for ad in ads:
        pt_wgs = Point(ad["lon"], ad["lat"])
        ad["pt_m"] = transform(TO_METERS, pt_wgs)        # Punto exacto del AD
        ad["buffer_m"] = ad["pt_m"].buffer(RADIO_METROS) # Buffer 10 km (por si se necesita)
    return ads


def parsear_poligono_cap(poly_text: str):
    puntos = []
    for par in poly_text.strip().split():
        lat_str, lon_str = par.split(",")
        puntos.append((float(lat_str), float(lon_str)))
    return puntos


def descargar_acps():
    try:
        resp_rss = get_con_reintento(RSS_ACP)
        feed = feedparser.parse(resp_rss.content)
    except Exception as e:
        print(f"⚠️ Error RSS ACP: {e}")
        return []

    ahora = datetime.now(TZ_AR)
    acps = []

    for entry in feed.entries:
        xml_url = entry.get("link")
        if not xml_url or xml_url.rstrip("/") == "https://www.smn.gob.ar/rss":
            continue
        try:
            r = get_con_reintento(xml_url)
            root = ET.fromstring(r.content)
            time.sleep(0.3)
        except Exception as e:
            print(f"⚠️ Error XML ACP ({xml_url}): {e}")
            continue

        ns = {"cap": "urn:oasis:names:tc:emergency:cap:1.2"}
        info = root.find("cap:info", ns)
        if info is None:
            info = root.find("info")
            ns = {}
        if info is None:
            continue

        def get_root_text(tag):
            el = root.find(f"cap:{tag}", ns) if ns else root.find(tag)
            return el.text.strip() if el is not None and el.text else ""

        def get_text(tag):
            el = info.find(f"cap:{tag}", ns) if ns else info.find(tag)
            return el.text.strip() if el is not None and el.text else ""

        expires_dt = a_hora_ar(get_text("expires"))
        onset_dt = a_hora_ar(get_text("onset") or get_text("effective"))
        sent_dt = a_hora_ar(get_root_text("sent")) or onset_dt

        if expires_dt and ahora > expires_dt:
            continue

        titulo_acp = (
            get_text("description")
            or entry.get("title")
            or get_text("headline")
            or get_text("event")
            or "AVISO A CORTO PLAZO"
        ).strip().upper()
        for prefijo in ("AVISO ROJO POR ", "AVISO NARANJA POR ", "AVISO AMARILLO POR "):
            if titulo_acp.startswith(prefijo):
                titulo_acp = titulo_acp[len(prefijo):]

        areas = info.findall("cap:area", ns) if ns else info.findall("area")
        poligonos = []
        for area in areas:
            poly_el = area.find("cap:polygon", ns) if ns else area.find("polygon")
            if poly_el is not None and poly_el.text:
                pts = parsear_poligono_cap(poly_el.text)
                if len(pts) >= 3:
                    poligonos.append(pts)

        if not poligonos:
            continue

        ref_inicio = onset_dt or sent_dt
        acps.append({
            "titulo_acp": titulo_acp,
            "onset_dt": onset_dt,
            "expires_dt": expires_dt,
            "sent_dt": sent_dt,
            "inicio": onset_dt.strftime("%d/%m %H:%M") if onset_dt else "",
            "fin": expires_dt.strftime("%d/%m %H:%M") if expires_dt else "",
            "emision_txt": formatear_emision_es(sent_dt),
            "validez_txt": calcular_validez_txt(ref_inicio, expires_dt),
            "poligonos": poligonos,
        })

    return acps


def cargar_notificados():
    if os.path.exists(ARCHIVO_NOTIFICADOS_ACP):
        try:
            with open(ARCHIVO_NOTIFICADOS_ACP, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return set(data)
        except Exception:
            pass
    return set()


def guardar_notificados(ids_set):
    lista = sorted(ids_set)[-500:]
    with open(ARCHIVO_NOTIFICADOS_ACP, "w", encoding="utf-8") as f:
        json.dump(lista, f, indent=2)


def enviar_web_push(titulo, cuerpo):
    vapid_private = os.environ.get("VAPID_PRIVATE_KEY")
    apps_script_url = os.environ.get("APPS_SCRIPT_URL")
    if not vapid_private or not apps_script_url:
        print("⚠️ Faltan VAPID_PRIVATE_KEY o APPS_SCRIPT_URL en Secrets.")
        return 0

    try:
        resp = requests.get(apps_script_url, timeout=15)
        suscripciones = resp.json()
    except Exception as e:
        print(f"⚠️ Error obteniendo suscripciones de Sheets: {e}")
        return 0

    payload = json.dumps({"title": titulo, "body": cuerpo})
    enviados = 0
    for sub in suscripciones:
        try:
            webpush(
                subscription_info=sub,
                data=payload,
                vapid_private_key=vapid_private,
                vapid_claims={"sub": "mailto:sjmurillo.eanapp@gmail.com"}
            )
            enviados += 1
        except WebPushException as ex:
            print(f"⚠️ Error Web Push: {ex}")
    print(f"📲 Web Push enviados: {enviados}")
    return enviados


def enviar_telegram_acp(oaci, ev):
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        print("⚠️ Falta TELEGRAM_BOT_TOKEN en Secrets.")
        return

    ref_inicio = ev["onset_dt"] or ev["sent_dt"]
    expires_dt = ev["expires_dt"]
    if ref_inicio and expires_dt:
        minutos = int(round((expires_dt - ref_inicio).total_seconds() / 60))
        horas = max(1, round(minutos / 60)) if minutos >= 45 else 0
        if horas == 1:
            validez_tg = "1 hora"
        elif horas > 1:
            validez_tg = f"{horas} horas"
        else:
            validez_tg = f"{minutos} minutos"
    else:
        validez_tg = "No especificada"

    if ev["sent_dt"]:
        dt_utc = ev["sent_dt"].astimezone(timezone.utc)
        mes = MESES_ES.get(dt_utc.month, "")
        emision_tg = f"{dt_utc.day} de {mes} {dt_utc.strftime('%H:%M')} UTC"
    else:
        emision_tg = ""

    mensaje = (
        f"🚨 ACP - {oaci}\n"
        f"Aviso a muy corto plazo\n"
        f"⚠️ {ev['titulo_acp']}\n"
        f"🕔 Valido por: {validez_tg}\n"
        f"📆 Fecha de emisión: {emision_tg}"
    )

    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": mensaje
            },
            timeout=10
        )
        if resp.status_code == 200:
            print(f"✈️ Telegram ACP enviado ({oaci})")
        else:
            print(f"⚠️ Error Telegram ({resp.status_code}): {resp.text}")
    except Exception as e:
        print(f"⚠️ Error enviando a Telegram: {e}")


def disparar_mapa_completo():
    token = os.environ.get("GH_TOKEN")
    if not token:
        print("⚠️ Sin GH_TOKEN (corriendo en local), no se dispara actualizar.yml")
        return

    url = "https://api.github.com/repos/sjmurillo/eanAPP/actions/workflows/actualizar.yml/dispatches"
    try:
        resp = requests.post(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            json={"ref": "main"},
            timeout=10,
        )
        if resp.status_code == 204:
            print("🗺️ ACP nuevo detectado: se disparó la actualización inmediata del mapa.")
        else:
            print(f"⚠️ No se pudo disparar actualizar.yml ({resp.status_code}): {resp.text}")
    except Exception as e:
        print(f"⚠️ Error disparando actualizar.yml: {e}")


def procesar_y_notificar_acps(aeropuertos, acps):
    ya_notificados = cargar_notificados()
    nuevos = set(ya_notificados)
    enviadas = 0

    for ev in acps:
        ads_afectados = set()
        oacis_afectados = set()
        for pts_latlon in ev["poligonos"]:
            poly_m = transform(TO_METERS, Polygon([(lon, lat) for lat, lon in pts_latlon]))
            for ad in aeropuertos:
                if poly_m.contains(ad["pt_m"]):
                    ads_afectados.add(f"{ad['oaci']} ({ad['nombre']})")
                    oacis_afectados.add(ad["oaci"])

        if not ads_afectados:
            continue

        ads_txt = ", ".join(sorted(ads_afectados))
        oacis_txt = ", ".join(sorted(oacis_afectados))
        clave_dedup = f"ACP|{ev['titulo_acp']}|{ev['inicio']}|{ev['fin']}|{ads_txt}"
        uid = hashlib.sha1(clave_dedup.encode("utf-8")).hexdigest()[:16]

        if uid in ya_notificados or uid in nuevos:
            continue

        titulo = f"ACP - {ev['titulo_acp']}"
        cuerpo = f"AD: {ads_txt}\n{ev['validez_txt']} | {ev['emision_txt']}"

        try:
            resp = requests.post(
                f"https://ntfy.sh/{NTFY_TOPIC}",
                data=cuerpo.encode("utf-8"),
                headers={
                    "Title": titulo.encode("utf-8"),
                    "Priority": "urgent",
                    "Tags": "warning,triangular_flag_on_post",
                },
                timeout=10,
            )
            if resp.status_code == 200:
                nuevos.add(uid)
                enviadas += 1
        except Exception as e:
            print(f"⚠️ Error enviando notificación ntfy: {e}")

        enviar_web_push(titulo, cuerpo)
        enviar_telegram_acp(oacis_txt, ev)

    guardar_notificados(nuevos)
    print(f"🔔 ACP vigentes: {len(acps)} | Notificaciones enviadas: {enviadas}")

    if enviadas > 0:
        disparar_mapa_completo()


if __name__ == "__main__":
    ads = preparar_aeropuertos(AEROPUERTOS)
    acps = descargar_acps()
    procesar_y_notificar_acps(ads, acps)
