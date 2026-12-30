import hashlib
import json
import os
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

import feedparser
import folium
import requests
from pyproj import Transformer
from shapely.geometry import Point, Polygon
from shapely.ops import transform

from pywebpush import webpush, WebPushException

# ================= CONFIGURACIÓN =================
NTFY_TOPIC = "eanAPP-2411"  # Canal de ntfy al que estás suscripta
ARCHIVO_NOTIFICADOS = "notificados.json"
NIVELES_NOTIFICAR = {"acp", "violeta", "naranja", "roja"}  # Ignora amarilla y verde

RSS_ALERTAS = "https://ssl.smn.gob.ar/feeds/CAP/rss_alertaCAP_nuevo_2026.xml"
RSS_ACP = "https://ssl.smn.gob.ar/feeds/CAP/avisocortoplazo/rss_acpCAP.xml"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

URLS_PROVINCIAS = [
    "https://apis.datos.gob.ar/georef/api/v2.0/provincias.geojson",
    "https://raw.githubusercontent.com/jazzido/Polymaps-Argentina/master/provincias.json",
]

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

COLOR_SEVERIDAD = {
    "verde": "#27ae60",
    "violeta": "#8b83c7",   # Advertencias: niebla, polvo, humo, ceniza volcánica
    "amarilla": "#ffd54f",
    "naranja": "#ff9e43",
    "roja": "#e35d6a",
    "acp": "#7a7a7a",       # Gris exclusivo para ACP
}

ORDEN_SEVERIDAD = {
    "verde": 0,
    "violeta": 1,
    "amarilla": 2,
    "naranja": 3,
    "roja": 4,
    "acp": 5,
}

ICONOS_SVG = {
    "tormenta": '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#111" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 14a3.5 3.5 0 0 0 .5-6.95A5.5 5.5 0 0 0 7.2 6.5 3.5 3.5 0 0 0 6.5 14"/><path d="M13 13l-2 4h3l-2 4"/><path d="M8 16l-1 3M16 16l-1 3"/></svg>',
    "lluvia": '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#111" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 14a3.5 3.5 0 0 0 .5-6.95A5.5 5.5 0 0 0 7.2 6.5 3.5 3.5 0 0 0 6.5 14"/><path d="M8 16l-1 4M12 16l-1 4M16 16l-1 4"/></svg>',
    "nevada": '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#111" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18M3 12h18M5.6 5.6l12.8 12.8M18.4 5.6L5.6 18.4"/><circle cx="12" cy="12" r="2.2" fill="#111"/></svg>',
    "viento": '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#111" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8h11a2 2 0 1 0-2-2"/><path d="M3 12h15a2 2 0 1 1-2 2"/><path d="M3 16h8a2 2 0 1 1-2 2"/></svg>',
    "zonda": '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#111" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 6h12L7 16h11a2 2 0 0 1 0 4"/></svg>',
    "niebla": '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#111" stroke-width="2.2" stroke-linecap="round"><path d="M4 8h12M7 12h13M5 16h11"/></svg>',
    "polvo": '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#111" stroke-width="1.8" stroke-linecap="round"><path d="M3 10h9a2 2 0 1 0-2-2M3 14h11"/><circle cx="17" cy="9" r="0.9" fill="#111"/><circle cx="19" cy="13" r="0.9" fill="#111"/><circle cx="16" cy="16" r="0.9" fill="#111"/></svg>',
    "humo": '<svg viewBox="0 0 24 24" width="24" height="24" fill="#111"><path d="M5 18c2-2 1-5 4-6 2-.7 3-2 4-3 2-2 6-1 6 2 0 3-3 4-5 4-2 0-3 2-5 3-1.5.7-3 .7-4 0z"/></svg>',
    "ceniza": '<svg viewBox="0 0 24 24" width="24" height="24" fill="#111"><path d="M12 11c-2.5 0-4 2-5 5l-3 4h16l-3-4c-1-3-2.5-5-5-5z"/><path d="M12 10c-2 0-3.5-1.5-4-3 1.2-1 2.6-2 4-2s2.8 1 4 2c-.5 1.5-2 3-4 3z"/></svg>',
    "temperatura": '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#111" stroke-width="1.8" stroke-linecap="round"><path d="M14 14.76V5a2 2 0 0 0-4 0v9.76a4 4 0 1 0 4 0z"/></svg>',
    "default": '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="#111" stroke-width="2" stroke-linecap="round"><path d="M12 9v4M12 17h.01M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/></svg>',
}

