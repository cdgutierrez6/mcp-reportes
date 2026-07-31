"""
Meta Ads (Facebook + Instagram) — métricas de campañas y creativos.
"""
import os
from datetime import date, timedelta
from facebook_business.api import FacebookAdsApi
from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.adsinsights import AdsInsights


def _init_api():
    FacebookAdsApi.init(access_token=os.getenv("META_ACCESS_TOKEN"))


def get_campaigns_report(
    ad_account_id: str = None,
    days: int = 30,
) -> dict:
    """
    Obtiene métricas de campañas Meta: alcance, impresiones, clics, CPM, CPC, ROAS, conversiones.

    Args:
        ad_account_id: ID de cuenta publicitaria (ej. 'act_1234567890')
        days: Días a consultar

    Returns:
        Dict con campañas y totales
    """
    _init_api()

    account_id = ad_account_id or os.getenv("META_AD_ACCOUNT_ID", "")
    if not account_id:
        raise ValueError("Falta META_AD_ACCOUNT_ID en .env")
    if not account_id.startswith("act_"):
        account_id = f"act_{account_id}"

    end = date.today()
    start = end - timedelta(days=days)

    account = AdAccount(account_id)

    fields = [
        AdsInsights.Field.campaign_name,
        AdsInsights.Field.impressions,
        AdsInsights.Field.reach,
        AdsInsights.Field.clicks,
        AdsInsights.Field.ctr,
        AdsInsights.Field.cpm,
        AdsInsights.Field.cpc,
        AdsInsights.Field.spend,
        AdsInsights.Field.actions,
        AdsInsights.Field.cost_per_action_type,
        AdsInsights.Field.frequency,
    ]

    params = {
        "level": "campaign",
        "time_range": {"since": str(start), "until": str(end)},
        "time_increment": "all_days",
    }

    insights = account.get_insights(fields=fields, params=params)

    campaigns = []
    for i in insights:
        # Extraer conversiones de actions
        conversions = 0
        conv_cost = 0.0
        actions = i.get("actions", [])
        cost_per_action = i.get("cost_per_action_type", [])

        for a in actions:
            if a["action_type"] in ("purchase", "lead", "complete_registration"):
                conversions += int(a.get("value", 0))
        for c in cost_per_action:
            if c["action_type"] in ("purchase", "lead", "complete_registration"):
                conv_cost = round(float(c.get("value", 0)), 2)

        campaigns.append({
            "campaign": i.get("campaign_name", ""),
            "impressions": int(i.get("impressions", 0)),
            "reach": int(i.get("reach", 0)),
            "frequency": round(float(i.get("frequency", 0)), 2),
            "clicks": int(i.get("clicks", 0)),
            "ctr_pct": round(float(i.get("ctr", 0)), 2),
            "cpm_usd": round(float(i.get("cpm", 0)), 2),
            "cpc_usd": round(float(i.get("cpc", 0)), 2),
            "spend_usd": round(float(i.get("spend", 0)), 2),
            "conversions": conversions,
            "cost_per_conversion_usd": conv_cost,
        })

    totals = {
        "spend_usd": round(sum(c["spend_usd"] for c in campaigns), 2),
        "impressions": sum(c["impressions"] for c in campaigns),
        "clicks": sum(c["clicks"] for c in campaigns),
        "conversions": sum(c["conversions"] for c in campaigns),
    }

    return {
        "source": "meta_ads",
        "account_id": account_id,
        "period_days": days,
        "date_range": f"{start} → {end}",
        "campaigns": campaigns,
        "totals": totals,
    }


def get_creatives_report(ad_account_id: str = None, days: int = 30) -> list[dict]:
    """Top 10 creativos por CTR."""
    _init_api()
    account_id = ad_account_id or os.getenv("META_AD_ACCOUNT_ID", "")
    if not account_id.startswith("act_"):
        account_id = f"act_{account_id}"

    account = AdAccount(account_id)
    end = date.today()
    start = end - timedelta(days=days)

    fields = [
        AdsInsights.Field.ad_name,
        AdsInsights.Field.impressions,
        AdsInsights.Field.clicks,
        AdsInsights.Field.ctr,
        AdsInsights.Field.spend,
    ]

    params = {
        "level": "ad",
        "time_range": {"since": str(start), "until": str(end)},
        "sort": ["ctr_descending"],
        "limit": 10,
    }

    insights = account.get_insights(fields=fields, params=params)

    return [
        {
            "ad_name": i.get("ad_name", ""),
            "impressions": int(i.get("impressions", 0)),
            "clicks": int(i.get("clicks", 0)),
            "ctr_pct": round(float(i.get("ctr", 0)), 2),
            "spend_usd": round(float(i.get("spend", 0)), 2),
        }
        for i in insights
    ]
