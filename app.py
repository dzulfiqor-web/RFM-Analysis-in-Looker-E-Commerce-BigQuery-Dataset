# =====================================================
# IMPORT
# =====================================================
import streamlit as st
import pandas as pd
import plotly.express as px

# =====================================================
# CONFIG
# =====================================================
st.set_page_config(
    page_title="RFM Customer Analytics",
    layout="wide"
)

st.title("RFM-Based Customer Segmentation & Revenue Analysis")

# =====================================================
# SEGMENT ORDER
# =====================================================
SEGMENT_ORDER = [
    "Champions",
    "Loyal Customers",
    "Potential Loyalists",
    "At Risk",
    "Hibernating",
    "Low Value"
]

# =====================================================
# LOAD DATA
# =====================================================
@st.cache_data
def load_data():
    rfm = pd.read_csv("rfm_dashboard_ready.csv")
    trx = pd.read_csv("transaction_dashboard_ready.csv")
    return rfm, trx

rfm, trx = load_data()

# =====================================================
# DATA CLEANING (STABLE VERSION)
# =====================================================

# Segment
rfm["Segment"] = rfm["Segment"].replace("Others", "Low Value")
rfm["Segment"] = pd.Categorical(rfm["Segment"], SEGMENT_ORDER, ordered=True)

# ================= AGE SEGMENT (FINAL FIX) =================
rfm["age"] = pd.to_numeric(rfm["age"], errors="coerce")

rfm["Age Segment"] = pd.cut(
    rfm["age"],
    bins=[0, 17, 24, 34, 44, 54, 200],
    labels=[
        "Under 18",
        "18–24 (Young Adult)",
        "25–34 (Adult)",
        "35–44 (Mid Adult)",
        "45–54 (Mature)",
        "55+ (Senior)"
    ],
    right=True,
    include_lowest=True
)

# Datetime
trx["order_date"] = pd.to_datetime(trx["order_date"], errors="coerce").dt.tz_localize(None)

# Hapus kolom demografi dari transaction (ANTI ERROR)
for col in ["gender", "country"]:
    if col in trx.columns:
        trx = trx.drop(columns=[col])

# =====================================================
# SIDEBAR NAVIGATION
# =====================================================
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["EDA", "RFM Segmentation"])

# =====================================================
# FILTER
# =====================================================
st.sidebar.subheader("Filters")

country_filter = st.sidebar.multiselect(
    "Country",
    sorted(rfm["country"].dropna().unique()),
    default=sorted(rfm["country"].dropna().unique())
)

segment_filter = st.sidebar.multiselect(
    "Segment",
    SEGMENT_ORDER,
    default=SEGMENT_ORDER
)

date_filter = st.sidebar.date_input(
    "Order Date Range",
    [trx["order_date"].min(), trx["order_date"].max()]
)

# =====================================================
# APPLY FILTER
# =====================================================
rfm_f = rfm[
    (rfm["country"].isin(country_filter)) &
    (rfm["Segment"].isin(segment_filter))
]

trx_f = trx[
    (trx["order_date"] >= pd.to_datetime(date_filter[0])) &
    (trx["order_date"] <= pd.to_datetime(date_filter[1]))
].merge(
    rfm_f[["user_id", "Segment", "gender", "country", "Age Segment"]],
    on="user_id",
    how="inner"
)

# =====================================================
# KPI
# =====================================================
k1, k2, k3 = st.columns(3)
k1.metric("Total Revenue", f"{trx_f['Revenue'].sum()/1e6:.2f}M")
k2.metric("Total Customers", rfm_f["user_id"].nunique())
k3.metric("Total Orders", trx_f["order_id"].nunique())

