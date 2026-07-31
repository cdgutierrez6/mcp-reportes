"""
Genera reportes Excel profesionales para agencias de marketing.
Estructura: portada resumen + hoja por plataforma.
"""
from datetime import datetime
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, numbers
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, Reference

_DOCS = Path.home() / "Documents" / "MCP-Outputs" / "mcp-reportes"

# Paleta de colores
C_HEADER_BG  = "1F3864"   # Azul oscuro
C_HEADER_FG  = "FFFFFF"
C_ACCENT     = "2E75B6"   # Azul medio
C_LIGHT_BG   = "DCE6F1"   # Azul muy claro
C_GREEN      = "375623"
C_RED_FG     = "C00000"
C_BORDER     = "BDD7EE"


def _output_path(filename: str) -> Path:
    today = datetime.now().strftime("%Y-%m-%d")
    folder = _DOCS / today
    folder.mkdir(parents=True, exist_ok=True)
    if not filename.endswith(".xlsx"):
        filename += ".xlsx"
    return folder / filename


def _header_style(ws, row, col_start, col_end, text, bg=C_HEADER_BG, fg=C_HEADER_FG, size=12):
    ws.merge_cells(start_row=row, start_column=col_start, end_row=row, end_column=col_end)
    cell = ws.cell(row=row, column=col_start, value=text)
    cell.font = Font(bold=True, color=fg, size=size)
    cell.fill = PatternFill("solid", start_color=bg)
    cell.alignment = Alignment(horizontal="center", vertical="center")
    return cell


def _col_header(ws, row, headers: list[str], start_col=1):
    border = Border(
        bottom=Side(style="thin", color=C_BORDER),
        top=Side(style="thin", color=C_BORDER),
    )
    for i, h in enumerate(headers, start=start_col):
        c = ws.cell(row=row, column=i, value=h)
        c.font = Font(bold=True, color=C_HEADER_FG, size=10)
        c.fill = PatternFill("solid", start_color=C_ACCENT)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border


def _autofit(ws, min_width=10, max_width=40):
    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=0)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(max_len + 2, min_width), max_width)


