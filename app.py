import json
from datetime import datetime
from zoneinfo import ZoneInfo

import gspread
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from google.oauth2.service_account import Credentials
from plotly.subplots import make_subplots


# =========================================================
# ตั้งค่า Google Sheets
# (ถ้า SHEET_ID ในโค้ดเดิมต่างจากนี้ ให้ใช้ค่าเดิมที่ใช้งานได้)
# =========================================================
SHEET_ID = "1m6Hcf40Pf92N80synyDSyQH5U3Ew5X00RJBE1EIaEl8"
TAB_NAME = "MIX"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
TZ = ZoneInfo("Asia/Bangkok")

# สีหลักของ Dashboard
PRIMARY = "#0f766e"
PRIMARY_LIGHT = "#5eead4"
MUTED = "#cbd5e1"
ACCENT = "#f59e0b"
DANGER = "#dc2626"

st.set_page_config(
    page_title="Technician Productivity",
    page_icon="📊",
    layout="wide",
)


# =========================================================
# CSS
# =========================================================
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Sarabun:wght@400;600;700;800&display=swap');

    html, body, [class*="css"], .stApp {
        font-family: 'Sarabun', sans-serif;
    }

    .stApp {
        background: #f1f5f9;
        color: #0f172a;
    }

    .block-container {
        max-width: 1500px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

    .hero {
        background: linear-gradient(120deg, #0f766e 0%, #115e59 55%, #134e4a 100%);
        border-radius: 20px;
        padding: 26px 32px;
        color: white;
        box-shadow: 0 10px 30px rgba(15, 118, 110, 0.25);
        margin-bottom: 8px;
    }

    .hero h1 {
        color: white;
        margin: 0;
        font-size: 2rem;
        font-weight: 800;
    }

    .hero p {
        color: #ccfbf1;
        margin: 6px 0 0 0;
        font-size: 1rem;
    }

    .section-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: #0f172a;
        margin: 28px 0 10px 0;
        padding-left: 12px;
        border-left: 5px solid #0f766e;
    }

    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
    }

    [data-testid="stMetricLabel"] {
        color: #64748b;
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: #0f766e;
        font-weight: 800;
    }

    [data-testid="stPlotlyChart"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 10px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
    }

    [data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid #e2e8f0;
    }

    .stButton > button,
    .stDownloadButton > button {
        background: #0f766e;
        color: #ffffff;
        border: 0;
        border-radius: 10px;
        font-weight: 600;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        background: #115e59;
        color: #ffffff;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def section(title):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)


def style_fig(fig, height=380, title=None):
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color="#0f172a")) if title else None,
        height=height,
        margin=dict(l=10, r=10, t=60 if title else 30, b=10),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(family="Sarabun, sans-serif", size=13, color="#334155"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
        hoverlabel=dict(font_family="Sarabun, sans-serif"),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#eef2f7")
    return fig


def show_chart(fig):
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# =========================================================
# อ่านข้อมูลจาก Google Sheets
# =========================================================
@st.cache_data(ttl=300)
def load_sheet_data():
    try:
        secret_value = st.secrets["gcp"]["service_account_json"]
    except Exception as error:
        raise ValueError("ไม่พบ gcp.service_account_json ใน App settings > Secrets") from error

    try:
        if isinstance(secret_value, str):
            info = json.loads(secret_value.strip())
        else:
            info = dict(secret_value)
    except Exception as error:
        raise ValueError("ค่า gcp.service_account_json ไม่ใช่ JSON ที่ถูกต้อง") from error

    credentials = Credentials.from_service_account_info(info, scopes=SCOPES)
    client = gspread.authorize(credentials)
    worksheet = client.open_by_key(SHEET_ID).worksheet(TAB_NAME)
    values = worksheet.get_all_values()
    fetched_at = datetime.now(TZ).strftime("%d/%m/%Y %H:%M")
    return values, worksheet.title, fetched_at


try:
    values, actual_tab_name, fetched_at = load_sheet_data()
except Exception as error:
    st.error(f"อ่านข้อมูลจาก Google Sheets ไม่สำเร็จ: {error}")
    st.stop()


# =========================================================
# ส่วนหัว
# =========================================================
head_left, head_right = st.columns([5, 1])

with head_left:
    st.markdown(
        f"""
        <div class="hero">
            <h1>Technician Productivity Dashboard</h1>
            <p>สรุปผลการปฏิบัติงานช่างบริการ • ข้อมูลล่าสุด {fetched_at} น.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

with head_right:
    st.write("")
    st.write("")
    if st.button("🔄 รีเฟรชข้อมูล", use_container_width=True):
        load_sheet_data.clear()
        st.rerun()


# =========================================================
# เตรียมข้อมูล
# =========================================================
if not values or len(values) < 2:
    st.warning(f"อ่านแท็บ `{actual_tab_name}` ได้ แต่ไม่พบแถวข้อมูล")
    st.stop()

raw_headers = [str(v).strip() for v in values[0]]
headers, seen = [], {}
for i, h in enumerate(raw_headers):
    h = h or f"คอลัมน์_{i + 1}"
    count = seen.get(h, 0)
    seen[h] = count + 1
    headers.append(f"{h}_{count + 1}" if count else h)

rows = []
for row in values[1:]:
    if not any(str(c).strip() for c in row):
        continue
    row = (list(row) + [""] * len(headers))[: len(headers)]
    rows.append(row)

raw = pd.DataFrame(rows, columns=headers)

if raw.empty:
    st.warning("พบหัวตาราง แต่ไม่พบแถวข้อมูล")
    st.stop()


def normalize_name(value):
    return "".join(c.lower() for c in str(value) if c.isalnum())


def find_column(possible_names):
    normalized = {normalize_name(c): c for c in raw.columns}
    for name in possible_names:
        if normalize_name(name) in normalized:
            return normalized[normalize_name(name)]
    for name in possible_names:
        key = normalize_name(name)
        for norm, original in normalized.items():
            if norm.startswith(key):
                return original
    return None


source_columns = {
    "order": find_column(["Service Order No.", "Service Order No", "Service Order"]),
    "status": find_column(["Status check", "Status"]),
    "request": find_column(["Request Date"]),
    "repair": find_column(["Repair Completed", "Repair Complete", "Repair Com"]),
    "engineer": find_column(["Engineer Name", "Engineer"]),
    "branch": find_column(["Branch_Brand", "Branch Brand", "Branch"]),
    "product": find_column(["Product type", "Product Type"]),
    "bu": find_column(["Group BU"]),
    "service_type": find_column(["Service Type"]),
    "warranty": find_column(["In Out Warranty", "In Out Warra"]),
    "score": find_column(["Score Productive", "Score Prod"]),
}

df = pd.DataFrame(index=raw.index)
for key, col in source_columns.items():
    df[key] = raw[col] if col is not None else ""


def parse_date_column(series):
    cleaned = series.astype(str).str.strip().replace(
        {"00/00/0000": "", "0": "", "nan": "", "NaT": "", "None": ""}
    )
    return pd.to_datetime(cleaned, dayfirst=True, errors="coerce")


def clean_text(series, empty_label):
    return series.fillna("").astype(str).str.strip().replace({"": empty_label, "nan": empty_label})


df["request"] = parse_date_column(df["request"])
df["repair"] = parse_date_column(df["repair"])
df["score"] = pd.to_numeric(
    df["score"].astype(str).str.replace(",", "", regex=False).str.strip(),
    errors="coerce",
).fillna(0)
df["closed"] = df["repair"].notna()
df["pending"] = ~df["closed"]

today = pd.Timestamp(datetime.now(TZ).date())


# =========================================================
# ตัวกรอง (แถบด้านซ้าย)
# =========================================================
with st.sidebar:
    st.markdown("### 🎯 ตัวกรองข้อมูล")

    selected_filters = {}
    for key, label in [
        ("branch", "ศูนย์บริการ"),
        ("bu", "Group BU"),
        ("product", "ประเภทสินค้า"),
        ("engineer", "Engineer"),
    ]:
        options = sorted({
            str(v).strip() for v in df[key].dropna()
            if str(v).strip() and str(v).lower() != "nan"
        })
        selected_filters[key] = st.selectbox(label, ["ทั้งหมด"] + options, key=f"f_{key}")

    repair_months = sorted(
        df["repair"].dropna().dt.to_period("M").astype(str).unique(),
        reverse=True,
    )
    selected_month = st.selectbox("เดือนที่ปิดงาน", ["ทั้งหมด"] + repair_months)

    st.markdown("---")
    st.markdown("### ⚙️ การแสดงผล")
    trend_range = st.select_slider(
        "ช่วงกราฟแนวโน้ม (เดือน)",
        options=[6, 12, 18, 24, "ทั้งหมด"],
        value=12,
    )
    target_rate = st.slider("เป้าหมาย % ปิดงาน", 50, 100, 95)

filtered = df.copy()
for key, value in selected_filters.items():
    if value != "ทั้งหมด":
        filtered = filtered[filtered[key].astype(str).str.strip() == value]

if selected_month != "ทั้งหมด":
    filtered = filtered[filtered["repair"].dt.to_period("M").astype(str) == selected_month]

if filtered.empty:
    st.info("ไม่พบข้อมูลตามตัวกรองที่เลือก")
    st.stop()


# =========================================================
# KPI
# =========================================================
total_jobs = len(filtered)
closed_jobs = int(filtered["closed"].sum())
pending_jobs = total_jobs - closed_jobs
close_rate = closed_jobs / total_jobs * 100 if total_jobs else 0

tat = (filtered["repair"] - filtered["request"]).dt.days
tat = tat[(tat.notna()) & (tat >= 0)]
avg_tat = tat.mean() if not tat.empty else 0

pending_data = filtered[filtered["pending"] & filtered["request"].notna()].copy()
pending_data["age"] = (today - pending_data["request"]).dt.days.clip(lower=0)
over_14 = int((pending_data["age"] > 14).sum())

section("ภาพรวมผลการดำเนินงาน")
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("งานทั้งหมด", f"{total_jobs:,}")
k2.metric("งานปิดแล้ว", f"{closed_jobs:,}")
k3.metric("งานค้าง", f"{pending_jobs:,}")
k4.metric(
    "% ปิดงาน",
    f"{close_rate:.1f}%",
    delta=f"{close_rate - target_rate:+.1f}% เทียบเป้า",
)
k5.metric("เวลาซ่อมเฉลี่ย", f"{avg_tat:.1f} วัน")
k6.metric(
    "งานค้าง > 14 วัน",
    f"{over_14:,}",
    delta="ต้องติดตาม" if over_14 else "ปกติ",
    delta_color="inverse" if over_14 else "off",
)


# =========================================================
# แนวโน้มรายเดือน (แท่ง + เส้น % ปิดงาน)
# =========================================================
section("แนวโน้มงานรับเข้าและงานปิดรายเดือน")

incoming = filtered.dropna(subset=["request"]).groupby(
    filtered["request"].dt.to_period("M")
).size()
completed = filtered.dropna(subset=["repair"]).groupby(
    filtered["repair"].dt.to_period("M")
).size()

monthly = pd.concat(
    [incoming.rename("incoming"), completed.rename("completed")], axis=1
).fillna(0).sort_index()

if trend_range != "ทั้งหมด":
    monthly = monthly.tail(int(trend_range))

if not monthly.empty:
    monthly["rate"] = (monthly["completed"] / monthly["incoming"].where(monthly["incoming"] > 0) * 100)

    labels = [p.strftime("%b %Y") for p in monthly.index]
    current_period = today.to_period("M")
    has_partial = monthly.index[-1] == current_period
    if has_partial:
        labels[-1] = labels[-1] + "*"

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=labels, y=monthly["incoming"], name="งานรับเข้า",
            marker_color=MUTED,
            hovertemplate="รับเข้า: %{y:,.0f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Bar(
            x=labels, y=monthly["completed"], name="งานปิด",
            marker_color=PRIMARY,
            text=monthly["completed"], texttemplate="%{text:,.0f}",
            textposition="outside", textfont=dict(size=11),
            hovertemplate="ปิด: %{y:,.0f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=labels, y=monthly["rate"], name="% ปิด/รับเข้า",
            mode="lines+markers", line=dict(color=ACCENT, width=3),
            marker=dict(size=8),
            hovertemplate="%{y:.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.update_layout(barmode="group", bargap=0.25)
    fig.update_yaxes(title_text="จำนวนงาน", secondary_y=False)
    fig.update_yaxes(title_text="% ปิดงาน", ticksuffix="%", showgrid=False,
                     rangemode="tozero", secondary_y=True)
    show_chart(style_fig(fig, height=430))

    if has_partial:
        st.caption("* เดือนปัจจุบันยังไม่ครบเดือน ตัวเลขจึงต่ำกว่าเดือนอื่นตามปกติ")
else:
    st.info("ไม่มีวันที่ที่อ่านได้สำหรับสร้างกราฟ")


# =========================================================
# อายุงานค้าง + สัดส่วนประเภทสินค้า
# =========================================================
section("สถานะงานค้างและสัดส่วนสินค้า")
left, right = st.columns(2)

with left:
    if not pending_data.empty:
        age_labels = ["0–3 วัน", "4–7 วัน", "8–14 วัน", "มากกว่า 14 วัน"]
        pending_data["bucket"] = pd.cut(
            pending_data["age"], bins=[-1, 3, 7, 14, float("inf")], labels=age_labels
        )
        aging = (
            pending_data["bucket"].value_counts(sort=False)
            .reindex(age_labels, fill_value=0)
            .rename_axis("ช่วงอายุ").reset_index(name="จำนวนงาน")
        )
        fig = px.bar(
            aging, x="จำนวนงาน", y="ช่วงอายุ", orientation="h",
            color="ช่วงอายุ", text="จำนวนงาน",
            color_discrete_map={
                "0–3 วัน": "#16a34a",
                "4–7 วัน": "#eab308",
                "8–14 วัน": "#f97316",
                "มากกว่า 14 วัน": DANGER,
            },
        )
        fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
        fig.update_layout(showlegend=False)
        fig.update_yaxes(categoryorder="array", categoryarray=age_labels[::-1], title=None)
        show_chart(style_fig(fig, height=360, title="อายุงานค้าง (นับจากวันรับงาน)"))
    else:
        st.success("ไม่มีงานค้าง 🎉")

with right:
    product_counts = clean_text(filtered["product"], "ไม่ระบุ").value_counts()
    if len(product_counts) > 7:
        product_counts = pd.concat([
            product_counts.head(7),
            pd.Series({"อื่น ๆ": product_counts.iloc[7:].sum()}),
        ])
    product_df = product_counts.rename_axis("ประเภทสินค้า").reset_index(name="จำนวนงาน")

    fig = px.pie(
        product_df, names="ประเภทสินค้า", values="จำนวนงาน", hole=0.6,
        color_discrete_sequence=px.colors.qualitative.Safe,
    )
    fig.update_traces(textinfo="percent", textposition="inside",
                      hovertemplate="%{label}: %{value:,} งาน<extra></extra>")
    fig.add_annotation(text=f"<b>{total_jobs:,}</b><br>งาน", showarrow=False,
                       font=dict(size=18, color="#0f172a"))
    fig.update_layout(legend=dict(orientation="v", x=1.0, y=0.5))
    show_chart(style_fig(fig, height=360, title="สัดส่วนงานตามประเภทสินค้า"))


# =========================================================
# % ปิดงานรายศูนย์ + Top 10 Engineer
# =========================================================
section("ประสิทธิภาพรายศูนย์และช่าง")
left, right = st.columns(2)

with left:
    branch_df = filtered.assign(branch_name=clean_text(filtered["branch"], "ไม่ระบุ"))
    branch_summary = (
        branch_df.groupby("branch_name")
        .agg(total=("closed", "size"), closed=("closed", "sum"))
        .reset_index()
    )
    branch_summary["rate"] = branch_summary["closed"] / branch_summary["total"] * 100
    branch_summary = branch_summary.sort_values("total", ascending=False).head(15)
    branch_summary = branch_summary.sort_values("rate")

    colors = [PRIMARY if r >= target_rate else DANGER for r in branch_summary["rate"]]
    fig = go.Figure(go.Bar(
        x=branch_summary["rate"], y=branch_summary["branch_name"], orientation="h",
        marker_color=colors,
        text=[f"{r:.1f}%" for r in branch_summary["rate"]], textposition="outside",
        customdata=branch_summary[["total", "closed"]],
        hovertemplate="%{y}<br>% ปิด: %{x:.1f}%<br>งานทั้งหมด: %{customdata[0]:,}"
                      "<br>ปิดแล้ว: %{customdata[1]:,}<extra></extra>",
        cliponaxis=False,
    ))
    fig.add_vline(x=target_rate, line_dash="dash", line_color=ACCENT,
                  annotation_text=f"เป้า {target_rate}%", annotation_position="top")
    fig.update_xaxes(range=[0, 110], ticksuffix="%")
    height = max(360, 32 * len(branch_summary) + 80)
    show_chart(style_fig(fig, height=height,
                         title="% ปิดงานรายศูนย์ (แดง = ต่ำกว่าเป้า)"))

with right:
    eng_df = filtered[filtered["closed"]].assign(
        engineer_name=lambda d: clean_text(d["engineer"], "ไม่ระบุชื่อช่าง")
    )
    eng_summary = (
        eng_df.groupby("engineer_name").size()
        .reset_index(name="จำนวนงานปิด")
        .sort_values("จำนวนงานปิด", ascending=False)
        .head(10)
    )
    if not eng_summary.empty:
        fig = px.bar(
            eng_summary, x="จำนวนงานปิด", y="engineer_name", orientation="h",
            text="จำนวนงานปิด", color="จำนวนงานปิด",
            color_continuous_scale=[PRIMARY_LIGHT, PRIMARY],
        )
        fig.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
        fig.update_layout(coloraxis_showscale=False)
        fig.update_yaxes(categoryorder="total ascending", title=None)
        show_chart(style_fig(fig, height=height, title="Top 10 Engineer (จำนวนงานปิด)"))
    else:
        st.info("ไม่พบงานที่ปิดแล้ว")


# =========================================================
# รายละเอียด (แยกเป็นแท็บ)
# =========================================================
section("ข้อมูลเชิงลึก")
tab1, tab2, tab3 = st.tabs(["📈 Score Productive รายเดือน", "📋 รายละเอียดงาน", "🔍 ตรวจสอบข้อมูล"])

with tab1:
    score_data = filtered[filtered["repair"].notna()].copy()
    if not score_data.empty:
        score_data["เดือน"] = score_data["repair"].dt.to_period("M").astype(str)
        score_data["Branch_Brand"] = clean_text(score_data["branch"], "ไม่ระบุสาขา")
        score_data["Engineer"] = clean_text(score_data["engineer"], "ไม่ระบุชื่อช่าง")

        score_table = score_data.pivot_table(
            index=["Branch_Brand", "Engineer"], columns="เดือน",
            values="score", aggfunc="sum", fill_value=0,
        )
        score_table = score_table.reindex(sorted(score_table.columns), axis=1)
        score_table["รวมคะแนน"] = score_table.sum(axis=1)
        score_table = score_table.sort_values("รวมคะแนน", ascending=False).reset_index()

        st.dataframe(score_table, use_container_width=True, hide_index=True)
        st.download_button(
            "ดาวน์โหลดตารางคะแนน CSV",
            score_table.to_csv(index=False).encode("utf-8-sig"),
            "score_productive_by_month.csv", "text/csv",
        )
    else:
        st.info("ไม่พบข้อมูลที่มีวันที่ Repair Completed")

with tab2:
    display = filtered.copy()
    for c in ["request", "repair"]:
        display[c] = display[c].dt.strftime("%d/%m/%Y").fillna("")

    display = display.rename(columns={
        "order": "Service Order No.", "status": "Status check",
        "request": "Request Date", "repair": "Repair Completed",
        "engineer": "Engineer Name", "branch": "Branch_Brand",
        "product": "Product type", "bu": "Group BU",
        "service_type": "Service Type", "warranty": "In Out Warranty",
        "score": "Score Productive",
    })
    cols = [
        "Service Order No.", "Status check", "Request Date", "Repair Completed",
        "Engineer Name", "Branch_Brand", "Product type", "Group BU",
        "Service Type", "In Out Warranty", "Score Productive",
    ]
    st.dataframe(display[cols], use_container_width=True, hide_index=True)
    st.download_button(
        "ดาวน์โหลดข้อมูล CSV",
        display[cols].to_csv(index=False).encode("utf-8-sig"),
        "mix_dashboard_data.csv", "text/csv",
    )

with tab3:
    st.write("ชื่อแท็บ:", actual_tab_name)
    st.write("จำนวนแถวข้อมูล:", f"{len(raw):,}")
    st.write("หัวตารางที่อ่านได้:")
    st.code(str(list(raw.columns)))
