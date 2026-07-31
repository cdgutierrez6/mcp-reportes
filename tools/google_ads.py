"""
Google Ads — métricas de campañas, grupos de anuncios y palabras clave.
"""
import os
from datetime import date, timedelta
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException


def _build_client() -> GoogleAdsClient:
    return GoogleAdsClient.load_from_dict({
        "developer_token": os.getenv("GOOGLE_ADS_DEVELOPER_TOKEN"),
        "client_id": os.getenv("GOOGLE_ADS_CLIENT_ID"),
        "client_secret": os.getenv("GOOGLE_ADS_CLIENT_SECRET"),
        "refresh_token": os.getenv("GOOGLE_ADS_REFRESH_TOKEN"),
        "login_customer_id": os.getenv("GOOGLE_ADS_LOGIN_CUSTOMER_ID"),
        "use_proto_plus": True,
    })


def get_campaigns_report(
    customer_id: str = None,
    days: int = 30,
) -> dict:
    """
    Obtiene métricas por campaña: impresiones, clics, CTR, CPC, conversiones, costo.

    Args:
        customer_id: ID de cuenta Google Ads (sin guiones). Usa env si no se provee.
        days: Días a consultar

    Returns:
        Dict con campañas y métricas agregadas
    """
    cid = (customer_id or os.getenv("GOOGLE_ADS_LOGIN_CUSTOMER_ID", "")).replace("-", "")
    if not cid:
        raise ValueError("Falta GOOGLE_ADS_LOGIN_CUSTOMER_ID en .env")

    client = _build_client()
    ga_service = client.get_service("GoogleAdsService")

    end = date.today()
    start = end - timedelta(days=days)

    query = f"""
        SELECT
            campaign.id,
            campaign.name,
            campaign.status,
            metrics.impressions,
            metrics.clicks,
            metrics.ctr,
            metrics.average_cpc,
            metrics.cost_micros,
            metrics.conversions,
            metrics.cost_per_conversion,
            metrics.conversion_rate
        FROM campaign
        WHERE segments.date BETWEEN '{start}' AND '{end}'
          AND campaign.status != 'REMOVED'
        ORDER BY metrics.cost_micros DESC
    """

    campaigns = []
    try:
        response = ga_service.search_stream(customer_id=cid, query=query)
        for batch in response:
            for row in batch.results:
                m = row.metrics
                campaigns.append({
                    "id": row.campaign.id,
                    "name": row.campaign.name,
                    "status": row.campaign.status.name,
                    "impressions": m.impressions,
                    "clicks": m.clicks,
                    "ctr": round(m.ctr * 100, 2),
                    "avg_cpc_usd": round(m.average_cpc / 1_000_000, 2),
                    "cost_usd": round(m.cost_micros / 1_000_000, 2),
                    "conversions": round(m.conversions, 1),
                    "cost_per_conversion_usd": round(m.cost_per_conversion / 1_000_000, 2),
                    "conversion_rate_pct": round(m.conversion_rate * 100, 2),
                })
    except GoogleAdsException as ex:
        raise RuntimeError(f"Google Ads API error: {ex.failure}") from ex

    totals = {
        "impressions": sum(c["impressions"] for c in campaigns),
        "clicks": sum(c["clicks"] for c in campaigns),
        "cost_usd": round(sum(c["cost_usd"] for c in campaigns), 2),
        "conversions": round(sum(c["conversions"] for c in campaigns), 1),
        "ctr": round(sum(c["clicks"] for c in campaigns) / max(sum(c["impressions"] for c in campaigns), 1) * 100, 2),
    }

    return {
        "source": "google_ads",
        "customer_id": cid,
        "period_days": days,
        "date_range": f"{start} → {end}",
        "campaigns": campaigns,
        "totals": totals,
    }


def get_keywords_report(customer_id: str = None, days: int = 30) -> list[dict]:
    """Top 20 palabras clave por costo."""
    cid = (customer_id or os.getenv("GOOGLE_ADS_LOGIN_CUSTOMER_ID", "")).replace("-", "")
    client = _build_client()
    ga_service = client.get_service("GoogleAdsService")

    end = date.today()
    start = end - timedelta(days=days)

    query = f"""
        SELECT
            ad_group_criterion.keyword.text,
            ad_group_criterion.keyword.match_type,
            metrics.impressions,
            metrics.clicks,
            metrics.cost_micros,
            metrics.conversions
        FROM keyword_view
        WHERE segments.date BETWEEN '{start}' AND '{end}'
          AND ad_group_criterion.status != 'REMOVED'
        ORDER BY metrics.cost_micros DESC
        LIMIT 20
    """

    keywords = []
    try:
        response = ga_service.search_stream(customer_id=cid, query=query)
        for batch in response:
            for row in batch.results:
                m = row.metrics
                kw = row.ad_group_criterion.keyword
                keywords.append({
                    "keyword": kw.text,
                    "match_type": kw.match_type.name,
                    "impressions": m.impressions,
                    "clicks": m.clicks,
                    "cost_usd": round(m.cost_micros / 1_000_000, 2),
                    "conversions": round(m.conversions, 1),
                })
    except GoogleAdsException as ex:
        raise RuntimeError(f"Google Ads API error: {ex.failure}") from ex

    return keywords
