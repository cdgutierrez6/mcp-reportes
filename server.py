"""
MCP Reportes Server — v1.0
Genera reportes automáticos de marketing digital para agencias.

Herramientas:
  - get_ga4_report       : Tráfico y comportamiento desde Google Analytics 4
  - get_google_ads_report: Métricas de campañas Google Ads
  - get_meta_ads_report  : Métricas de campañas Meta (Facebook + Instagram)
  - build_full_report    : Genera el Excel completo con todas las plataformas
"""
import os
import json
import asyncio
from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

load_dotenv()

from tools.google_analytics import get_traffic_report
from tools.google_ads import get_campaigns_report as gads_report, get_keywords_report
from tools.meta_ads import get_campaigns_report as meta_report, get_creatives_report
from utils.export_report import build_report

app = Server("mcp-reportes")

# Caché de sesión para acumular datos antes de generar el reporte
_session: dict = {}


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="get_ga4_report",
            description=(
                "Obtiene métricas de Google Analytics 4: sesiones, usuarios, "
                "páginas vistas, bounce rate, canales de tráfico y top páginas. "
                "Guarda los datos en sesión para incluirlos en el reporte final."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "property_id": {"type": "string", "description": "ID propiedad GA4. Usa .env si no se provee."},
                    "days": {"type": "integer", "description": "Días a consultar (default 30)", "default": 30},
                },
                "required": [],
            },
        ),
        types.Tool(
            name="get_google_ads_report",
            description=(
                "Obtiene métricas de campañas Google Ads: impresiones, clics, CTR, "
                "CPC, gasto y conversiones. También incluye top palabras clave."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "ID cuenta Google Ads (sin guiones)."},
                    "days": {"type": "integer", "description": "Días a consultar (default 30)", "default": 30},
                },
                "required": [],
            },
        ),
        types.Tool(
            name="get_meta_ads_report",
            description=(
                "Obtiene métricas de Meta Ads (Facebook + Instagram): alcance, "
                "impresiones, clics, CTR, CPC, gasto y conversiones por campaña."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "ad_account_id": {"type": "string", "description": "ID cuenta publicitaria (ej. act_123...)."},
                    "days": {"type": "integer", "description": "Días a consultar (default 30)", "default": 30},
                },
                "required": [],
            },
        ),
        types.Tool(
            name="build_full_report",
            description=(
                "Genera el reporte Excel completo con todos los datos acumulados en sesión "
                "(GA4 + Google Ads + Meta Ads). Retorna la ruta del archivo generado."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "client_name": {"type": "string", "description": "Nombre del cliente para el reporte.", "default": "Cliente"},
                    "filename": {"type": "string", "description": "Nombre del archivo (sin extensión). Opcional."},
                },
                "required": [],
            },
        ),
        types.Tool(
            name="session_status",
            description="Muestra qué datos hay cargados en sesión listos para el reporte.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        types.Tool(
            name="clear_session",
            description="Limpia todos los datos de sesión.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    global _session

    # ── get_ga4_report ──────────────────────────────────────────────────
    if name == "get_ga4_report":
        try:
            data = get_traffic_report(
                property_id=arguments.get("property_id"),
                days=arguments.get("days", 30),
            )
            _session["ga4"] = data
            t = data["totals"]
            channels_preview = "\n".join(
                f"  • {c['channel']}: {c['sessions']:,} sesiones"
                for c in data["channels"][:5]
            )
            return [types.TextContent(type="text", text=(
                f"✅ GA4 cargado — Período: {data['date_range']}\n\n"
                f"📊 Totales:\n"
                f"  • Sesiones: {t['sessions']:,}\n"
                f"  • Usuarios únicos: {t['users']:,}\n"
                f"  • Nuevos usuarios: {t['new_users']:,}\n"
                f"  • Páginas vistas: {t['pageviews']:,}\n\n"
                f"🔀 Top canales:\n{channels_preview}\n\n"
                f"Datos guardados en sesión. Usa build_full_report para generar el Excel."
            ))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error GA4: {e}")]

    # ── get_google_ads_report ───────────────────────────────────────────
    elif name == "get_google_ads_report":
        try:
            data = gads_report(
                customer_id=arguments.get("customer_id"),
                days=arguments.get("days", 30),
            )
            keywords = get_keywords_report(
                customer_id=arguments.get("customer_id"),
                days=arguments.get("days", 30),
            )
            data["keywords"] = keywords
            _session["google_ads"] = data

            t = data["totals"]
            camps_preview = "\n".join(
                f"  • {c['name']}: ${c['cost_usd']:,.2f} — {c['conversions']} conv."
                for c in data["campaigns"][:4]
            )
            return [types.TextContent(type="text", text=(
                f"✅ Google Ads cargado — Período: {data['date_range']}\n\n"
                f"📊 Totales:\n"
                f"  • Clics: {t['clicks']:,}\n"
                f"  • Gasto: ${t['cost_usd']:,.2f}\n"
                f"  • Conversiones: {t['conversions']}\n"
                f"  • CTR promedio: {t['ctr']}%\n\n"
                f"🎯 Top campañas:\n{camps_preview}\n\n"
                f"Datos guardados en sesión."
            ))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error Google Ads: {e}")]

    # ── get_meta_ads_report ─────────────────────────────────────────────
    elif name == "get_meta_ads_report":
        try:
            data = meta_report(
                ad_account_id=arguments.get("ad_account_id"),
                days=arguments.get("days", 30),
            )
            creatives = get_creatives_report(
                ad_account_id=arguments.get("ad_account_id"),
                days=arguments.get("days", 30),
            )
            data["top_creatives"] = creatives
            _session["meta_ads"] = data

            t = data["totals"]
            return [types.TextContent(type="text", text=(
                f"✅ Meta Ads cargado — Período: {data['date_range']}\n\n"
                f"📊 Totales:\n"
                f"  • Impresiones: {t['impressions']:,}\n"
                f"  • Clics: {t['clicks']:,}\n"
                f"  • Gasto: ${t['spend_usd']:,.2f}\n"
                f"  • Conversiones: {t['conversions']}\n\n"
                f"Datos guardados en sesión."
            ))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error Meta Ads: {e}")]

    # ── build_full_report ───────────────────────────────────────────────
    elif name == "build_full_report":
        if not _session:
            return [types.TextContent(type="text", text=(
                "⚠️ No hay datos en sesión. Usa primero:\n"
                "  • get_ga4_report\n  • get_google_ads_report\n  • get_meta_ads_report"
            ))]
        try:
            path = build_report(
                ga4_data=_session.get("ga4"),
                google_ads_data=_session.get("google_ads"),
                meta_ads_data=_session.get("meta_ads"),
                client_name=arguments.get("client_name", "Cliente"),
                filename=arguments.get("filename"),
            )
            sources = ", ".join(k.upper().replace("_", " ") for k in _session.keys())
            return [types.TextContent(type="text", text=(
                f"✅ Reporte generado con: {sources}\n"
                f"📁 Archivo: {path}"
            ))]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error generando reporte: {e}")]

    # ── session_status ──────────────────────────────────────────────────
    elif name == "session_status":
        if not _session:
            return [types.TextContent(type="text", text="📭 Sesión vacía. No hay datos cargados.")]
        sources = []
        for k, v in _session.items():
            period = v.get("date_range", "—")
            sources.append(f"  ✅ {k.upper()}: {period}")
        return [types.TextContent(type="text", text="📊 Datos en sesión:\n" + "\n".join(sources))]

    # ── clear_session ───────────────────────────────────────────────────
    elif name == "clear_session":
        _session = {}
        return [types.TextContent(type="text", text="🗑️ Sesión limpiada.")]

    return [types.TextContent(type="text", text=f"❌ Herramienta desconocida: {name}")]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())
