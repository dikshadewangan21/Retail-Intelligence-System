import time
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ─────────────────────────────────────────────────────────────
#  PAGE CONFIG
#  Must be the very first Streamlit call in the file.
#  layout="wide" gives us full-width columns for KPI cards.
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Retail Intelligence",
    page_icon="🛒",
    layout="wide",
)

# ─────────────────────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────────────────────

BASE_URL       = "http://127.0.0.1:8000"
REFRESH_SECS   = 5
SUMMARY_URL    = f"{BASE_URL}/analytics/summary"
ZONES_URL      = f"{BASE_URL}/analytics/zones"


# ─────────────────────────────────────────────────────────────
#  CUSTOM CSS  (unchanged + new insight-card styles appended)
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── existing styles (unchanged) ── */
.kpi-card {
    background: #1e1e2e;
    border: 1px solid #2e2e4e;
    border-radius: 12px;
    padding: 20px 24px;
    text-align: center;
}
.kpi-label {
    font-size: 13px;
    color: #888;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-bottom: 6px;
}
.kpi-value {
    font-size: 48px;
    font-weight: 700;
    margin: 0;
    line-height: 1;
}
.kpi-accent {
    height: 3px;
    border-radius: 2px;
    margin-top: 14px;
}
.section-title {
    font-size: 18px;
    font-weight: 600;
    color: #e0e0e0;
    margin: 32px 0 12px 0;
    border-left: 4px solid #7c6af7;
    padding-left: 10px;
}
.status-pill {
    display: inline-block;
    background: #1a3a2a;
    color: #4caf8a;
    font-size: 12px;
    padding: 3px 10px;
    border-radius: 20px;
    border: 1px solid #2e6a4e;
}
.error-banner {
    background: #3a1e1e;
    border: 1px solid #7a3030;
    border-radius: 8px;
    padding: 12px 16px;
    color: #f08080;
    font-size: 14px;
}

