
import streamlit as st
import pandas as pd
import requests

# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Global Trade Explorer",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 Global Trade Explorer")
st.caption(
    "An interactive political economy platform exploring "
    "international trade, economic relationships, and dependency."
)

st.info(
    "Data source: United Nations Comtrade. "
    "This application currently analyzes selected bilateral "
    "merchandise trade relationships."
)

# --------------------------------------------------
# 2. COUNTRY DATABASE
# --------------------------------------------------

COUNTRIES = {
    "United States": "842",
    "China": "156",
    "Egypt": "818",
    "Germany": "276",
    "India": "699",
    "Mexico": "484",
    "Japan": "392",
    "United Kingdom": "826",
    "Brazil": "076",
    "Türkiye": "792",
    "Canada": "124",
    "France": "251",
    "Italy": "380",
    "South Korea": "410",
    "Saudi Arabia": "682",
    "United Arab Emirates": "784",
    "Australia": "036",
    "Indonesia": "360",
    "South Africa": "710",
    "Netherlands": "528",
}

# --------------------------------------------------
# 3. FETCH TRADE DATA
# --------------------------------------------------

@st.cache_data(ttl=3600, show_spinner=False)
def get_partner_trade(reporter_code, year, flow_code, partner_codes):

    url = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"

    session = requests.Session()

    rows = []
    errors = []

    for partner_name, partner_code in partner_codes:

        params = {
            "reporterCode": reporter_code,
            "period": str(year),
            "partnerCode": partner_code,
            "cmdCode": "TOTAL",
            "flowCode": flow_code,
        }

        try:
            response = session.get(
                url,
                params=params,
                timeout=25
            )

            if response.ok:

                payload = response.json()

                for record in payload.get("data", []):

                    value = record.get("primaryValue")

                    if value is None:
                        value = record.get("tradeValue")

                    if value is not None:

                        try:
                            rows.append({
                                "Partner": partner_name,
                                "Trade value (USD)": float(value)
                            })
                        except (ValueError, TypeError):
                            continue

            else:
                errors.append(
                    f"{partner_name}: HTTP {response.status_code}"
                )

        except (requests.RequestException, ValueError) as exc:

            errors.append(f"{partner_name}: {exc}")

    if not rows:
        return pd.DataFrame(), errors

    df = pd.DataFrame(rows)

    df = df.groupby(
        "Partner",
        as_index=False
    )["Trade value (USD)"].sum()

    return df.sort_values(
        "Trade value (USD)",
        ascending=False
    ), errors


# --------------------------------------------------
# 4. SIDEBAR CONTROLS
# --------------------------------------------------

with st.sidebar:

    st.title("🌐 Explore")

    country = st.selectbox(
        "Reporter country",
        list(COUNTRIES.keys())
    )

    year = st.selectbox(
        "Year",
        list(range(2024, 2016, -1)),
        index=1
    )

    flow = st.radio(
        "Trade flow",
        ["Exports", "Imports"],
        horizontal=True
    )

    flow_code = "X" if flow == "Exports" else "M"

    top_n = st.slider(
        "Trading partners to display",
        5,
        20,
        10
    )

    st.divider()

    st.caption(
        "Global Trade Explorer | Research Prototype"
    )


# --------------------------------------------------
# 5. RETRIEVE DATA
# --------------------------------------------------

reporter_code = COUNTRIES[country]

partner_codes = [
    (name, code)
    for name, code in COUNTRIES.items()
    if name != country
]

with st.spinner("Analyzing international trade data..."):

    data, errors = get_partner_trade(
        reporter_code,
        year,
        flow_code,
        partner_codes
    )


if data.empty:

    st.warning(
        "No trade data was returned for this selection. "
        "Try another country, year, or trade flow."
    )

    if errors:
        with st.expander("API request details"):
            st.write("\n".join(errors[:15]))

    st.stop()


# --------------------------------------------------
# 6. CALCULATE ECONOMIC INDICATORS
# --------------------------------------------------

data = data.copy()

total = data["Trade value (USD)"].sum()

if total <= 0:

    st.warning("The returned trade values are zero.")
    st.stop()

data["Trade Share (%)"] = (
    data["Trade value (USD)"] / total
) * 100

data["Trade Value (Billions USD)"] = (
    data["Trade value (USD)"] / 1_000_000_000
)

top = data.head(top_n).copy()

# Largest trading partner
largest_partner = data.iloc[0]

largest_share = largest_partner["Trade Share (%)"]

# Top five partner concentration
top_five_share = (
    data.head(5)["Trade value (USD)"].sum()
    / total
) * 100

# Herfindahl-Hirschman Index
hhi = (
    data["Trade Share (%)"] ** 2
).sum()

# --------------------------------------------------
# 7. AUTOMATED POLITICAL ECONOMY ANALYSIS
# --------------------------------------------------

if hhi < 1500:
    concentration = "Relatively dispersed"
    interpretation = (
        "Trade is relatively spread across the selected "
        "partner countries."
    )

elif hhi < 2500:
    concentration = "Moderately concentrated"
    interpretation = (
        "A smaller group of countries accounts for a "
        "meaningful share of trade."
    )

else:
    concentration = "Highly concentrated"
    interpretation = (
        "Trade is concentrated among relatively few "
        "selected partner countries."
    )

# --------------------------------------------------
# 8. DASHBOARD NAVIGATION
# --------------------------------------------------

overview_tab, explorer_tab, methodology_tab = st.tabs([
    "📊 Overview",
    "🔎 Data Explorer",
    "📚 Methodology"
])


# ==================================================
# TAB 1: OVERVIEW
# ==================================================