SVG_ACP_TRIANGULO = """
<svg viewBox="0 0 100 90" width="{size}" height="{size_h}" xmlns="http://www.w3.org/2000/svg">
  <path d="M50 6 L93 80 Q96 86 89 86 L11 86 Q4 86 7 80 Z" fill="#7a7a7a" stroke="#7a7a7a" stroke-width="6" stroke-linejoin="round"/>
  <g transform="translate(26, 39) scale(0.92)" fill="none" stroke="#ffffff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M6 16 L18 16 L34 6 L34 34 L18 24 L6 24 Z"/>
    <path d="M14 24 L17 36 L23 34 L20 24"/>
    <path d="M39 14 L44 11 M40 20 L46 20 M39 26 L44 29"/>
  </g>
</svg>
"""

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


def a_hora_ar(fecha_str: str, es_acp: bool = False):
    """Convierte el timestamp ISO del SMN a hora Argentina (UTC-3), corrigiendo el desfase de +3h."""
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


def clasificar_fenomeno(texto: str):
    t = texto.lower()
    if "ceniza" in t or "volc" in t:
        return "ceniza", "Ceniza volcánica", True
    if "humo" in t:
        return "humo", "Humo", True
    if "polvo" in t:
        return "polvo", "Polvo", True
    if "niebla" in t or "neblina" in t:
        return "niebla", "Niebla", True
    if "zonda" in t:
        return "zonda", "Viento Zonda", False
    if "tormenta" in t:
        return "tormenta", "Tormenta", False
    if "lluvia" in t or "precipit" in t:
        return "lluvia", "Lluvia", False
    if "nevada" in t or "nieve" in t:
        return "nevada", "Nevada", False
    if "viento" in t:
        return "viento", "Viento", False
    if "temperatura" in t or "calor" in t or "frío" in t or "frio" in t:
        return "temperatura", "Temp. Extrema", False
    return "default", texto.strip(), False


def mapear_nivel(severidad_cap: str, es_advertencia_violeta: bool, es_acp: bool):
    if es_acp:
        return "acp", "ACP"
    if es_advertencia_violeta:
        return "violeta", "Advertencia"
    s = (severidad_cap or "").strip().lower()
    if s == "extreme":
        return "roja", "Roja"
    if s == "severe":
        return "naranja", "Naranja"
    if s == "moderate":
        return "amarilla", "Amarilla"
    return "verde", "Verde"


def preparar_aeropuertos(lista_ads):
    ads = [dict(a) for a in lista_ads]
    for ad in ads:
        pt_wgs = Point(ad["lon"], ad["lat"])
        ad["pt_m"] = transform(TO_METERS, pt_wgs)        # <-- Punto exacto del AD
        ad["buffer_m"] = ad["pt_m"].buffer(RADIO_METROS) # <-- Buffer de 10 km (solo para el mapa)
        ad["por_dia"] = {0: {"eventos": []}, 1: {"eventos": []}, 2: {"eventos": []}}
    return ads


def parsear_poligono_cap(poly_text: str):
    puntos = []
    for par in poly_text.strip().split():
        lat_str, lon_str = par.split(",")
        puntos.append((float(lat_str), float(lon_str)))
    return puntos