def build_report(
    ga4_data: dict = None,
    google_ads_data: dict = None,
    meta_ads_data: dict = None,
    client_name: str = "Cliente",
    filename: str = None,
) -> str:
    """
    Genera un reporte Excel completo con los datos de todas las plataformas.

    Args:
        ga4_data: Output de tools.google_analytics.get_traffic_report()
        google_ads_data: Output de tools.google_ads.get_campaigns_report()
        meta_ads_data: Output de tools.meta_ads.get_campaigns_report()
        client_name: Nombre del cliente para el reporte
        filename: Nombre del archivo (sin extensión)

    Returns:
        Ruta del archivo generado
    """
    wb = Workbook()
    wb.remove(wb.active)  # Eliminar hoja por defecto

    period = ""
    if ga4_data:
        period = ga4_data.get("date_range", "")
    elif google_ads_data:
        period = google_ads_data.get("date_range", "")
    elif meta_ads_data:
        period = meta_ads_data.get("date_range", "")

    # ── Hoja 1: Resumen Ejecutivo ─────────────────────────────────────────
    ws = wb.create_sheet("📊 Resumen")
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3

    _header_style(ws, 2, 2, 8, f"REPORTE DE MARKETING DIGITAL — {client_name.upper()}", size=14)
    ws.row_dimensions[2].height = 32
    ws.cell(row=3, column=2, value=f"Período: {period}").font = Font(italic=True, color="666666", size=10)
    ws.merge_cells(start_row=3, start_column=2, end_row=3, end_column=8)

    row = 5
    metrics_summary = []

    if ga4_data:
        t = ga4_data.get("totals", {})
        metrics_summary += [
            ("🌐 Sesiones Web (GA4)", t.get("sessions", 0), "", ""),
            ("👤 Usuarios Únicos", t.get("users", 0), "", ""),
            ("📄 Páginas Vistas", t.get("pageviews", 0), "", ""),
        ]
    if google_ads_data:
        t = google_ads_data.get("totals", {})
        metrics_summary += [
            ("🔍 Clics Google Ads", t.get("clicks", 0), "", ""),
            ("💰 Gasto Google Ads", f"${t.get('cost_usd', 0):,.2f}", "", ""),
            ("🎯 Conv. Google Ads", t.get("conversions", 0), "", ""),
        ]
    if meta_ads_data:
        t = meta_ads_data.get("totals", {})
        metrics_summary += [
            ("📘 Alcance Meta Ads", t.get("impressions", 0), "", ""),
            ("💰 Gasto Meta Ads", f"${t.get('spend_usd', 0):,.2f}", "", ""),
            ("🎯 Conv. Meta Ads", t.get("conversions", 0), "", ""),
        ]

    _col_header(ws, row, ["Métrica", "Valor", "vs. Período Anterior", "Estado"], start_col=2)
    ws.row_dimensions[row].height = 22
    row += 1

    for metric, value, vs, status in metrics_summary:
        ws.cell(row=row, column=2, value=metric).font = Font(size=10)
        c = ws.cell(row=row, column=3, value=value)
        c.font = Font(bold=True, size=10, color=C_ACCENT)
        c.alignment = Alignment(horizontal="right")
        ws.cell(row=row, column=4, value=vs)
        ws.cell(row=row, column=5, value=status)
        if row % 2 == 0:
            for col in range(2, 6):
                ws.cell(row=row, column=col).fill = PatternFill("solid", start_color=C_LIGHT_BG)
        row += 1

    _autofit(ws)

    # ── Hoja 2: Google Analytics 4 ───────────────────────────────────────
    if ga4_data:
        ws_ga = wb.create_sheet("🌐 GA4 Tráfico")
        ws_ga.sheet_view.showGridLines = False
        ws_ga.column_dimensions["A"].width = 3

        _header_style(ws_ga, 2, 2, 8, "GOOGLE ANALYTICS 4 — TRÁFICO WEB")
        ws_ga.row_dimensions[2].height = 28

        # Canales
        row = 4
        _header_style(ws_ga, row, 2, 6, "Sesiones por Canal", bg=C_ACCENT, size=11)
        row += 1
        _col_header(ws_ga, row, ["Canal", "Sesiones", "Usuarios", "Conversiones"], start_col=2)
        row += 1

        for ch in ga4_data.get("channels", []):
            ws_ga.cell(row=row, column=2, value=ch["channel"])
            ws_ga.cell(row=row, column=3, value=ch["sessions"]).alignment = Alignment(horizontal="right")
            ws_ga.cell(row=row, column=4, value=ch["users"]).alignment = Alignment(horizontal="right")
            ws_ga.cell(row=row, column=5, value=ch["conversions"]).alignment = Alignment(horizontal="right")
            if row % 2 == 0:
                for c in range(2, 6):
                    ws_ga.cell(row=row, column=c).fill = PatternFill("solid", start_color=C_LIGHT_BG)
            row += 1

        # Top páginas
        row += 1
        _header_style(ws_ga, row, 2, 5, "Top 10 Páginas", bg=C_ACCENT, size=11)
        row += 1
        _col_header(ws_ga, row, ["Página", "Vistas", "Tiempo Prom. (seg)"], start_col=2)
        row += 1

        for pg in ga4_data.get("top_pages", []):
            ws_ga.cell(row=row, column=2, value=pg["page"])
            ws_ga.cell(row=row, column=3, value=pg["views"]).alignment = Alignment(horizontal="right")
            ws_ga.cell(row=row, column=4, value=pg["avg_time_sec"]).alignment = Alignment(horizontal="right")
            if row % 2 == 0:
                for c in range(2, 5):
                    ws_ga.cell(row=row, column=c).fill = PatternFill("solid", start_color=C_LIGHT_BG)
            row += 1

        _autofit(ws_ga)

    # ── Hoja 3: Google Ads ───────────────────────────────────────────────
    if google_ads_data:
        ws_gads = wb.create_sheet("🔍 Google Ads")
        ws_gads.sheet_view.showGridLines = False
        ws_gads.column_dimensions["A"].width = 3

        _header_style(ws_gads, 2, 2, 9, "GOOGLE ADS — RENDIMIENTO DE CAMPAÑAS")
        ws_gads.row_dimensions[2].height = 28

        row = 4
        headers = ["Campaña", "Estado", "Impresiones", "Clics", "CTR %", "CPC USD", "Gasto USD", "Conversiones"]
        _col_header(ws_gads, row, headers, start_col=2)
        row += 1

        for camp in google_ads_data.get("campaigns", []):
            ws_gads.cell(row=row, column=2, value=camp["name"])
            ws_gads.cell(row=row, column=3, value=camp["status"])
            ws_gads.cell(row=row, column=4, value=camp["impressions"]).alignment = Alignment(horizontal="right")
            ws_gads.cell(row=row, column=5, value=camp["clicks"]).alignment = Alignment(horizontal="right")
            ws_gads.cell(row=row, column=6, value=camp["ctr"]).alignment = Alignment(horizontal="right")
            ws_gads.cell(row=row, column=7, value=camp["avg_cpc_usd"]).alignment = Alignment(horizontal="right")
            ws_gads.cell(row=row, column=8, value=camp["cost_usd"]).alignment = Alignment(horizontal="right")
            ws_gads.cell(row=row, column=9, value=camp["conversions"]).alignment = Alignment(horizontal="right")
            if row % 2 == 0:
                for c in range(2, 10):
                    ws_gads.cell(row=row, column=c).fill = PatternFill("solid", start_color=C_LIGHT_BG)
            row += 1

        _autofit(ws_gads)

    # ── Hoja 4: Meta Ads ─────────────────────────────────────────────────
    if meta_ads_data:
        ws_meta = wb.create_sheet("📘 Meta Ads")
        ws_meta.sheet_view.showGridLines = False
        ws_meta.column_dimensions["A"].width = 3

        _header_style(ws_meta, 2, 2, 9, "META ADS (FACEBOOK + INSTAGRAM) — RENDIMIENTO")
        ws_meta.row_dimensions[2].height = 28

        row = 4
        headers = ["Campaña", "Impresiones", "Alcance", "Frecuencia", "Clics", "CTR %", "CPC USD", "Gasto USD", "Conversiones"]
        _col_header(ws_meta, row, headers, start_col=2)
        row += 1

        for camp in meta_ads_data.get("campaigns", []):
            ws_meta.cell(row=row, column=2, value=camp["campaign"])
            ws_meta.cell(row=row, column=3, value=camp["impressions"]).alignment = Alignment(horizontal="right")
            ws_meta.cell(row=row, column=4, value=camp["reach"]).alignment = Alignment(horizontal="right")
            ws_meta.cell(row=row, column=5, value=camp["frequency"]).alignment = Alignment(horizontal="right")
            ws_meta.cell(row=row, column=6, value=camp["clicks"]).alignment = Alignment(horizontal="right")
            ws_meta.cell(row=row, column=7, value=camp["ctr_pct"]).alignment = Alignment(horizontal="right")
            ws_meta.cell(row=row, column=8, value=camp["cpc_usd"]).alignment = Alignment(horizontal="right")
            ws_meta.cell(row=row, column=9, value=camp["spend_usd"]).alignment = Alignment(horizontal="right")
            ws_meta.cell(row=row, column=10, value=camp["conversions"]).alignment = Alignment(horizontal="right")
            if row % 2 == 0:
                for c in range(2, 11):
                    ws_meta.cell(row=row, column=c).fill = PatternFill("solid", start_color=C_LIGHT_BG)
            row += 1

        _autofit(ws_meta)

    # ── Guardar ───────────────────────────────────────────────────────────
    fname = filename or f"reporte_{client_name.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    path = _output_path(fname)
    wb.save(path)
    return str(path)