with overview_tab:

    st.header(f"{country}: International Trade Profile")

    st.caption(
        f"{year} | {flow} | Selected bilateral trade partners"
    )

    # Main statistics

    a, b, c, d = st.columns(4)

    a.metric("Reporter", country)

    b.metric(
        "Selected Partner Trade",
        f"${total / 1e9:,.2f}B"
    )

    c.metric(
        "Largest Partner",
        largest_partner["Partner"]
    )

    d.metric(
        "Largest Partner Share",
        f"{largest_share:.1f}%"
    )

    st.divider()

    # Trade concentration

    st.subheader("📈 Trade Dependency Analysis")

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Herfindahl-Hirschman Index",
            f"{hhi:,.0f}"
        )

        st.caption(
            "HHI calculated from partner shares, "
            "on a 0–10,000 scale."
        )

    with col2:

        st.metric(
            "Top Five Partner Share",
            f"{top_five_share:.1f}%"
        )

    st.write(f"**Trade concentration: {concentration}**")

    st.write(interpretation)

    st.caption(
        "HHI thresholds are illustrative concentration "
        "benchmarks, not a definitive measure of geopolitical "
        "dependence. Results cover only the selected countries."
    )

    st.divider()

    # Trading partner visualization

    st.subheader(f"🏆 Top {top_n} Trading Partners")

    chart_data = top.set_index("Partner")[
        "Trade Value (Billions USD)"
    ]

    st.bar_chart(chart_data)

    # Share visualization

    st.subheader("🌍 Distribution of Trade")

    share_data = top.set_index("Partner")[
        "Trade Share (%)"
    ]

    st.bar_chart(share_data)

    st.caption(
        "The charts display the leading selected partners. "
        "Their shares are calculated against all returned "
        "selected partner values."
    )

    st.divider()

    # Automated observations

    st.subheader("🧠 Political Economy Observations")

    st.write(
        f"**1. Leading relationship:** "
        f"{largest_partner['Partner']} is the largest "
        f"selected trading partner, accounting for "
        f"{largest_share:.1f}% of reported trade."
    )

    st.write(
        f"**2. Concentration:** "
        f"The five largest selected partners account for "
        f"{top_five_share:.1f}% of total selected-partner trade."
    )

    st.write(
        f"**3. Economic structure:** "
        f"The calculated HHI is {hhi:,.0f}, suggesting "
        f"{concentration.lower()} across the selected "
        f"trading relationships."
    )

    st.info(
        "Research question: How might the concentration of "
        "trade relationships influence a country's exposure "
        "to international economic disruptions?"
    )


# ==================================================
# TAB 2: DATA EXPLORER
# ==================================================

with explorer_tab:

    st.header("🔎 Trading Partner Database")

    st.write(
        "Search, examine, and download the trade data "
        "collected from UN Comtrade."
    )

    search = st.text_input(
        "Search for a trading partner",
        placeholder="Example: China, Egypt, Germany..."
    )

    filtered = top.copy()

    if search:

        filtered = filtered[
            filtered["Partner"].str.contains(
                search,
                case=False,
                na=False
            )
        ]

    display_data = filtered[
        [
            "Partner",
            "Trade value (USD)",
            "Trade Share (%)"
        ]
    ].copy()

    display_data["Trade value (USD)"] = (
        display_data["Trade value (USD)"]
        .map(lambda x: f"${x:,.0f}")
    )

    display_data["Trade Share (%)"] = (
        display_data["Trade Share (%)"]
        .map(lambda x: f"{x:.2f}%")
    )

    st.dataframe(
        display_data,
        use_container_width=True,
        hide_index=True
    )

    # CSV download

    csv = data.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="⬇️ Download Full Trade Dataset",
        data=csv,
        file_name=f"{country}_{flow}_{year}_trade.csv",
        mime="text/csv"
    )

    st.caption(
        "The download includes all successfully returned "
        "partners in the selected country list, not just "
        "the top partners displayed in the table."
    )


# ==================================================
# TAB 3: METHODOLOGY
# ==================================================

with methodology_tab:

    st.header("📚 Data & Methodology")

    st.subheader("Data source")

    st.write(
        "Trade statistics are retrieved from the United "
        "Nations Comtrade API. The application currently "
        "uses merchandise trade data."
    )

    st.markdown(
        "[UN Comtrade Database](https://comtradeplus.un.org/)"
    )

    st.subheader("Economic indicators")

    st.markdown("""
    **Trade Share**

    A partner's reported trade value divided by the
    combined reported trade value of all selected partners.

    **Top Five Concentration**

    The combined trade share of the five largest
    selected trading partners.

    **Herfindahl-Hirschman Index (HHI)**

    The sum of squared percentage shares of each
    selected trading partner.

    **Important limitations**

    - The application only includes 20 listed countries.
    - The API preview endpoint may return incomplete data.
    - Missing partner observations are not necessarily zero trade.
    - Merchandise trade does not capture services trade.
    - Export and import values are analyzed separately.
    - Concentration does not independently establish political
      or strategic dependence.
    """)

    st.subheader("Future research possibilities")

    st.markdown("""
    - Bilateral trade balance analysis
    - Commodity-level trade analysis
    - Historical comparisons
    - Global trade network mapping
    - Trade exposure and economic resilience
    - International sanctions and trade disruptions
    """)


# --------------------------------------------------
# 9. API ERROR REPORTING
# --------------------------------------------------

if errors:

    with st.expander(
        f"⚠️ {len(errors)} partner request(s) returned errors"
    ):

        st.write("\n".join(errors[:20]))


# --------------------------------------------------
# 10. FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Global Trade Explorer | Built with Python and Streamlit | "
    "Data: United Nations Comtrade Public Preview API | "
    "Research prototype"
)