def descargar_y_parsear_cap(url_rss: str, tipo_etiqueta: str, es_acp: bool):
    try:
        resp_rss = get_con_reintento(url_rss)
        feed = feedparser.parse(resp_rss.content)
    except Exception as e:
        print(f"⚠️ Error RSS {tipo_etiqueta}: {e}")
        return []

    ahora = datetime.now(TZ_AR)
    items_activos = []

    for entry in feed.entries:
        xml_url = entry.get("link")
        if not xml_url or xml_url.rstrip("/") == "https://www.smn.gob.ar/rss":
            continue
        try:
            r = get_con_reintento(xml_url)
            root = ET.fromstring(r.content)
            time.sleep(0.3)  # Pausa para evitar 429 en el SMN
        except Exception as e:
            print(f"⚠️ Error XML {tipo_etiqueta} ({xml_url}): {e}")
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

        expires_dt = a_hora_ar(get_text("expires"), es_acp=es_acp)
        onset_dt = a_hora_ar(get_text("onset") or get_text("effective"), es_acp=es_acp)
        sent_dt = a_hora_ar(get_root_text("sent"), es_acp=es_acp) or onset_dt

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
        evento_raw = get_text("event") or entry.get("title", "Alerta SMN")
        severidad_cap = get_text("severity") or "Moderate"
        descripcion = get_text("description") or entry.get("description", "")

        clave_fen, nombre_fen, es_violeta = clasificar_fenomeno(evento_raw)
        if es_acp:
            clave_fen = "acp"
            nombre_fen = titulo_acp
        nivel_clave, nivel_label = mapear_nivel(severidad_cap, es_violeta, es_acp)

        if nivel_clave == "verde":
            continue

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
        ref_fin = expires_dt or ref_inicio

        if ref_inicio is not None:
            inicio_offset = (ref_inicio.date() - ahora.date()).days
            fin_offset = (ref_fin.date() - ahora.date()).days if ref_fin else inicio_offset
        else:
            inicio_offset, fin_offset = 0, 0

        # Recortar al rango de pestañas del mapa: Hoy (0), Mañana (1), Pasado (2)
        dia_min = max(0, inicio_offset)
        dia_max = min(2, fin_offset)

        if dia_min > dia_max:
            continue

        dias_offsets = list(range(dia_min, dia_max + 1))

        vigente_ahora = True
        if onset_dt is not None and ahora < onset_dt:
            vigente_ahora = False

        uid_raw = f"{xml_url}|{get_root_text('identifier')}|{nivel_clave}|{get_text('onset')}|{get_text('expires')}"
        uid = hashlib.sha1(uid_raw.encode("utf-8")).hexdigest()[:16]

        items_activos.append({
            "uid": uid,
            "es_acp": es_acp,
            "tipo": tipo_etiqueta,
            "evento": nombre_fen,
            "titulo_acp": titulo_acp,
            "fen_key": clave_fen,
            "nivel_clave": nivel_clave,
            "nivel_label": nivel_label,
            "color": COLOR_SEVERIDAD[nivel_clave],
            "orden": ORDEN_SEVERIDAD[nivel_clave],
            "dias_offsets": dias_offsets,
            "onset_dt": onset_dt,
            "expires_dt": expires_dt,
            "sent_dt": sent_dt,
            "vigente_ahora": vigente_ahora,
            "inicio": onset_dt.strftime("%d/%m %H:%M") if onset_dt else "",
            "fin": expires_dt.strftime("%d/%m %H:%M") if expires_dt else "",
            "emision_txt": formatear_emision_es(sent_dt),
            "validez_txt": calcular_validez_txt(ref_inicio, expires_dt),
            "descripcion": descripcion,
            "poligonos": poligonos,
        })

    return items_activos


