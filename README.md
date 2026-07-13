# MCP Reportes — Automated Marketing Reports Server

![Python](https://img.shields.io/badge/Python_3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-Model_Context_Protocol-CC785C?style=flat-square&logo=anthropic&logoColor=white)
![Google Analytics](https://img.shields.io/badge/Google_Analytics_4-E37400?style=flat-square&logo=googleanalytics&logoColor=white)
![Google Ads](https://img.shields.io/badge/Google_Ads-4285F4?style=flat-square&logo=googleads&logoColor=white)
![Meta](https://img.shields.io/badge/Meta_Ads-0866FF?style=flat-square&logo=meta&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![openpyxl](https://img.shields.io/badge/openpyxl-1D6F42?style=flat-square&logo=microsoftexcel&logoColor=white)

> **MCP Server** — A Model Context Protocol server that consolidates Google Analytics 4, Google Ads, and Meta Ads data into a polished, client-ready Excel report, so a marketing agency can generate monthly reporting straight from an MCP client like Claude Desktop.

---

<details open>
<summary><h2>🇺🇸 English</h2></summary>

### Architecture

```mermaid
flowchart LR
    subgraph Client["MCP Client"]
        CD["Claude Desktop / any MCP host"]
    end

    subgraph Server["mcp-reportes (stdio)"]
        S["server.py<br/>Server('mcp-reportes')"]
        SESS["_session<br/>(in-memory cache)"]
        subgraph Tools["tools/"]
            GA["google_analytics.py"]
            GADS["google_ads.py"]
            META["meta_ads.py"]
        end
        subgraph Utils["utils/"]
            EXP["export_report.py"]
        end
    end

    subgraph APIs["External APIs"]
        GA4["GA4 Data API v1beta"]
        GADSAPI["Google Ads API"]
        METAAPI["Meta Marketing API"]
    end

    CD -- "stdio (JSON-RPC)" --> S
    S --> SESS
    S --> GA --> GA4
    S --> GADS --> GADSAPI
    S --> META --> METAAPI
    SESS --> EXP
    EXP -- ".xlsx" --> OUT["Documents/MCP-Outputs/<br/>mcp-reportes/YYYY-MM-DD/"]
```

---

### Features

- **Three-platform coverage** — Pulls traffic from Google Analytics 4, campaign/keyword metrics from Google Ads, and campaign/creative metrics from Meta Ads (Facebook + Instagram) through their official APIs.
- **Session-accumulated workflow** — Each fetch tool stores its result in an in-memory `_session` cache keyed by platform, so you can gather data platform-by-platform and consolidate whenever you're ready.
- **Client-ready Excel export** — `build_full_report` produces a styled workbook with an executive summary sheet plus one detail sheet per platform (branded header, banded rows, gridlines off, auto-fit columns).
- **GA4 detail** — Totals (sessions, users, new users, pageviews), sessions by channel, and the top 10 pages by views with average time.
- **Google Ads detail** — Per-campaign impressions, clicks, CTR, CPC, cost, and conversions, plus the top 20 keywords by cost.
- **Meta Ads detail** — Per-campaign reach, impressions, frequency, clicks, CTR, CPC, spend, and conversions (purchase / lead / registration), plus the top 10 creatives by CTR.
- **Sensible defaults** — Every tool defaults to a 30-day window and falls back to `.env` IDs when an argument is omitted.
- **Session introspection** — `session_status` and `clear_session` let you see what's loaded and reset between clients.

---

### Quick Start

```bash
# 1. Clone
git clone https://github.com/cdgutierrez6/mcp-reportes.git
cd mcp-reportes

# 2. Create the virtualenv and install deps
#    On Windows you can just run the bundled script:
setup.bat
#    ...or manually (any OS):
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt

# 3. Configure credentials
cp .env.example .env            # then fill in your API keys

# 4. Run the server over stdio
python server.py
```

**Connect it to Claude Desktop** — add this to your `claude_desktop_config.json` (`mcpServers` block):

```json
{
  "mcpServers": {
    "mcp-reportes": {
      "command": "C:\\ruta\\mcp-reportes\\venv\\Scripts\\python.exe",
      "args": ["C:\\ruta\\mcp-reportes\\server.py"]
    }
  }
}
```

The client launches `server.py`, which speaks JSON-RPC over stdio and exposes the tools below. A typical run: `get_ga4_report` → `get_google_ads_report` → `get_meta_ads_report` → `build_full_report`.

---

### Project Structure

```
mcp-reportes/
├── server.py                 # MCP entry point — registers tools, holds _session cache
├── tools/
│   ├── google_analytics.py   # GA4 Data API: traffic, channels, top pages
│   ├── google_ads.py         # Google Ads API: campaigns + top keywords
│   └── meta_ads.py           # Meta Marketing API: campaigns + top creatives
├── utils/
│   └── export_report.py      # Styled Excel builder (openpyxl): summary + per-platform sheets
├── requirements.txt          # Python dependencies
├── setup.bat                 # Windows one-shot venv + install
├── .env.example              # Credential template
├── n8n-cold-email-agencias.json  # Companion n8n workflow (cold outreach)
├── n8n-sales-brief.json          # Companion n8n workflow (sales brief)
└── CLAUDE.md                 # Project notes / conventions
```

---

### API Reference

MCP tools exposed by the server (`server.py`):

| Tool | Description |
|------|-------------|
| `get_ga4_report` | Fetches GA4 metrics — sessions, users, pageviews, bounce rate, traffic channels, top pages — and caches them in session. Args: `property_id` (optional, falls back to `.env`), `days` (default 30). |
| `get_google_ads_report` | Fetches Google Ads campaign metrics (impressions, clicks, CTR, CPC, cost, conversions) plus top keywords. Args: `customer_id` (optional), `days` (default 30). |
| `get_meta_ads_report` | Fetches Meta Ads (Facebook + Instagram) metrics — reach, impressions, clicks, CTR, CPC, spend, conversions — plus top creatives. Args: `ad_account_id` (optional, e.g. `act_123…`), `days` (default 30). |
| `build_full_report` | Consolidates everything currently in session (GA4 + Google Ads + Meta Ads) into a styled `.xlsx` and returns its path. Args: `client_name` (default "Cliente"), `filename` (optional). |
| `session_status` | Shows which platforms are currently loaded in session and their date ranges. |
| `clear_session` | Clears all accumulated session data. |

---

### Environment Variables

Configured in `.env` (see `.env.example`). Tool arguments override these; when an argument is omitted the server reads the matching variable.

| Variable | Description | Required |
|----------|-------------|----------|
| `GOOGLE_ADS_DEVELOPER_TOKEN` | Google Ads API developer token | For Google Ads |
| `GOOGLE_ADS_CLIENT_ID` | OAuth client ID | For Google Ads |
| `GOOGLE_ADS_CLIENT_SECRET` | OAuth client secret | For Google Ads |
| `GOOGLE_ADS_REFRESH_TOKEN` | OAuth refresh token | For Google Ads |
| `GOOGLE_ADS_LOGIN_CUSTOMER_ID` | Google Ads account ID (also used as default `customer_id`) | For Google Ads |
| `GA4_PROPERTY_ID` | GA4 property ID (default when `property_id` is omitted) | For GA4 |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to the GA4 service-account JSON | For GA4 |
| `META_ACCESS_TOKEN` | Long-lived Meta Marketing API token | For Meta Ads |
| `META_AD_ACCOUNT_ID` | Meta ad account ID, e.g. `act_1234567890` | For Meta Ads |

> Credentials live only in `.env`; the service-account JSON must never be committed. Add a `.gitignore` for `*.json` service accounts and `venv/`.

---

### Tech Stack

- **Python 3.10+** — Language and async runtime (`asyncio`).
- **MCP Python SDK (`mcp>=1.0.0`)** — Server framework and `stdio_server` transport.
- **google-analytics-data** — GA4 Data API v1beta client.
- **google-ads** — Google Ads API client (GAQL over `search_stream`).
- **facebook-business** — Meta Marketing API SDK for ad insights.
- **google-auth / google-auth-oauthlib** — OAuth and service-account auth for Google APIs.
- **pandas + openpyxl** — Excel workbook construction and styling.
- **python-dotenv** — Loads credentials from `.env`.

---

### Author

**Cristian Daniel Gutiérrez S.** — Solutions Architect | Full-Stack Engineer

[LinkedIn](https://www.linkedin.com/in/cristian-daniel-guti%C3%A9rrez-segura) · [Portfolio](https://portafolio-frontend-wheat.vercel.app) · [cdgutierrez6@gmail.com](mailto:cdgutierrez6@gmail.com)

</details>

---

<details>
<summary><h2>🇨🇴 Español</h2></summary>

### Arquitectura

```mermaid
flowchart LR
    subgraph Client["Cliente MCP"]
        CD["Claude Desktop / cualquier host MCP"]
    end

    subgraph Server["mcp-reportes (stdio)"]
        S["server.py<br/>Server('mcp-reportes')"]
        SESS["_session<br/>(caché en memoria)"]
        subgraph Tools["tools/"]
            GA["google_analytics.py"]
            GADS["google_ads.py"]
            META["meta_ads.py"]
        end
        subgraph Utils["utils/"]
            EXP["export_report.py"]
        end
    end

    subgraph APIs["APIs Externas"]
        GA4["GA4 Data API v1beta"]
        GADSAPI["Google Ads API"]
        METAAPI["Meta Marketing API"]
    end

    CD -- "stdio (JSON-RPC)" --> S
    S --> SESS
    S --> GA --> GA4
    S --> GADS --> GADSAPI
    S --> META --> METAAPI
    SESS --> EXP
    EXP -- ".xlsx" --> OUT["Documents/MCP-Outputs/<br/>mcp-reportes/YYYY-MM-DD/"]
```

---

### Características

- **Cobertura de tres plataformas** — Extrae tráfico de Google Analytics 4, métricas de campañas/keywords de Google Ads y métricas de campañas/creativos de Meta Ads (Facebook + Instagram) a través de sus APIs oficiales.
- **Flujo acumulativo por sesión** — Cada herramienta de extracción guarda su resultado en la caché en memoria `_session`, indexada por plataforma, para que puedas reunir datos plataforma por plataforma y consolidar cuando quieras.
- **Exportación a Excel lista para el cliente** — `build_full_report` genera un libro con estilos: una hoja de resumen ejecutivo más una hoja de detalle por plataforma (encabezado con marca, filas alternadas, sin cuadrícula, columnas auto-ajustadas).
- **Detalle GA4** — Totales (sesiones, usuarios, nuevos usuarios, páginas vistas), sesiones por canal y el top 10 de páginas por vistas con tiempo promedio.
- **Detalle Google Ads** — Por campaña: impresiones, clics, CTR, CPC, costo y conversiones, además del top 20 de palabras clave por costo.
- **Detalle Meta Ads** — Por campaña: alcance, impresiones, frecuencia, clics, CTR, CPC, gasto y conversiones (compra / lead / registro), además del top 10 de creativos por CTR.
- **Valores por defecto sensatos** — Cada herramienta usa una ventana de 30 días por defecto y recurre a los IDs del `.env` cuando se omite un argumento.
- **Introspección de sesión** — `session_status` y `clear_session` permiten ver qué hay cargado y reiniciar entre clientes.

---

### Inicio Rápido

```bash
# 1. Clonar
git clone https://github.com/cdgutierrez6/mcp-reportes.git
cd mcp-reportes

# 2. Crear el entorno virtual e instalar dependencias
#    En Windows basta con el script incluido:
setup.bat
#    ...o manualmente (cualquier SO):
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt

# 3. Configurar credenciales
cp .env.example .env            # luego completa tus API keys

# 4. Ejecutar el servidor sobre stdio
python server.py
```

**Conectarlo a Claude Desktop** — agrega esto a tu `claude_desktop_config.json` (bloque `mcpServers`):

```json
{
  "mcpServers": {
    "mcp-reportes": {
      "command": "C:\\ruta\\mcp-reportes\\venv\\Scripts\\python.exe",
      "args": ["C:\\ruta\\mcp-reportes\\server.py"]
    }
  }
}
```

El cliente lanza `server.py`, que habla JSON-RPC sobre stdio y expone las herramientas de abajo. Un flujo típico: `get_ga4_report` → `get_google_ads_report` → `get_meta_ads_report` → `build_full_report`.

---

### Estructura del Proyecto

```
mcp-reportes/
├── server.py                 # Entry point MCP — registra tools, mantiene la caché _session
├── tools/
│   ├── google_analytics.py   # GA4 Data API: tráfico, canales, top páginas
│   ├── google_ads.py         # Google Ads API: campañas + top keywords
│   └── meta_ads.py           # Meta Marketing API: campañas + top creativos
├── utils/
│   └── export_report.py      # Constructor Excel con estilos (openpyxl): resumen + hojas por plataforma
├── requirements.txt          # Dependencias Python
├── setup.bat                 # Setup Windows: venv + instalación en un paso
├── .env.example              # Plantilla de credenciales
├── n8n-cold-email-agencias.json  # Workflow n8n complementario (cold outreach)
├── n8n-sales-brief.json          # Workflow n8n complementario (sales brief)
└── CLAUDE.md                 # Notas / convenciones del proyecto
```

---

### Referencia de API

Herramientas MCP expuestas por el servidor (`server.py`):

| Herramienta | Descripción |
|-------------|-------------|
| `get_ga4_report` | Obtiene métricas de GA4 — sesiones, usuarios, páginas vistas, bounce rate, canales de tráfico, top páginas — y las guarda en sesión. Args: `property_id` (opcional, usa el `.env`), `days` (default 30). |
| `get_google_ads_report` | Obtiene métricas de campañas Google Ads (impresiones, clics, CTR, CPC, costo, conversiones) más top keywords. Args: `customer_id` (opcional), `days` (default 30). |
| `get_meta_ads_report` | Obtiene métricas de Meta Ads (Facebook + Instagram) — alcance, impresiones, clics, CTR, CPC, gasto, conversiones — más top creativos. Args: `ad_account_id` (opcional, ej. `act_123…`), `days` (default 30). |
| `build_full_report` | Consolida todo lo que hay en sesión (GA4 + Google Ads + Meta Ads) en un `.xlsx` con estilos y retorna su ruta. Args: `client_name` (default "Cliente"), `filename` (opcional). |
| `session_status` | Muestra qué plataformas están cargadas en sesión y sus rangos de fechas. |
| `clear_session` | Limpia todos los datos acumulados en sesión. |

---

### Variables de Entorno

Se configuran en `.env` (ver `.env.example`). Los argumentos de las herramientas tienen prioridad; cuando se omite un argumento, el servidor lee la variable correspondiente.

| Variable | Descripción | Requerida |
|----------|-------------|-----------|
| `GOOGLE_ADS_DEVELOPER_TOKEN` | Developer token de la API de Google Ads | Para Google Ads |
| `GOOGLE_ADS_CLIENT_ID` | Client ID de OAuth | Para Google Ads |
| `GOOGLE_ADS_CLIENT_SECRET` | Client secret de OAuth | Para Google Ads |
| `GOOGLE_ADS_REFRESH_TOKEN` | Refresh token de OAuth | Para Google Ads |
| `GOOGLE_ADS_LOGIN_CUSTOMER_ID` | ID de cuenta Google Ads (también default de `customer_id`) | Para Google Ads |
| `GA4_PROPERTY_ID` | ID de propiedad GA4 (default cuando se omite `property_id`) | Para GA4 |
| `GOOGLE_APPLICATION_CREDENTIALS` | Ruta al JSON de la service account de GA4 | Para GA4 |
| `META_ACCESS_TOKEN` | Token de larga duración de la Meta Marketing API | Para Meta Ads |
| `META_AD_ACCOUNT_ID` | ID de cuenta publicitaria Meta, ej. `act_1234567890` | Para Meta Ads |

> Las credenciales viven solo en `.env`; el JSON de la service account nunca se commitea. Agrega un `.gitignore` para los `*.json` de service accounts y para `venv/`.

---

### Tecnologías

- **Python 3.10+** — Lenguaje y runtime asíncrono (`asyncio`).
- **MCP Python SDK (`mcp>=1.0.0`)** — Framework del servidor y transporte `stdio_server`.
- **google-analytics-data** — Cliente de la GA4 Data API v1beta.
- **google-ads** — Cliente de la API de Google Ads (GAQL vía `search_stream`).
- **facebook-business** — SDK de la Meta Marketing API para insights de anuncios.
- **google-auth / google-auth-oauthlib** — Autenticación OAuth y service-account para las APIs de Google.
- **pandas + openpyxl** — Construcción y estilizado del libro de Excel.
- **python-dotenv** — Carga las credenciales desde `.env`.

---

### Autor

**Cristian Daniel Gutiérrez S.** — Arquitecto de Soluciones | Ingeniero Full-Stack

[LinkedIn](https://www.linkedin.com/in/cristian-daniel-guti%C3%A9rrez-segura) · [Portafolio](https://portafolio-frontend-wheat.vercel.app) · [cdgutierrez6@gmail.com](mailto:cdgutierrez6@gmail.com)

</details>
