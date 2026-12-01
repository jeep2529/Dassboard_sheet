import json
from pathlib import Path

import gspread
import pandas as pd
import plotly.express as px
import streamlit as st
from google.oauth2.service_account import Credentials


# ==================================================
# ตั้งค่า Google Sheets
# ==================================================
SHEET_ID = "1m6Hcf40Pf92N80synyDSyQH5U3Ew5X00RJBE1EIaEl8"
TAB_NAME = "MIX"

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly"
]

st.set_page_config(
    page_title="Technician Productivity",
    layout="wide",
)


# ==================================================
# รูปแบบ Dashboard
# ==================================================
st.markdown(
    """
    <style>
    .stApp {
        background: #f3f6f8;
        color: #18323a;
    }

    [data-testid="stHeader"] {
        background: rgba(243, 246, 248, 0.9);
    }

    .block-container {
        max-width: 1500px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

    h1 {
        color: #123b3b;
        font-weight: 750;
        letter-spacing: -0.5px;
    }

    h2, h3 {
        color: #174e4b;
        font-weight: 650;
    }

    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #dce6e5;
        border-radius: 14px;
        padding: 16px 18px;
        box-shadow: 0 3px 12px rgba(20, 55, 55, 0.06);
    }

    [data-testid="stMetricLabel"] {
        color: #607779;
    }

    [data-testid="stMetricValue"] {
        color: #08766e;
        font-weight: 750;
    }

    [data-testid="stPlotlyChart"],
    [data-testid="stDataFrame"] {
        background: #ffffff;
        border: 1px solid #dce6e5;
        border-radius: 14px;
        padding: 8px;
    }

    [data-baseweb="select"] > div {
        background: #ffffff;
        border-radius: 9px;
    }

    .stDownloadButton button {
        border-radius: 9px;
        border: 0;
        background: #08766e;
        color: #ffffff;
        font-weight: 600;
    }

    .stDownloadButton button:hover {
        background: #075e58;
        color: #ffffff;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==================================================
# โหลดข้อมูลจาก Google Sheets
# Cloud ใช้ Streamlit Secrets
# รันในเครื่องใช้ service_account.json
# ==================================================
@st.cache_data(ttl=300)
def load_data():
    secret_value = None

    # พยายามอ่าน Secrets จาก Streamlit Cloud
    try:
        secret_value = st.secrets["gcp"]["service_account_json"]
    except Exception:
        secret_value = None

    if secret_value is not None:
        if not str(secret_value).strip():
            raise ValueError(
                "ค่า gcp.service_account_json ว่าง "
                "กรุณาตรวจ App settings > Secrets"
            )

        try:
            if isinstance(secret_value, str):
                service_account_info = json.loads(secret_value.strip())
            else:
                service_account_info = dict(secret_value)
        except (json.JSONDecodeError, TypeError, ValueError) as error:
            raise ValueError(
                "ค่า gcp.service_account_json ไม่ใช่ JSON ที่ถูกต้อง "
                "กรุณาตรวจเนื้อหาใน App settings > Secrets"
            ) from error

        credentials = Credentials.from_service_account_info(
            service_account_info,
            scopes=SCOPES,
        )
    else:
        # ใช้ไฟล์นี้เฉพาะตอนทดสอบในเครื่อง
        credentials_file = Path("service_account.json")

        if not credentials_file.exists():
            raise FileNotFoundError(
                "ไม่พบ Streamlit Secrets หรือไฟล์ service_account.json "
                "สำหรับเชื่อมต่อ Google Sheets"
            )

        credentials = Credentials.from_service_account_file(
            str(credentials_file),
            scopes=SCOPES,
        )

    client = gspread.authorize(credentials)
    spreadsheet = client.open_by_key(SHEET_ID)
    worksheet = spreadsheet.worksheet(TAB_NAME)

    return pd.DataFrame(worksheet.get_all_records())


try:
    raw = load_data()
except Exception as error:
    st.error(f"อ่านข้อมูลจาก Google Sheets ไม่สำเร็จ: {error}")
    st.stop()

if raw.empty:
    st.warning("ไม่พบข้อมูลในแท็บ MIX")
    st.stop()


# ==================================================
# ค้นหาคอลัมน์จากชื่อหัวตาราง
# รองรับจุด ช่องว่าง และชื่อหัวตารางที่มีข้อความต่อท้าย
# ==================================================
def normalize_name(value):
    return "".join(
        character.lower()
        for character in str(value)
        if character.isalnum()
    )


def find_column(possible_names):
    normalized_headers = {
        normalize_name(column): column
        for column in raw.columns
    }

    # ค้นหาชื่อที่ตรงกันก่อน
    for name in possible_names:
        normalized_name = normalize_name(name)

        if normalized_name in normalized_headers:
            return normalized_headers[normalized_name]

    # จากนั้นค้นหาหัวตารางที่ขึ้นต้นด้วยชื่อที่ระบุ
    for name in possible_names:
        normalized_name = normalize_name(name)

        for header_normalized, original_header in normalized_headers.items():
            if header_normalized.startswith(normalized_name):
                return original_header

    return None


source_columns = {
    "order": find_column([
        "Service Order No.",
        "Service Order No",
        "Service Order N",
        "Service Order",
    ]),
    "status": find_column([
        "Status check",
        "Status",
    ]),
    "request": find_column([
        "Request Date",
    ]),
    "repair": find_column([
        "Repair Completed",
        "Repair Complete",
        "Repair Complet",
    ]),
    "engineer": find_column([
        "Engineer Name",
    ]),
    "branch": find_column([
        "Branch_Brand",
    ]),
    "product": find_column([
        "Product type",
    ]),
    "bu": find_column([
        "Group BU",
    ]),
    "service_type": find_column([
        "Service Type",
    ]),
    "warranty": find_column([
        "In Out Warranty",
    ]),
    "score": find_column([
        "Score Productive",
    ]),
}

required_columns = {
    "repair": "Repair Completed",
    "engineer": "Engineer Name",
    "score": "Score Productive",
}

missing_columns = [
    label
    for key, label in required_columns.items()
    if source_columns[key] is None
]

if missing_columns:
    st.error(
        "หา header ที่จำเป็นไม่พบ: "
        + ", ".join(missing_columns)
    )
    st.write("หัวตารางที่อ่านได้:", list(raw.columns))
    st.stop()


# สร้าง DataFrame มาตรฐานสำหรับ Dashboard
df = pd.DataFrame(index=raw.index)

for key, source_column in source_columns.items():
    if source_column is not None:
        df[key] = raw[source_column]
    else:
        df[key] = ""


# ==================================================
# แปลงวันที่และคะแนน
# ==================================================
def parse_date_column(series):
    cleaned = series.astype(str).str.strip()

    cleaned = cleaned.replace({
        "00/00/0000": "",
        "0": "",
        "nan": "",
        "NaT": "",
        "None": "",
    })

    return pd.to_datetime(
        cleaned,
        dayfirst=True,
        errors="coerce",
    )


df["request"] = parse_date_column(df["request"])
df["repair"] = parse_date_column(df["repair"])

df["score"] = pd.to_numeric(
    df["score"]
    .astype(str)
    .str.replace(",", "", regex=False)
    .str.strip(),
    errors="coerce",
).fillna(0)

# ถือว่าปิดงานเมื่อมีวันที่ Repair Completed
df["closed"] = df["repair"].notna()
df["pending"] = ~df["closed"]


# ==================================================
# ชื่อ Dashboard
# ==================================================
st.title("Technician Productivity")
st.caption("Dashboard สรุปผลงานช่างจาก Google Sheets")


# ==================================================
# ตัวกรองข้อมูล
# ==================================================
st.subheader("ตัวกรองข้อมูล")

filter_col1, filter_col2, filter_col3, filter_col4, filter_col5 = st.columns(5)

filter_settings = [
    (filter_col1, "branch", "ศูนย์บริการ"),
    (filter_col2, "bu", "Group BU"),
    (filter_col3, "product", "ประเภทสินค้า"),
    (filter_col4, "engineer", "Engineer"),
]

selected_filters = {}

for container, key, label in filter_settings:
    values = sorted(
        value
        for value in df[key].dropna().astype(str).unique()
        if value.strip() and value.lower() != "nan"
    )

    with container:
        selected_filters[key] = st.selectbox(
            label,
            ["ทั้งหมด"] + values,
            key=f"filter_{key}",
        )

# ตัวกรองเดือนจาก Repair Completed
repair_periods = sorted(
    df["repair"]
    .dropna()
    .dt.to_period("M")
    .astype(str)
    .unique(),
    reverse=True,
)

with filter_col5:
    selected_period = st.selectbox(
        "ช่วงเวลา (Repair Completed)",
        ["ทั้งหมด"] + repair_periods,
        key="filter_repair_period",
    )

filtered = df.copy()

for key, selected_value in selected_filters.items():
    if selected_value != "ทั้งหมด":
        filtered = filtered[
            filtered[key].astype(str) == selected_value
        ]

if selected_period != "ทั้งหมด":
    filtered = filtered[
        filtered["repair"].dt.to_period("M").astype(str)
        == selected_period
    ]


# ==================================================
# KPI
# ==================================================
total_jobs = len(filtered)
closed_jobs = int(filtered["closed"].sum())
pending_jobs = total_jobs - closed_jobs

close_rate = (
    closed_jobs / total_jobs * 100
    if total_jobs > 0
    else 0
)

metric1, metric2, metric3, metric4 = st.columns(4)

metric1.metric("งานทั้งหมด", f"{total_jobs:,}")
metric2.metric("งานปิดแล้ว", f"{closed_jobs:,}")
metric3.metric("งานค้าง", f"{pending_jobs:,}")
metric4.metric("% ปิดงาน", f"{close_rate:.1f}%")

if filtered.empty:
    st.info("ไม่พบข้อมูลตามตัวกรองที่เลือก")
    st.stop()


# ==================================================
# แนวโน้มงานรายเดือน
# ==================================================
st.subheader("แนวโน้มงานรายเดือน")

incoming_data = filtered[filtered["request"].notna()].copy()
incoming_data["เดือน"] = incoming_data["request"].dt.to_period("M").astype(str)

incoming_monthly = incoming_data.groupby("เดือน").size().to_dict()

completed_data = filtered[filtered["repair"].notna()].copy()
completed_data["เดือน"] = completed_data["repair"].dt.to_period("M").astype(str)

completed_monthly = completed_data.groupby("เดือน").size().to_dict()

all_months = sorted(
    set(incoming_monthly) | set(completed_monthly)
)

if all_months:
    monthly = pd.DataFrame({
        "เดือน": all_months,
        "งานรับเข้า": [
            incoming_monthly.get(month, 0)
            for month in all_months
        ],
        "งานปิด": [
            completed_monthly.get(month, 0)
            for month in all_months
        ],
    })

    monthly_chart = px.line(
        monthly,
        x="เดือน",
        y=["งานรับเข้า", "งานปิด"],
        markers=True,
        title="งานรับเข้าและงานปิดแยกตามเดือน",
        color_discrete_sequence=["#e07a12", "#08766e"],
    )

    monthly_chart.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        legend_title_text="",
    )

    st.plotly_chart(
        monthly_chart,
        use_container_width=True,
    )
else:
    st.info("ไม่มีข้อมูลวันที่สำหรับแสดงแนวโน้มรายเดือน")


# ==================================================
# กราฟสถานะและอายุงานค้าง
# ==================================================
left_column, right_column = st.columns(2)

with left_column:
    st.subheader("จำนวนงานแยกตาม Status check")

    status_counts = (
        filtered["status"]
        .fillna("")
        .astype(str)
        .replace("", "ไม่ระบุ")
        .value_counts()
        .rename_axis("สถานะ")
        .reset_index(name="จำนวนงาน")
    )

    if not status_counts.empty:
        status_chart = px.bar(
            status_counts,
            x="สถานะ",
            y="จำนวนงาน",
            color_discrete_sequence=["#08766e"],
        )

        status_chart.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="white",
        )

        st.plotly_chart(
            status_chart,
            use_container_width=True,
        )
    else:
        st.info("ไม่มีข้อมูลสถานะ")


with right_column:
    st.subheader("อายุงานค้าง")

    pending_data = filtered[
        filtered["pending"] & filtered["request"].notna()
    ].copy()

    if not pending_data.empty:
        today = pd.Timestamp.today().normalize()

        pending_data["อายุงาน (วัน)"] = (
            today - pending_data["request"]
        ).dt.days.clip(lower=0)

        pending_data["ช่วงอายุ"] = pd.cut(
            pending_data["อายุงาน (วัน)"],
            bins=[-1, 3, 7, 14, float("inf")],
            labels=[
                "0–3 วัน",
                "4–7 วัน",
                "8–14 วัน",
                "มากกว่า 14 วัน",
            ],
        )

        aging_counts = (
            pending_data["ช่วงอายุ"]
            .value_counts(sort=False)
            .rename_axis("ช่วงอายุ")
            .reset_index(name="จำนวนงาน")
        )

        aging_chart = px.bar(
            aging_counts,
            x="ช่วงอายุ",
            y="จำนวนงาน",
            color_discrete_sequence=["#d97706"],
        )

        aging_chart.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="white",
        )

        st.plotly_chart(
            aging_chart,
            use_container_width=True,
        )
    else:
        st.info("ไม่มีงานค้างที่มีวันที่รับงาน")


# ==================================================
# งานปิดแยกตาม Engineer
# ==================================================
st.subheader("งานปิดแยกตาม Engineer")

engineer_data = filtered[filtered["closed"]].copy()

engineer_data["engineer"] = (
    engineer_data["engineer"]
    .fillna("")
    .astype(str)
    .replace("", "ไม่ระบุชื่อช่าง")
)

engineer_summary = (
    engineer_data
    .groupby("engineer")
    .size()
    .reset_index(name="จำนวนงานปิด")
    .sort_values("จำนวนงานปิด", ascending=False)
    .head(20)
)

if not engineer_summary.empty:
    engineer_chart = px.bar(
        engineer_summary,
        x="จำนวนงานปิด",
        y="engineer",
        orientation="h",
        title="จำนวนงานปิดสูงสุด 20 อันดับ",
        color_discrete_sequence=["#08766e"],
    )

    engineer_chart.update_layout(
        yaxis={"categoryorder": "total ascending"},
        plot_bgcolor="white",
        paper_bgcolor="white",
    )

    st.plotly_chart(
        engineer_chart,
        use_container_width=True,
    )
else:
    st.info("ไม่พบงานที่มีวันที่ Repair Completed")


# ==================================================
# ตารางคะแนน Score Productive แยก Branch_Brand,
# Engineer และเดือนจาก Repair Completed
# ==================================================
st.subheader("Score Productive แยกตามสาขาและ Engineer รายเดือน")
st.caption(
    "แสดงผลรวม Score Productive แยกตาม Branch_Brand และ Engineer "
    "โดยใช้เดือนจากวันที่ Repair Completed"
)

score_data = filtered[filtered["repair"].notna()].copy()

if not score_data.empty:
    score_data["เดือน"] = (
        score_data["repair"]
        .dt.to_period("M")
        .astype(str)
    )

    score_data["Branch_Brand"] = (
        score_data["branch"]
        .fillna("")
        .astype(str)
        .replace("", "ไม่ระบุสาขา")
    )

    score_data["Engineer"] = (
        score_data["engineer"]
        .fillna("")
        .astype(str)
        .replace("", "ไม่ระบุชื่อช่าง")
    )

    score_table = score_data.pivot_table(
        index=["Branch_Brand", "Engineer"],
        columns="เดือน",
        values="score",
        aggfunc="sum",
        fill_value=0,
    )

    month_columns = sorted(score_table.columns.tolist())
    score_table = score_table[month_columns]
    score_table["รวมคะแนน"] = score_table.sum(axis=1)

    score_table = (
        score_table
        .sort_values("รวมคะแนน", ascending=False)
        .reset_index()
    )

    st.dataframe(
        score_table,
        use_container_width=True,
        hide_index=True,
    )

    score_csv = score_table.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        label="ดาวน์โหลดตาราง Score Productive CSV",
        data=score_csv,
        file_name="score_productive_by_branch_engineer_month.csv",
        mime="text/csv",
    )
else:
    st.info(
        "ไม่พบรายการที่มีวันที่ Repair Completed "
        "สำหรับสร้างตารางคะแนนรายเดือน"
    )


# ==================================================
# ตารางรายละเอียดงานและดาวน์โหลด CSV
# ==================================================
st.subheader("รายละเอียดงาน")

display = filtered.copy()

for key in ["request", "repair"]:
    display[key] = (
        display[key]
        .dt.strftime("%d/%m/%Y")
        .fillna("")
    )

display = display.rename(
    columns={
        "order": "Service Order No.",
        "status": "Status check",
        "request": "Request Date",
        "repair": "Repair Completed",
        "engineer": "Engineer Name",
        "branch": "Branch_Brand",
        "product": "Product type",
        "bu": "Group BU",
        "service_type": "Service Type",
        "warranty": "In Out Warranty",
        "score": "Score Productive",
    }
)

display_columns = [
    "Service Order No.",
    "Status check",
    "Request Date",
    "Repair Completed",
    "Engineer Name",
    "Branch_Brand",
    "Product type",
    "Group BU",
    "Service Type",
    "In Out Warranty",
    "Score Productive",
]

display_columns = [
    column
    for column in display_columns
    if column in display.columns
]

st.dataframe(
    display[display_columns],
    use_container_width=True,
    hide_index=True,
)

csv_data = display[display_columns].to_csv(
    index=False
).encode("utf-8-sig")

st.download_button(
    label="ดาวน์โหลดข้อมูล CSV",
    data=csv_data,
    file_name="mix_dashboard_data.csv",
    mime="text/csv",
)
