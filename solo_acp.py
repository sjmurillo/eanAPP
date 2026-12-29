import hashlib
import json
import os
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

import feedparser
import requests
from pyproj import Transformer
from shapely.geometry import Point, Polygon
from shapely.ops import transform

NTFY_TOPIC = "eanAPP-2411"
ARCHIVO_NOTIFICADOS = "notificados_acp.json"
RSS_ACP = "https://ssl.smn.gob.ar/feeds/CAP/avisocortoplazo/rss_acpCAP.xml"
HEADERS = {"User-Agent": "Mozilla/5.0"}
RADIO_METROS = 10_000
TZ_AR = timezone(timedelta(hours=-3))

TO_METERS = Transformer.from_crs(
    "EPSG:4326",
    "+proj=aeqd +lat_0=-38 +lon_0=-64 +datum=WGS84 +units=m +no_defs",
    always_xy=True,
).transform

# Importamos tu lista de aeropuertos directamente desde generar_mapa.py
from generar_mapa import AEROPUERTOS, a_hora_ar, formatear_emision_es, calcular_validez_txt, parsear_poligono_cap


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
    with open(ARCHIVO_NOTIFICADOS, "w", encoding="utf-8") as f:
        json.dump(sorted(ids_set)[-300:], f, indent=2)


def main():
    ads = []
    for a in AEROPUERTOS:
        d = dict(a)
        d["buffer_m"] = transform(TO_METERS, Point(d["lon"], d["lat"])).buffer(RADIO_METROS)
        ads.append(d)

    session = requests.Session()
    session.headers.update(HEADERS)

    try:
        r_rss = session.get(RSS_ACP, timeout=15)
        r_rss.raise_for_status()
        feed = feedparser.parse(r_rss.content)
    except Exception as e:
        print(f"⚠️ Error RSS ACP: {e}")
        return

    ahora = datetime.now(TZ_AR)
    ya_notificados = cargar_notificados()
    nuevos = set(ya_notificados)
    enviadas = 0

    for entry in feed.entries:
        xml_url = entry.get("link")
        if not xml_url or xml_url.rstrip("/") == "https://www.smn.gob.ar/rss":
            continue
        try:
            r = session.get(xml_url, timeout=10)
            r.raise_for_status()
            root = ET.fromstring(r.content)
        except Exception:
            continue

        ns = {"cap": "urn:oasis:names:tc:emergency:cap:1.2"}
        info = root.find("cap:info", ns) or root.find("info")
        if info is None:
            continue
        if not root.find("cap:info", ns):
            ns = {}

        def get_text(tag):
            el = info.find(f"cap:{tag}", ns) if ns else info.find(tag)
            return el.text.strip() if el is not None and el.text else ""

        def get_root_text(tag):
            el = root.find(f"cap:{tag}", ns) if ns else root.find(tag)
            return el.text.strip() if el is not None and el.text else ""

        expires_dt = a_hora_ar(get_text("expires"), es_acp=True)
        if expires_dt and ahora > expires_dt:
            continue

        onset_dt = a_hora_ar(get_text("onset") or get_text("effective"), es_acp=True)
        sent_dt = a_hora_ar(get_root_text("sent"), es_acp=True) or onset_dt
        titulo_acp = (get_text("headline") or entry.get("title") or get_text("event") or "AVISO A CORTO PLAZO").strip().upper()
        inicio_str = onset_dt.strftime("%d/%m %H:%M") if onset_dt else ""
        fin_str = expires_dt.strftime("%d/%m %H:%M") if expires_dt else ""

        areas = info.findall("cap:area", ns) if ns else info.findall("area")
        ads_afectados = set()
        for area in areas:
            poly_el = area.find("cap:polygon", ns) if ns else area.find("polygon")
            if poly_el is not None and poly_el.text:
                pts = parsear_poligono_cap(poly_el.text)
                if len(pts) >= 3:
                    poly_m = transform(TO_METERS, Polygon([(lon, lat) for lat, lon in pts]))
                    for ad in ads:
                        if poly_m.intersects(ad["buffer_m"]):
                            ads_afectados.add(f"{ad['oaci']} ({ad['nombre']})")

        if not ads_afectados:
            continue

        ads_txt = ", ".join(sorted(ads_afectados))
        clave_dedup = f"ACP|{titulo_acp}|{inicio_str}|{fin_str}|{ads_txt}"
        uid = hashlib.sha1(clave_dedup.encode("utf-8")).hexdigest()[:16]

        if uid in ya_notificados or uid in nuevos:
            continue

        validez_txt = calcular_validez_txt(onset_dt or sent_dt, expires_dt)
        emision_txt = formatear_emision_es(sent_dt)
        cuerpo = f"AD: {ads_txt}\n{validez_txt} | {emision_txt}"

        try:
            resp = requests.post(
                f"https://ntfy.sh/{NTFY_TOPIC}",
                data=cuerpo.encode("utf-8"),
                headers={
                    "Title": f"ACP - {titulo_acp}".encode("utf-8"),
                    "Priority": "high",
                    "Tags": "warning,triangular_flag_on_post",
                },
                timeout=10,
            )
            if resp.status_code == 200:
                nuevos.add(uid)
                enviadas += 1
        except Exception as e:
            print(f"⚠️ Error ntfy: {e}")

    guardar_notificados(nuevos)
    print(f"⚡ ACP revisados. Notificaciones nuevas: {enviadas}")


if __name__ == "__main__":
    main()
