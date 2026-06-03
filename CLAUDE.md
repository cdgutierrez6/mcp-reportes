# MCP Reportes Server — CLAUDE.md

## Descripción del Proyecto
Servidor MCP para generación automática de reportes de marketing digital para agencias. Consolida datos de GA4, Google Ads y Meta Ads (Facebook + Instagram) y los exporta a un Excel completo listo para presentar al cliente.

## Stack
| Capa | Tecnología |
|------|-----------|
| Protocolo | MCP (Model Context Protocol) — `mcp` Python SDK |
| Lenguaje | Python 3.10+ |
| Runtime | stdio_server |
| Analytics | Google Analytics Data API v1 (GA4) |
| Google Ads | Google Ads API |
| Meta Ads | Meta Marketing API |
| Export | openpyxl / pandas (Excel) |
| Config | python-dotenv |

## Estructura
```
mcp-reportes/
├── server.py               # Entry point — registra tools MCP
├── tools/
│   ├── google_analytics.py # GA4: tráfico, eventos, conversiones
│   ├── google_ads.py       # Campañas, keywords, métricas de ads
│   └── meta_ads.py         # Facebook + Instagram: campañas, creativos
├── utils/
│   └── export_report.py    # Construcción y export del reporte Excel
├── requirements.txt
└── setup.bat
```

## Herramientas MCP disponibles
| Tool | Descripción |
|------|-------------|
| `get_ga4_report` | Tráfico y comportamiento desde Google Analytics 4 |
| `get_google_ads_report` | Métricas de campañas y keywords de Google Ads |
| `get_meta_ads_report` | Métricas de campañas Meta (Facebook + Instagram) |
| `build_full_report` | Genera el Excel completo con todas las plataformas |

## Flujo de uso típico
```
1. get_ga4_report → almacena en _session["ga4"]
2. get_google_ads_report → almacena en _session["gads"]
3. get_meta_ads_report → almacena en _session["meta"]
4. build_full_report → consolida todo → genera Excel
```

## Comandos
```bash
# Setup
setup.bat

# Instalar
pip install -r requirements.txt

# Correr
python server.py
```

## Variables de Entorno (.env)
```
# Google Analytics / Ads
GOOGLE_ADS_DEVELOPER_TOKEN=...
GOOGLE_ADS_CLIENT_ID=...
GOOGLE_ADS_CLIENT_SECRET=...
GOOGLE_ADS_REFRESH_TOKEN=...
GOOGLE_ADS_CUSTOMER_ID=...
GA4_PROPERTY_ID=...
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account.json

# Meta Ads
META_APP_ID=...
META_APP_SECRET=...
META_ACCESS_TOKEN=...
META_AD_ACCOUNT_ID=act_...
```

## Convenciones
- Session acumulativa: `_session` dict — clave por plataforma
- Cada tool retorna preview de los datos + los guarda en `_session`
- `build_full_report` siempre lee de `_session` — llamar las tools individuales primero
- Excel: una hoja por plataforma + una hoja de resumen ejecutivo

## GitHub
Repo: `cdgutierrez6/mcp-reportes` (crear si no existe)
Branch default: `main`

## Estado actual
v1.0 — funcional para agencias con acceso a las 3 plataformas.

## Reglas de trabajo
1. Credenciales → siempre en `.env`, service account JSON nunca al repo
2. Añadir `.gitignore` para `*.json` de service accounts y `venv/`
3. Nuevas plataformas → nuevo archivo en `tools/` + nueva tool en `server.py`