/* ── NEW: AI insight card ── */
.insight-card {
    background: #16213e;
    border: 1px solid #1f3a6e;
    border-radius: 12px;
    padding: 18px 22px;
    margin-bottom: 12px;
    display: flex;
    align-items: flex-start;
    gap: 14px;
}
/* Coloured icon circle on the left */
.insight-icon {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 17px;
    flex-shrink: 0;
    margin-top: 2px;
}
/* Right-side text block */
.insight-body {
    flex: 1;
}
.insight-title {
    font-size: 13px;
    font-weight: 600;
    color: #8899cc;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin-bottom: 4px;
}
.insight-value {
    font-size: 16px;
    font-weight: 700;
    color: #e8eaf6;
    margin-bottom: 4px;
}
.insight-rec {
    font-size: 13px;
    color: #7a8aaa;
    line-height: 1.5;
}
/* Severity badge inside a card */
.badge {
    display: inline-block;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 20px;
    margin-left: 8px;
    vertical-align: middle;
}
.badge-green  { background:#1a3a2a; color:#4caf8a; border:1px solid #2e6a4e; }
.badge-yellow { background:#3a3010; color:#d4b840; border:1px solid #6a5e20; }
.badge-red    { background:#3a1e1e; color:#f08080; border:1px solid #7a3030; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
#  DATA FETCHERS  (unchanged)
# ─────────────────────────────────────────────────────────────

def fetch_summary() -> dict | None:
    try:
        r = requests.get(SUMMARY_URL, timeout=3)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException:
        return None


def fetch_zones() -> dict | None:
    try:
        r = requests.get(ZONES_URL, timeout=3)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException:
        return None


# ─────────────────────────────────────────────────────────────
#  KPI CARD RENDERER  (unchanged)
# ─────────────────────────────────────────────────────────────

def kpi_card(label: str, value: int, color: str):
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value" style="color:{color};">{value}</div>
        <div class="kpi-accent" style="background:{color};"></div>
    </div>
    """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
#  ZONE BAR CHART  (unchanged)
# ─────────────────────────────────────────────────────────────

def zone_bar_chart(zones: dict):
    if not zones:
        st.info("No zone data available yet.")
        return

    df = pd.DataFrame(
        sorted(zones.items(), key=lambda x: x[1], reverse=True),
        columns=["Zone", "Visits"],
    )

    fig = px.bar(
        df,
        x="Visits",
        y="Zone",
        orientation="h",
        text="Visits",
        color="Visits",
        color_continuous_scale=[
            [0.0, "#3d2b6b"],
            [0.5, "#6a4fc8"],
            [1.0, "#a78bfa"],
        ],
    )
    fig.update_traces(textposition="outside", textfont_size=13)
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#12121f",
        font_color="#cccccc",
        margin=dict(l=0, r=40, t=20, b=20),
        height=max(280, len(df) * 52),
        coloraxis_showscale=False,
        xaxis=dict(showgrid=True, gridcolor="#2a2a3a", gridwidth=0.5, title=None),
        yaxis=dict(title=None, autorange="reversed"),
    )
    st.plotly_chart(fig, use_container_width=True, key="zone_bar_chart")


# ─────────────────────────────────────────────────────────────
#  CONVERSION FUNNEL CHART  (unchanged)
# ─────────────────────────────────────────────────────────────

def funnel_chart(summary: dict, zone_total: int):
    stages = ["Entries", "Zone Visits", "Purchases"]
    values = [
        summary.get("entries", 0),
        zone_total,
        summary.get("purchases", 0),
    ]
    fig = go.Figure(go.Funnel(
        y=stages,
        x=values,
        textinfo="value+percent initial",
        marker=dict(color=["#7c6af7", "#4fa8d8", "#4caf8a"]),
        connector=dict(line=dict(color="#2a2a3a", width=2)),
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#cccccc",
        margin=dict(l=0, r=0, t=20, b=20),
        height=280,
    )
    st.plotly_chart(fig, use_container_width=True, key="funnel_chart")


# ─────────────────────────────────────────────────────────────
#  NEW: generate_insights
#
#  Pure function — takes summary and zones dicts, returns a list
#  of insight dicts. No Streamlit calls here — all logic is
#  separate from rendering so it's easy to test or extend.
#
#  Each insight dict:
#    icon      — emoji shown in the coloured circle
#    icon_bg   — CSS background colour for the icon circle
#    title     — small uppercase label (e.g. "Most Visited Zone")
#    value     — the main answer (e.g. "Electronics — 35 visits")
#    badge     — optional short label ("Good", "Low", etc.)
#    badge_cls — CSS class controlling badge colour
#    rec       — one-sentence recommendation
# ─────────────────────────────────────────────────────────────

def generate_insights(summary: dict, zones: dict) -> list[dict]:
    insights = []

    visitors  = summary.get("total_visitors", 0)
    entries   = summary.get("entries",        0)
    purchases = summary.get("purchases",      0)

    # ── 1. Most Visited Zone ─────────────────────────────────
    if zones:
        top_zone   = max(zones, key=zones.get)
        top_visits = zones[top_zone]
        zone_share = round(top_visits / sum(zones.values()) * 100) if zones else 0
        insights.append({
            "icon":      "📍",
            "icon_bg":   "#2a1a4e",
            "title":     "Most Visited Zone",
            "value":     f"{top_zone.title()} — {top_visits} visits ({zone_share}% of traffic)",
            "badge":     "Top Zone",
            "badge_cls": "badge-green",
            "rec":       f"Station promotions or product displays near {top_zone.title()} "
                         f"to capitalise on the highest foot traffic.",
        })
    else:
        insights.append({
            "icon":      "📍",
            "icon_bg":   "#2a1a4e",
            "title":     "Most Visited Zone",
            "value":     "No zone data yet",
            "badge":     "",
            "badge_cls": "",
            "rec":       "Zone data will appear once visitors start moving through the store.",
        })

    # ── 2. Conversion Rate ───────────────────────────────────
    # Purchases ÷ Entries × 100
    # We use entries (not total_visitors) because not every
    # tracked visitor necessarily crossed the entry line.
    conv_rate = round(purchases / entries * 100) if entries > 0 else 0

    if conv_rate >= 40:
        badge, badge_cls = "Excellent", "badge-green"
        rec = "Conversion is strong. Replicate current promotions across other zones."
    elif conv_rate >= 20:
        badge, badge_cls = "Average", "badge-yellow"
        rec = "Consider targeted discounts near high-traffic zones to lift conversions."
    else:
        badge, badge_cls = "Needs Attention", "badge-red"
        rec = "Low conversion detected. Review product placement and staff availability."

    insights.append({
        "icon":      "🎯",
        "icon_bg":   "#1a2e1a",
        "title":     "Conversion Rate",
        "value":     f"{conv_rate}%  ({purchases} purchases from {entries} entries)",
        "badge":     badge,
        "badge_cls": badge_cls,
        "rec":       rec,
    })

    # ── 3. Visitor Engagement ────────────────────────────────
    # Proxy: average zone visits per visitor.
    zone_total    = sum(zones.values()) if zones else 0
    avg_zone_hits = round(zone_total / visitors, 1) if visitors > 0 else 0

    if avg_zone_hits >= 3:
        eng_level, badge, badge_cls = "High", "High", "badge-green"
        rec = "Visitors are exploring multiple zones — ideal for upselling."
    elif avg_zone_hits >= 1.5:
        eng_level, badge, badge_cls = "Moderate", "Moderate", "badge-yellow"
        rec = "Improve store signage to guide visitors toward lesser-seen zones."
    else:
        eng_level, badge, badge_cls = "Low", "Low", "badge-red"
        rec = "Visitors aren't browsing broadly. Check aisle layout and lighting."

    insights.append({
        "icon":      "👥",
        "icon_bg":   "#1e2a3a",
        "title":     "Visitor Engagement",
        "value":     f"{eng_level} — avg {avg_zone_hits} zone visits per visitor",
        "badge":     badge,
        "badge_cls": badge_cls,
        "rec":       rec,
    })

    # ── 4. Purchase Performance ──────────────────────────────
    # Buckets based on absolute purchase count relative to visitors.
    if visitors == 0:
        perf, badge, badge_cls = "No data", "", ""
        rec = "Awaiting visitor and purchase data."
    else:
        purchase_ratio = purchases / visitors
        if purchase_ratio >= 0.5:
            perf, badge, badge_cls = "Above Average", "Above Average", "badge-green"
            rec = "More than half of visitors are purchasing — maintain current strategy."
        elif purchase_ratio >= 0.25:
            perf, badge, badge_cls = "On Track", "On Track", "badge-yellow"
            rec = "Purchase rate is acceptable. A loyalty incentive could push it higher."
        else:
            perf, badge, badge_cls = "Below Average", "Below Average", "badge-red"
            rec = "Purchase rate is low. Evaluate pricing strategy and checkout experience."

    insights.append({
        "icon":      "🛍️",
        "icon_bg":   "#1a3a1a",
        "title":     "Purchase Performance",
        "value":     f"{perf} — {purchases} purchases from {visitors} visitors",
        "badge":     badge,
        "badge_cls": badge_cls,
        "rec":       rec,
    })

    # ── 5. Store Recommendation ──────────────────────────────
    # Synthesises the data above into one top-level action.
    if conv_rate < 20 and avg_zone_hits < 1.5:
        top_rec = ("Both conversion and engagement are low. Priority action: "
                   "reorganise the store floor plan and add staff near the entrance.")
    elif conv_rate < 20:
        top_rec = ("Engagement is good but visitors aren't converting. "
                   "Add clear calls-to-action and promotional pricing near the billing zone.")
    elif avg_zone_hits < 1.5:
        top_rec = ("Conversions are healthy but visitors skip most zones. "
                   f"Add cross-sell displays linking {top_zone.title() if zones else 'popular zones'} "
                   "to lower-traffic areas.")
    else:
        top_rec = ("Store is performing well. Focus on sustaining current traffic patterns "
                   "and introduce a loyalty programme to increase repeat visits.")

    insights.append({
        "icon":      "💡",
        "icon_bg":   "#2e2a10",
        "title":     "Store Recommendation",
        "value":     "AI-generated action plan",
        "badge":     "Priority",
        "badge_cls": "badge-yellow",
        "rec":       top_rec,
    })

    return insights


# ─────────────────────────────────────────────────────────────
#  NEW: render_insights
#  Renders the list returned by generate_insights() as cards.
# ─────────────────────────────────────────────────────────────

def render_insights(insights: list[dict]):
    # Two-column grid — 5 insights → col A gets 3, col B gets 2
    col_a, col_b = st.columns(2)

    for i, ins in enumerate(insights):
        badge_html = (
            f'<span class="badge {ins["badge_cls"]}">{ins["badge"]}</span>'
            if ins["badge"] else ""
        )
        card_html = f"""
        <div class="insight-card">
            <div class="insight-icon" style="background:{ins['icon_bg']};">
                {ins['icon']}
            </div>
            <div class="insight-body">
                <div class="insight-title">{ins['title']}</div>
                <div class="insight-value">{ins['value']}{badge_html}</div>
                <div class="insight-rec">↳ {ins['rec']}</div>
            </div>
        </div>
        """
        # Alternate between left and right columns
        if i % 2 == 0:
            col_a.markdown(card_html, unsafe_allow_html=True)
        else:
            col_b.markdown(card_html, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
#  RENDER DASHBOARD
# ─────────────────────────────────────────────────────────────

def render():

    # ── Header (unchanged) ───────────────────────────────────
    col_title, col_status = st.columns([5, 1])
    with col_title:
        st.markdown("## 🛒 Retail Intelligence Dashboard")
    with col_status:
        st.markdown(
            '<div style="text-align:right;padding-top:16px;">'
            '<span class="status-pill">● LIVE</span></div>',
            unsafe_allow_html=True,
        )

    st.caption(f"Auto-refreshes every {REFRESH_SECS} seconds · "
               f"Backend: `{BASE_URL}`")
    st.divider()

    # ── Fetch data ───────────────────────────────────────────
    summary = fetch_summary()
    zones   = fetch_zones()

    if summary is None:
        st.markdown(
            '<div class="error-banner">⚠️  Cannot reach backend at '
            f'<code>{BASE_URL}</code>. Make sure FastAPI is running.'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    # ── KPI Cards (unchanged) ────────────────────────────────
    st.markdown('<div class="section-title">Live Metrics</div>',
                unsafe_allow_html=True)
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        kpi_card("Total Visitors", summary.get("total_visitors", 0), "#a78bfa")
    with k2:
        kpi_card("Entries",        summary.get("entries", 0),        "#4fa8d8")
    with k3:
        kpi_card("Purchases",      summary.get("purchases", 0),      "#4caf8a")
    with k4:
        kpi_card("Exits",          summary.get("exits", 0),          "#f08060")

    # ── Zone Analytics (unchanged) ───────────────────────────
    st.markdown('<div class="section-title">Zone Analytics</div>',
                unsafe_allow_html=True)
    left, right = st.columns([3, 2])
    zone_total  = sum(zones.values()) if zones else 0
    with left:
        st.markdown("**Zone visit breakdown**")
        zone_bar_chart(zones or {})
    with right:
        st.markdown("**Conversion funnel**")
        funnel_chart(summary, zone_total)

    # ── Zone Detail Table (unchanged) ────────────────────────
    if zones:
        st.markdown('<div class="section-title">Zone Detail</div>',
                    unsafe_allow_html=True)
        df = pd.DataFrame(
            sorted(zones.items(), key=lambda x: x[1], reverse=True),
            columns=["Zone", "Visits"],
        )
        total = df["Visits"].sum()
        df["Share (%)"] = (df["Visits"] / total * 100).round(1)
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Zone":      st.column_config.TextColumn("Zone"),
                "Visits":    st.column_config.NumberColumn("Visits", format="%d"),
                "Share (%)": st.column_config.ProgressColumn(
                    "Share (%)", min_value=0, max_value=100, format="%.1f%%"
                ),
            },
        )

    # ── NEW: AI Insights ─────────────────────────────────────
    st.markdown('<div class="section-title">🤖 AI Insights</div>',
                unsafe_allow_html=True)
    st.caption("Dynamically generated from live analytics data.")

    insights = generate_insights(summary, zones or {})
    render_insights(insights)

    # ── Footer (unchanged) ───────────────────────────────────
    st.divider()
    st.caption(f"Last updated: {time.strftime('%H:%M:%S')}  ·  "
               "Retail Intelligence System")


# ─────────────────────────────────────────────────────────────
#  AUTO-REFRESH LOOP  (unchanged)
# ─────────────────────────────────────────────────────────────

placeholder = st.empty()

while True:
    with placeholder.container():
        render()
    time.sleep(REFRESH_SECS)