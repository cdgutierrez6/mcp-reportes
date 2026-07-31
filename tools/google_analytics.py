"""
Google Analytics 4 — extrae métricas de tráfico web.
"""
import os
from datetime import date, timedelta
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import (
    DateRange, Dimension, Metric, RunReportRequest
)


def _client():
    return BetaAnalyticsDataClient()


def get_traffic_report(
    property_id: str = None,
    days: int = 30,
) -> dict:
    """
    Obtiene reporte de tráfico: sesiones, usuarios, bounce rate, fuentes.

    Args:
        property_id: ID de la propiedad GA4 (ej. '123456789')
        days: Días hacia atrás a consultar (default 30)

    Returns:
        Dict con métricas generales y desglose por fuente/canal
    """
    prop = property_id or os.getenv("GA4_PROPERTY_ID", "")
    if not prop:
        raise ValueError("Falta GA4_PROPERTY_ID. Configúralo en el .env")

    client = _client()
    end = date.today()
    start = end - timedelta(days=days)

    # ── Métricas generales ──
    general_req = RunReportRequest(
        property=f"properties/{prop}",
        date_ranges=[DateRange(start_date=str(start), end_date=str(end))],
        dimensions=[Dimension(name="date")],
        metrics=[
            Metric(name="sessions"),
            Metric(name="totalUsers"),
            Metric(name="newUsers"),
            Metric(name="bounceRate"),
            Metric(name="averageSessionDuration"),
            Metric(name="screenPageViews"),
        ],
    )
    general_resp = client.run_report(general_req)

    daily = []
    for row in general_resp.rows:
        daily.append({
            "date": row.dimension_values[0].value,
            "sessions": int(row.metric_values[0].value),
            "users": int(row.metric_values[1].value),
            "new_users": int(row.metric_values[2].value),
            "bounce_rate": round(float(row.metric_values[3].value) * 100, 1),
            "avg_session_sec": round(float(row.metric_values[4].value), 1),
            "pageviews": int(row.metric_values[5].value),
        })

    # ── Por canal ──
    channel_req = RunReportRequest(
        property=f"properties/{prop}",
        date_ranges=[DateRange(start_date=str(start), end_date=str(end))],
        dimensions=[Dimension(name="sessionDefaultChannelGroup")],
        metrics=[
            Metric(name="sessions"),
            Metric(name="totalUsers"),
            Metric(name="conversions"),
        ],
        order_bys=[{"metric": {"metric_name": "sessions"}, "desc": True}],
    )
    channel_resp = client.run_report(channel_req)

    channels = []
    for row in channel_resp.rows:
        channels.append({
            "channel": row.dimension_values[0].value,
            "sessions": int(row.metric_values[0].value),
            "users": int(row.metric_values[1].value),
            "conversions": int(row.metric_values[2].value),
        })

    # ── Top páginas ──
    pages_req = RunReportRequest(
        property=f"properties/{prop}",
        date_ranges=[DateRange(start_date=str(start), end_date=str(end))],
        dimensions=[Dimension(name="pagePath")],
        metrics=[Metric(name="screenPageViews"), Metric(name="averageSessionDuration")],
        order_bys=[{"metric": {"metric_name": "screenPageViews"}, "desc": True}],
        limit=10,
    )
    pages_resp = client.run_report(pages_req)

    top_pages = []
    for row in pages_resp.rows:
        top_pages.append({
            "page": row.dimension_values[0].value,
            "views": int(row.metric_values[0].value),
            "avg_time_sec": round(float(row.metric_values[1].value), 1),
        })

    return {
        "source": "google_analytics_4",
        "property_id": prop,
        "period_days": days,
        "date_range": f"{start} → {end}",
        "daily": daily,
        "channels": channels,
        "top_pages": top_pages,
        "totals": {
            "sessions": sum(d["sessions"] for d in daily),
            "users": sum(d["users"] for d in daily),
            "new_users": sum(d["new_users"] for d in daily),
            "pageviews": sum(d["pageviews"] for d in daily),
        },
    }
