# eanAPP · Monitor y Alertas Meteorológicas para Aeródromos (AD)

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-Autom%C3%A1tico-2088FF?logo=github-actions&logoColor=white)
![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-PWA-success?logo=github&logoColor=white)
![Folium](https://img.shields.io/badge/Mapa-Folium%20%2F%20Leaflet-77B829)

Aplicación web progresiva (**PWA**) y sistema automatizado de notificaciones en tiempo real para el monitoreo de **Alertas Meteorológicas, Advertencias y Avisos a Muy Corto Plazo (ACP)** del Servicio Meteorológico Nacional (SMN) en los aeródromos de la República Argentina.

---

## ✨ Características principales

* **Mapa interactivo (`Folium` / `Leaflet`)**:
  * Visualización por capas temporales: **Hoy**, **Mañana** y **Pasado**.
  * Límites provinciales y polígonos oficiales del SMN en formato **CAP (Common Alerting Protocol)**.
  * Botón para **mostrar/ocultar polígonos** y facilitar la lectura de los aeródromos.
  * **Diferenciación visual por severidad**: Verde (sin alerta), Violeta (advertencias por niebla, polvo, humo o ceniza volcánica), Amarilla, Naranja, Roja y Gris pulsante para **ACP**.
  * **Criterio espacial doble**:
    * *Mapa*: usa un buffer de **10 km** alrededor del aeródromo para alertar cercanía visual.
    * *Notificaciones*: verifica estrictamente si el punto exacto del aeródromo (`pt_m`) está **dentro** del polígono para evitar falsos positivos.
* **Notificaciones push y mensajería instantánea**:
  * **Web Push (PWA)**: suscripción directa desde el navegador/celular (`sw.js` + `manifest.json`) con gestión de suscripciones vía **Google Apps Script / Google Sheets**.
  * **Telegram**: envío automático de avisos ACP formateados en horario **UTC** al canal configurado.
* **Deduplicación unificada**:
  * Tanto el monitoreo general como el monitoreo rápido de ACP comparten el mismo archivo de historial (`notificados.json`), evitando avisos duplicados y sincronizando commits con `git pull --rebase`.
* **Resiliencia ante errores**:
  * Descarga de feeds RSS/XML del SMN mediante `get_con_reintento()` con espera progresiva ante errores `429` o timeouts de red.

---

## 🏗️ Arquitectura y flujos de trabajo

El proyecto se ejecuta de forma automática mediante **GitHub Actions** y se publica en **GitHub Pages**:

| Script / Workflow | Función | Frecuencia / Disparo |
| :--- | :--- | :--- |
| **`generar_mapa.py`** / `actualizar.yml` | Descarga alertas CAP y ACP, envía Web Push/Telegram si hay novedades, actualiza `notificados.json` y genera `mapa_alertas_ad.html` (publicado como `index.html`). | Programado (`cron-job.org`), manual o disparado por `solo_acp.py`. |
| **`solo_acp.py`** / `solo_acp.yml` | Monitoreo liviano y rápido exclusivo para **ACP**. Si detecta un ACP nuevo sobre un AD, envía Web Push + Telegram y dispara `actualizar.yml` para actualizar el mapa al instante. | Programado cada ~5 min (`cron-job.org`) o manual. |

---

## 📁 Estructura del repositorio

```text
├── .github/
│   └── workflows/
│       ├── actualizar.yml      # Genera el mapa y despliega en GitHub Pages
│       └── solo_acp.yml        # Revisión rápida de ACP y disparo de mapa
├── generar_mapa.py             # Script principal (Alertas + ACP + Mapa + Push)
├── solo_acp.py                 # Script rápido exclusivo para ACP
├── notificados.json            # Historial unificado de alertas ya notificadas
├── manifest.json               # Configuración de la Progressive Web App (PWA)
├── sw.js                       # Service Worker para notificaciones Web Push
├── icono.png                   # Ícono de la app y notificaciones
├── requirements.txt            # Dependencias de Python
└── README.md