# =====================================================
# ======================= EDA =======================
# =====================================================
if page == "EDA":

    st.header("Exploratory Data Analysis")

    rev_country = trx_f.groupby("country")["Revenue"].sum().sort_values(ascending=False).reset_index()
    fig = px.bar(rev_country, x="Revenue", y="country", orientation="h", title="Revenue by Country")
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, use_container_width=True)

    trx_f["YearMonth"] = trx_f["order_date"].dt.to_period("M").astype(str)
    fig = px.line(
        trx_f.groupby("YearMonth")["Revenue"].sum().reset_index(),
        x="YearMonth", y="Revenue", title="Revenue by Year and Month"
    )
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)

    rev_cat = trx_f.groupby("category")["Revenue"].sum().sort_values(ascending=False).reset_index()
    fig = px.bar(rev_cat, x="Revenue", y="category", orientation="h", title="Revenue by Category")
    fig.update_yaxes(autorange="reversed")
    c1.plotly_chart(fig, use_container_width=True)

    rev_brand = trx_f.groupby("brand")["Revenue"].sum().sort_values(ascending=False).head(10).reset_index()
    fig = px.bar(rev_brand, x="Revenue", y="brand", orientation="h", title="Top 10 Revenue by Brand")
    fig.update_yaxes(autorange="reversed")
    c2.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)

    fig = px.bar(
        trx_f.groupby("gender")["Revenue"].sum().reset_index(),
        x="gender", y="Revenue", title="Revenue by Gender"
    )
    c1.plotly_chart(fig, use_container_width=True)

    fig = px.bar(
        rfm_f.groupby("Age Segment")["user_id"].nunique().reset_index(),
        x="user_id", y="Age Segment", orientation="h",
        title="User Distribution by Age Segment"
    )
    fig.update_yaxes(autorange="reversed")
    c2.plotly_chart(fig, use_container_width=True)

    rev_state = trx_f.groupby("state")["Revenue"].sum().sort_values(ascending=False).head(10).reset_index()
    fig = px.bar(rev_state, x="Revenue", y="state", orientation="h", title="Top 10 Revenue by State")
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, use_container_width=True)

# =====================================================
# ================= RFM SEGMENTATION =================
# =====================================================
else:

    st.header("RFM Segmentation Analysis")

    fig = px.bar(
        trx_f.groupby("Segment")["Revenue"].sum().reindex(SEGMENT_ORDER).reset_index(),
        x="Revenue", y="Segment", orientation="h",
        category_orders={"Segment": SEGMENT_ORDER},
        title="Revenue Contribution by Segment"
    )
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, use_container_width=True)

    fig = px.bar(
        rfm_f.groupby("Segment")["user_id"].nunique().reindex(SEGMENT_ORDER).reset_index(),
        x="Segment", y="user_id",
        category_orders={"Segment": SEGMENT_ORDER},
        title="User Distribution by Segment"
    )
    st.plotly_chart(fig, use_container_width=True)

    fig = px.bar(
        rfm_f.groupby(["Segment", "Age Segment"])["user_id"].nunique().reset_index(),
        x="user_id", y="Segment", color="Age Segment",
        orientation="h", category_orders={"Segment": SEGMENT_ORDER},
        title="Age Distribution by Segment"
    )
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Segment Heatmap Analysis")

    heat_country = trx_f.groupby(["country", "Segment"])["Revenue"].sum().reset_index()
    st.plotly_chart(
        px.density_heatmap(
            heat_country, x="Segment", y="country", z="Revenue",
            category_orders={"Segment": SEGMENT_ORDER},
            color_continuous_scale="Blues",
            title="Revenue by Country and Segment"
        ),
        use_container_width=True
    )

    heat_category = trx_f.groupby(["category", "Segment"])["Revenue"].sum().reset_index()
    st.plotly_chart(
        px.density_heatmap(
            heat_category, x="Segment", y="category", z="Revenue",
            category_orders={"Segment": SEGMENT_ORDER},
            color_continuous_scale="Blues",
            title="Revenue by Category and Segment"
        ),
        use_container_width=True
    )

    heat_user = rfm_f.groupby(["country", "Segment"])["user_id"].nunique().reset_index()
    st.plotly_chart(
        px.density_heatmap(
            heat_user, x="Segment", y="country", z="user_id",
            category_orders={"Segment": SEGMENT_ORDER},
            color_continuous_scale="Greens",
            title="Total Users by Country and Segment"
        ),
        use_container_width=True
    )

# =====================================================
# FOOTER
# =====================================================
st.caption("EDA + RFM Segmentation + Revenue Analysis")