def cargar_notificados():
    if os.path.exists(ARCHIVO_NOTIFICADOS):
        try:
            with open(ARCHIVO_NOTIFICADOS, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return set(data)
        except Exception:
            pass
    return set()


def guardar_notificados(ids_set):
    # Mantiene solo los últimos 500 IDs para que el archivo no crezca infinito
    lista = sorted(ids_set)[-500:]
    with open(ARCHIVO_NOTIFICADOS, "w", encoding="utf-8") as f:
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


TELEGRAM_CHAT_ID = "-1005675343317"


def enviar_telegram_acp(oaci, ev):
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        print("⚠️ Falta TELEGRAM_BOT_TOKEN en Secrets.")
        return

    # 1. Calcular validez como "1 hora", "2 horas", "3 horas"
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

    # 2. Formatear fecha de emisión en UTC (ej: "30 de diciembre 14:29 UTC")
    if ev["sent_dt"]:
        dt_utc = ev["sent_dt"].astimezone(timezone.utc)
        mes = MESES_ES.get(dt_utc.month, "")
        emision_tg = f"{dt_utc.day} de {mes} {dt_utc.strftime('%H:%M')} UTC"
    else:
        emision_tg = ""

    mensaje = (
        f"ACP - {oaci}\n"
        f"🚨 Aviso a muy corto plazo\n"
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


def enviar_notificaciones(aeropuertos, eventos):
    ya_notificados = cargar_notificados()
    nuevos = set(ya_notificados)
    enviadas = 0

    for ev in eventos:
        if ev["nivel_clave"] not in NIVELES_NOTIFICAR:
            continue

        # Calcular qué aeropuertos están DENTRO del polígono (sin buffer de 10 km)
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

        # Clave única basada en QUÉ alerta es, DÓNDE aplica y CUÁNDO rige (sin importar si cambia el link XML)
        clave_dedup = f"{ev['tipo']}|{ev['nivel_clave']}|{ev['evento']}|{ev['inicio']}|{ev['fin']}|{ads_txt}"
        uid = hashlib.sha1(clave_dedup.encode("utf-8")).hexdigest()[:16]

        if uid in ya_notificados or uid in nuevos:
            continue

        if ev["es_acp"]:
            titulo = f"ACP - {ev['titulo_acp']}"
            cuerpo = f"AD: {ads_txt}\n{ev['validez_txt']} | {ev['emision_txt']}"
            prioridad = "urgent"
            tags = "warning,triangular_flag_on_post"
        else:
            titulo = f"{ev['tipo']} {ev['nivel_label'].upper()}: {ev['evento']}"
            cuerpo = f"AD: {ads_txt}\nVigencia: {ev['inicio']} a {ev['fin']}"
            prioridad = "urgent" if ev["nivel_clave"] == "roja" else "high"
            tags = "rotating_light" if ev["nivel_clave"] == "roja" else "warning"

        try:
            resp = requests.post(
                f"https://ntfy.sh/{NTFY_TOPIC}",
                data=cuerpo.encode("utf-8"),
                headers={
                    "Title": titulo.encode("utf-8"),
                    "Priority": prioridad,
                    "Tags": tags,
                },
                timeout=10,
            )
            if resp.status_code == 200:
                nuevos.add(uid)
                enviadas += 1
        except Exception as e:
            print(f"⚠️ Error enviando notificación ntfy: {e}")

        enviar_web_push(titulo, cuerpo)
        if ev["es_acp"]:
            enviar_telegram_acp(oacis_txt, ev)

    guardar_notificados(nuevos)
    print(f"🔔 Notificaciones enviadas: {enviadas}")


def agregar_limites_provincias(mapa):
    folium.map.CustomPane("provincias_pane", z_index=350).add_to(mapa)

    for url in URLS_PROVINCIAS:
        try:
            r = SESSION.get(url, timeout=15)
            r.raise_for_status()
            geojson_provincias = r.json()
            features = geojson_provincias.get("features", [])
            con_geom = [f for f in features if f.get("geometry")]
            if not con_geom:
                continue
            folium.GeoJson(
                {"type": "FeatureCollection", "features": con_geom},
                name="Límites provinciales",
                pane="provincias_pane",
                interactive=False,
                style_function=lambda feature: {
                    "color": "#333333",
                    "weight": 1.0,
                    "opacity": 0.7,
                    "fill": False,
                },
            ).add_to(mapa)
            print(f"✅ Límites provinciales cargados ({len(con_geom)} polígonos) desde: {url}")
            return
        except Exception as e:
            print(f"⚠️ Falló {url}: {e}")


def renderizar_badge_html(ev):
    if ev["es_acp"]:
        svg = SVG_ACP_TRIANGULO.format(size=40, size_h=36)
        tooltip = f"ACP: {ev['titulo_acp']} | {ev['validez_txt']} | {ev['emision_txt']}"
        return (
            f'<div title="{tooltip}" style="'
            f'display:inline-flex; flex-direction:column; align-items:center; justify-content:center; '
            f'cursor:help;">{svg}'
            f'<span style="font-size:9px; font-weight:bold; color:#555; margin-top:4px; line-height:1;">ACP</span></div>'
        )
    svg = ICONOS_SVG.get(ev["fen_key"], ICONOS_SVG["default"])
    horario = f"{ev['inicio']} - {ev['fin']}" if ev["inicio"] and ev["fin"] else "Vigente"
    estado_txt = "Vigente ahora" if ev["vigente_ahora"] else "Próxima"
    tooltip = f"{ev['evento']} ({ev['nivel_label']}) | {horario} | {estado_txt}"
    return (
        f'<div title="{tooltip}" style="'
        f'width:40px; height:40px; border-radius:8px; background:{ev["color"]}; '
        f'display:inline-flex; align-items:center; justify-content:center; '
        f'box-shadow:0 1px 3px rgba(0,0,0,0.2); cursor:help;">{svg}</div>'
    )


def renderizar_popup_acp(ev, ads_str):
    svg_grande = SVG_ACP_TRIANGULO.format(size=66, size_h=60)
    return f"""
    <div style="
        width:340px; font-family: Arial, sans-serif;
        display:flex; gap:14px; align-items:center; padding:6px 4px;">
        <div style="display:flex; flex-direction:column; align-items:center; min-width:86px; text-align:center;">
            {svg_grande}
            <div style="font-size:12px; font-weight:bold; color:#666; margin-top:8px;">{ev['validez_txt']}</div>
        </div>
        <div style="flex:1;">
            <div style="font-size:11px; font-weight:bold; color:#f04e1f; letter-spacing:0.3px; margin-bottom:4px;">
                AVISO A MUY CORTO PLAZO
            </div>
            <div style="font-size:13px; font-weight:bold; color:#5e5e5e; line-height:1.25; margin-bottom:8px;">
                {ev['titulo_acp']}.
            </div>
            <div style="font-size:11px; color:#777; line-height:1.3;">
                {ev['emision_txt']}
            </div>
            <div style="font-size:10px; color:#999; margin-top:6px;">
                <b>AD:</b> {ads_str}
            </div>
        </div>
    </div>
    """


def construir_mapa(aeropuertos, eventos):
    mapa = folium.Map(
        location=[-38.5, -63.5],
        zoom_start=4,
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Light Gray Base",
        attribution_control=False,
    )

    agregar_limites_provincias(mapa)

    ahora = datetime.now(TZ_AR)
    etiquetas_dia = {
        0: ahora.strftime("Hoy"),
        1: (ahora + timedelta(days=1)).strftime("Mañana"),
        2: (ahora + timedelta(days=2)).strftime("Pasado"),
    }

    capas_poligonos = {
        0: folium.FeatureGroup(name="poligonos_0", show=True).add_to(mapa),
        1: folium.FeatureGroup(name="poligonos_1", show=False).add_to(mapa),
        2: folium.FeatureGroup(name="poligonos_2", show=False).add_to(mapa),
    }
    capas_puntos = {
        0: folium.FeatureGroup(name="puntos_0", show=True).add_to(mapa),
        1: folium.FeatureGroup(name="puntos_1", show=False).add_to(mapa),
        2: folium.FeatureGroup(name="puntos_2", show=False).add_to(mapa),
    }

    poligonos_agrupados = {0: {}, 1: {}, 2: {}}

    for ev in eventos:
        for dia in ev["dias_offsets"]:
            for pts_latlon in ev["poligonos"]:
                poly_wgs = Polygon([(lon, lat) for lat, lon in pts_latlon])
                poly_m = transform(TO_METERS, poly_wgs)

                ads_afectados = []
                for ad in aeropuertos:
                    if poly_m.intersects(ad["buffer_m"]):
                        ads_afectados.append(f"{ad['oaci']} ({ad['nombre']})")
                        ad["por_dia"][dia]["eventos"].append(ev)

                if not ads_afectados:
                    continue

                geom_key = (tuple(pts_latlon), ev["nivel_clave"], ev["es_acp"])
                if geom_key not in poligonos_agrupados[dia]:
                    poligonos_agrupados[dia][geom_key] = {
                        "pts": pts_latlon,
                        "nivel_clave": ev["nivel_clave"],
                        "nivel_label": ev["nivel_label"],
                        "color": ev["color"],
                        "orden": ev["orden"],
                        "es_acp": ev["es_acp"],
                        "ads": set(),
                        "eventos": [],
                    }
                poligonos_agrupados[dia][geom_key]["ads"].update(ads_afectados)
                poligonos_agrupados[dia][geom_key]["eventos"].append(ev)

    for dia in (0, 1, 2):
        grupos = sorted(
            poligonos_agrupados[dia].values(),
            key=lambda g: (g["es_acp"], g["orden"])
        )
        for g in grupos:
            ads_str = ", ".join(sorted(g["ads"]))

            if g["es_acp"]:
                ev_acp = g["eventos"][0]
                popup_html = renderizar_popup_acp(ev_acp, ads_str)
                folium.Polygon(
                    locations=g["pts"],
                    color="#7a7a7a",
                    weight=3,
                    fill=True,
                    fill_color="#b0b0b0",
                    fill_opacity=0.25,
                    popup=folium.Popup(popup_html, max_width=380),
                    tooltip=f"ACP: {ev_acp['titulo_acp']} ({ev_acp['validez_txt']})",
                ).add_to(capas_poligonos[dia])
            else:
                evs_filtrados = {}
                for ev in g["eventos"]:
                    k = ev["fen_key"]
                    if k not in evs_filtrados:
                        evs_filtrados[k] = ev
                    else:
                        actual = evs_filtrados[k]
                        if (ev["vigente_ahora"] and not actual["vigente_ahora"]) or (
                            ev["vigente_ahora"] == actual["vigente_ahora"] and ev["orden"] > actual["orden"]
                        ):
                            evs_filtrados[k] = ev

                bloques_html = []
                nombres_fen = []
                for ev in evs_filtrados.values():
                    nombres_fen.append(ev["evento"])
                    horario = f"{ev['inicio']} - {ev['fin']}" if ev["inicio"] and ev["fin"] else "Vigente"
                    bloques_html.append(f"""
                    <div style="margin-bottom:6px; padding-bottom:6px; border-bottom:1px solid #eee;">
                        <b>{ev['tipo']}: {ev['evento']}</b><br>
                        <b>Nivel:</b> {ev['nivel_label']}<br>
                        <b>Vigencia:</b> {horario}<br>
                        <p style="margin:10px 0 0 0;">{ev['descripcion']}</p>
                    </div>
                    """)

                popup_html = f"""
                <div style="width:280px; font-family: Arial, sans-serif; font-size: 12px;">
                    {''.join(bloques_html)}
                    <b>Aeropuertos:</b> {ads_str}
                </div>
                """
                tooltip_txt = f"{' / '.join(nombres_fen)} ({g['nivel_label']}) - {ads_str}"
                folium.Polygon(
                    locations=g["pts"],
                    color=g["color"],
                    weight=2,
                    fill=True,
                    fill_color=g["color"],
                    fill_opacity=0.55,
                    popup=folium.Popup(popup_html, max_width=320),
                    tooltip=tooltip_txt,
                ).add_to(capas_poligonos[dia])

    for dia in (0, 1, 2):
        for ad in aeropuertos:
            raw_evs = ad["por_dia"][dia]["eventos"]

            por_fenomeno = {}
            for ev in raw_evs:
                k = ev["fen_key"]
                if k not in por_fenomeno:
                    por_fenomeno[k] = ev
                else:
                    actual = por_fenomeno[k]
                    if (ev["vigente_ahora"] and not actual["vigente_ahora"]) or (
                        ev["vigente_ahora"] == actual["vigente_ahora"] and ev["orden"] > actual["orden"]
                    ):
                        por_fenomeno[k] = ev

            lista_evs = sorted(por_fenomeno.values(), key=lambda e: e["orden"], reverse=True)

            if lista_evs:
                color_ad = lista_evs[0]["color"]
                label_ad = lista_evs[0]["nivel_label"]
                badges_html = f'<div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:6px; align-items:flex-start;">{"".join(renderizar_badge_html(e) for e in lista_evs)}</div>'
                detalle_txt = "".join(
                    (
                        f'<div style="font-size:11px; margin-top:5px;"><b>ACP</b> · {e["validez_txt"]} ({e["emision_txt"]})</div>'
                        if e["es_acp"]
                        else f'<div style="font-size:11px; margin-top:4px;"><b>{e["evento"]}</b> · {e["nivel_label"]} ({e["inicio"]} a {e["fin"]})</div>'
                    )
                    for e in lista_evs
                )
                popup_ad = f"""
                <div style="font-family: Arial, sans-serif; min-width:190px;">
                    <b>{ad['oaci']} - {ad['nombre']}</b><br>
                    <span style="font-size:11px; color:#555;">{etiquetas_dia[dia]}</span>
                    {badges_html}
                    {detalle_txt}
                </div>
                """
                radio = 6
                borde = "#222222"
            else:
                color_ad = COLOR_SEVERIDAD["verde"]
                label_ad = "Sin alerta"
                popup_ad = f"""
                <div style="font-family: Arial, sans-serif; font-size:12px;">
                    <b>{ad['oaci']} - {ad['nombre']}</b><br>
                    <span style="color:#555;">{etiquetas_dia[dia]}</span><br>
                    Sin alertas ni ACP en 10 km.
                </div>
                """
                radio = 4
                borde = color_ad

            if lista_evs and lista_evs[0]["es_acp"]:
                folium.Marker(
                    location=[ad["lat"], ad["lon"]],
                    icon=folium.DivIcon(
                        html='<div class="dot-acp-pulsante"></div>',
                        icon_size=(14, 14),
                        icon_anchor=(7, 7),
                    ),
                    tooltip=f"{ad['oaci']} - {ad['nombre']} ({label_ad})",
                    popup=folium.Popup(popup_ad, max_width=300),
                ).add_to(capas_puntos[dia])
            else:
                folium.CircleMarker(
                    location=[ad["lat"], ad["lon"]],
                    radius=radio,
                    color=borde,
                    weight=1,
                    fill=True,
                    fill_color=color_ad,
                    fill_opacity=0.95,
                    tooltip=f"{ad['oaci']} - {ad['nombre']} ({label_ad})",
                    popup=folium.Popup(popup_ad, max_width=300),
                ).add_to(capas_puntos[dia])

    map_var = mapa.get_name()
    p0, p1, p2 = capas_poligonos[0].get_name(), capas_poligonos[1].get_name(), capas_poligonos[2].get_name()
    m0, m1, m2 = capas_puntos[0].get_name(), capas_puntos[1].get_name(), capas_puntos[2].get_name()

    selector_html = f"""
    <div id="dia-selector" style="
        position: fixed; top: 12px; left: 50%; transform: translateX(-50%);
        z-index: 9999; background: rgba(255,255,255,0.95);
        padding: 6px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.2);
        font-family: Arial, sans-serif; display: flex; gap: 6px; align-items: center;">
        <button id="btn-0" onclick="cambiarDia(0)" style="padding:6px 12px; border:none; border-radius:6px; cursor:pointer; background:#1976d2; color:#fff; font-weight:bold;">{etiquetas_dia[0]}</button>
        <button id="btn-1" onclick="cambiarDia(1)" style="padding:6px 12px; border:none; border-radius:6px; cursor:pointer; background:#e0e0e0; color:#333; font-weight:bold;">{etiquetas_dia[1]}</button>
        <button id="btn-2" onclick="cambiarDia(2)" style="padding:6px 12px; border:none; border-radius:6px; cursor:pointer; background:#e0e0e0; color:#333; font-weight:bold;">{etiquetas_dia[2]}</button>
        <div style="width:1px; height:22px; background:#ccc; margin:0 2px;"></div>
        <button id="btn-poly" onclick="togglePoligonos()" style="padding:6px 12px; border:none; border-radius:6px; cursor:pointer; background:#455a64; color:#fff; font-weight:bold;">Ocultar polígonos</button>
    </div>
    <script>
    let diaActual = 0;
    let mostrarPoligonos = true;

    function actualizarCapas() {{
        const poligonos = [{p0}, {p1}, {p2}];
        const puntos = [{m0}, {m1}, {m2}];
        for (let i = 0; i < 3; i++) {{
            const btn = document.getElementById('btn-' + i);
            if (i === diaActual) {{
                if (!{map_var}.hasLayer(puntos[i])) {{ {map_var}.addLayer(puntos[i]); }}
                if (mostrarPoligonos) {{
                    if (!{map_var}.hasLayer(poligonos[i])) {{ {map_var}.addLayer(poligonos[i]); }}
                }} else {{
                    if ({map_var}.hasLayer(poligonos[i])) {{ {map_var}.removeLayer(poligonos[i]); }}
                }}
                btn.style.background = '#1976d2';
                btn.style.color = '#fff';
            }} else {{
                if ({map_var}.hasLayer(puntos[i])) {{ {map_var}.removeLayer(puntos[i]); }}
                if ({map_var}.hasLayer(poligonos[i])) {{ {map_var}.removeLayer(poligonos[i]); }}
                btn.style.background = '#e0e0e0';
                btn.style.color = '#333';
            }}
        }}
        const btnPoly = document.getElementById('btn-poly');
        btnPoly.textContent = mostrarPoligonos ? 'Ocultar polígonos' : 'Mostrar polígonos';
        btnPoly.style.background = mostrarPoligonos ? '#455a64' : '#90a4ae';
    }}

    function cambiarDia(d) {{
        diaActual = d;
        actualizarCapas();
    }}

    function togglePoligonos() {{
        mostrarPoligonos = !mostrarPoligonos;
        actualizarCapas();
    }}
    </script>
    """

    ultima_act = ahora.strftime("%d/%m/%Y %H:%M h")
    badge_actualizacion = f"""
    <div style="
        position: fixed; bottom: 12px; left: 12px; z-index: 9999;
        background: rgba(255,255,255,0.92); padding: 5px 10px;
        border-radius: 6px; box-shadow: 0 1px 4px rgba(0,0,0,0.2);
        font-family: Arial, sans-serif; font-size: 11px; color: #333;">
        Última actualización: <b>{ultima_act}</b>
    </div>
    """
    mapa.get_root().html.add_child(folium.Element(badge_actualizacion))

    mapa.get_root().html.add_child(folium.Element(selector_html))

    css_pulso = """
    <style>
    @keyframes pulso-acp {
        0% {
            transform: scale(1);
            box-shadow: 0 0 0 0 rgba(122, 122, 122, 0.85);
        }
        70% {
            transform: scale(1.15);
            box-shadow: 0 0 0 10px rgba(122, 122, 122, 0);
        }
        100% {
            transform: scale(1);
            box-shadow: 0 0 0 0 rgba(122, 122, 122, 0);
        }
    }
    .dot-acp-pulsante {
        width: 14px;
        height: 14px;
        background-color: #7a7a7a;
        border: 1.5px solid #222222;
        border-radius: 50%;
        animation: pulso-acp 1.6s infinite;
    }
    </style>
    """
    mapa.get_root().header.add_child(folium.Element(css_pulso))

    favicon_html = """
    <link rel="manifest" href="manifest.json">
    <meta name="theme-color" content="#1976d2">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <link rel="icon" type="image/png" href="icono.png">
    <link rel="apple-touch-icon" sizes="180x180" href="icono.png">
    <meta name="apple-mobile-web-app-title" content="eanAPP">
    <title>eanAPP · Alertas AD</title>
    """
    mapa.get_root().header.add_child(folium.Element(favicon_html))

    # Botón flotante para suscribirse a notificaciones push
    push_html = """
    <button id="btn-push" onclick="activarNotificaciones()" style="
        position: fixed; bottom: 12px; right: 12px; z-index: 9999;
        background: #1976d2; color: #fff; border: none;
        padding: 8px 14px; border-radius: 20px; font-family: Arial, sans-serif;
        font-size: 12px; font-weight: bold; box-shadow: 0 2px 6px rgba(0,0,0,0.25);
        cursor: pointer;">
        🔔 Activar alertas
    </button>
    <script>
    const VAPID_PUBLIC_KEY = "BIfGRyYUHkpDU5q1MvgyWICoZ5dDwhe6sLu3jhPZ9MRdb0tHqUWmakMV0zvCTX8VwxFPur1d9EygtbpgdrAeCSI";
    const APPS_SCRIPT_URL = "https://script.google.com/macros/s/AKfycbx0cCtIHIhx5UhONX9p-Og7tzpL3uH2QIRsN8MX0LldZLG0i1-BlJ10ZiVZcHBQy63oCA/exec";

    function urlBase64ToUint8Array(base64String) {
      const padding = "=".repeat((4 - base64String.length % 4) % 4);
      const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
      const rawData = window.atob(base64);
      const outputArray = new Uint8Array(rawData.length);
      for (let i = 0; i < rawData.length; ++i) {
        outputArray[i] = rawData.charCodeAt(i);
      }
      return outputArray;
    }

    async function actualizarEstadoBoton() {
      const btn = document.getElementById("btn-push");
      if (!("serviceWorker" in navigator) || !("PushManager" in window)) {
        btn.style.display = "none";
        return;
      }
      try {
        const reg = await navigator.serviceWorker.register("sw.js");
        const sub = await reg.pushManager.getSubscription();
        if (sub) {
          btn.textContent = "✅ Alertas activas";
          btn.style.background = "#2e7d32";
        }
      } catch (e) {
        console.error("Error SW:", e);
      }
    }

    async function activarNotificaciones() {
      const btn = document.getElementById("btn-push");
      try {
        const reg = await navigator.serviceWorker.register("sw.js");
        await navigator.serviceWorker.ready;
        const subExistente = await reg.pushManager.getSubscription();

        // Si ya estaba activa, la desactivamos
        if (subExistente) {
          await subExistente.unsubscribe();
          btn.textContent = "🔔 Activar alertas";
          btn.style.background = "#1976d2";
          alert("Alertas desactivadas en este dispositivo.");
          return;
        }

        // Si no estaba activa, pedimos permiso y suscribimos
        const permiso = await Notification.requestPermission();
        if (permiso !== "granted") {
          alert("Permiso de notificaciones denegado.");
          return;
        }
        const sub = await reg.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: urlBase64ToUint8Array(VAPID_PUBLIC_KEY)
        });
        await fetch(APPS_SCRIPT_URL, {
          method: "POST",
          mode: "no-cors",
          headers: { "Content-Type": "text/plain" },
          body: JSON.stringify(sub)
        });
        btn.textContent = "✅ Alertas activas";
        btn.style.background = "#2e7d32";
        alert("¡Listo! Ya vas a recibir alertas de eanAPP en este dispositivo.");
      } catch (e) {
        alert("Error cambiando estado de alertas: " + e);
      }
    }

    window.addEventListener("load", actualizarEstadoBoton);
    </script>
    """
    mapa.get_root().html.add_child(folium.Element(push_html))

    return mapa


if __name__ == "__main__":
    ads = preparar_aeropuertos(AEROPUERTOS)
    alertas = descargar_y_parsear_cap(RSS_ALERTAS, tipo_etiqueta="Alerta", es_acp=False)
    acps = descargar_y_parsear_cap(RSS_ACP, tipo_etiqueta="ACP", es_acp=True)
    print(f"Vigentes en SMN -> Alertas: {len(alertas)} | ACP: {len(acps)}")

    todos_eventos = alertas + acps

    enviar_notificaciones(ads, todos_eventos)

    mapa = construir_mapa(ads, todos_eventos)
    mapa.save("mapa_alertas_ad.html")
```[cite: 5]
