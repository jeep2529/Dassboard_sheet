import json

import gspread
import pandas as pd
import plotly.express as px
import streamlit as st
from google.oauth2.service_account import Credentials


# =========================================================
# ตั้งค่า Google Sheets
# =========================================================
SHEET_ID = "1m6Hcf40Pf92N80synyDSyQH5U3Ew5X00RJBE1EIaEl8"
TAB_NAME = "MIX"

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly"
]

st.set_page_config(
    page_title="Technician Productivity",
    layout="wide",
)


# =========================================================
# รูปแบบหน้า Dashboard
# =========================================================
st.markdown(
    """
    <style>
    /* พื้นหลังและความกว้างหน้า */
    .stApp {
        background: linear-gradient(135deg, #f4faf9 0%, #eef4f7 100%);
        color: #183b3b;
    }

    .block-container {
        max-width: 1500px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    /* หัวข้อ */
    h1 {
        color: #123f3d;
        font-weight: 800;
        letter-spacing: -0.5px;
    }

    h2, h3 {
        color: #17645e;
        font-weight: 700;
    }

    /* การ์ดตัวเลขสรุป */
    [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #d7e9e5;
        border-radius: 18px;
        padding: 20px 22px;
        box-shadow: 0 6px 18px rgba(19, 72, 67, 0.08);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }

    [data-testid="stMetric"]:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 24px rgba(19, 72, 67, 0.13);
    }

    [data-testid="stMetricLabel"] {
        color: #526b69;
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        color: #087c72;
        font-weight: 800;
    }

    /* ตัวกรองและช่องเลือก */
    [data-testid="stSelectbox"] > div > div {
        background: #ffffff;
        border-radius: 10px;
        border-color: #d5e4e1;
    }

    /* กราฟและตาราง */
    [data-testid="stPlotlyChart"],
    [data-testid="stDataFrame"] {
        background: #ffffff;
        border: 1px solid #e0eae8;
        border-radius: 16px;
        padding: 8px;
        box-shadow: 0 4px 14px rgba(19, 72, 67, 0.05);
    }

    /* ปุ่ม */
    .stButton > button,
    .stDownloadButton > button {
        background: #087c72;
        color: #ffffff;
        border: 0;
        border-radius: 10px;
        padding: 0.55rem 1rem;
        font-weight: 650;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        background: #06665f;
        color: #ffffff;
        border: 0;
    }

    /* เส้นแบ่ง */
    hr {
        border-color: #dce9e6;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# เชื่อมต่อ Google Sheets และอ่านข้อมูล
# =========================================================
@st.cache_data(ttl=300)
def load_sheet_data():
    # อ่าน Service Account JSON จาก Streamlit Secrets
    try:
        secret_value = st.secrets["gcp"]["service_account_json"]
    except Exception as error:
        raise ValueError(
            "ไม่พบ gcp.service_account_json ใน App settings > Secrets"
        ) from error

    try:
        if isinstance(secret_value, str):
            service_account_info = json.loads(secret_value.strip())
        else:
            service_account_info = dict(secret_value)
    except Exception as error:
        raise ValueError(
            "ค่า gcp.service_account_json ไม่ใช่ JSON ที่ถูกต้อง"
        ) from error

    credentials = Credentials.from_service_account_info(
        service_account_info,
        scopes=SCOPES,
    )

    client = gspread.authorize(credentials)
    spreadsheet = client.open_by_key(SHEET_ID)
    worksheet = spreadsheet.worksheet(TAB_NAME)

    # อ่านทั้งชีตเป็นตารางดิบ ไม่ใช้ get_all_records()
    values = worksheet.get_all_values()

    return values, worksheet.title


try:
    values, actual_tab_name = load_sheet_data()
except Exception as error:
    st.error(f"อ่านข้อมูลจาก Google Sheets ไม่สำเร็จ: {error}")
    st.stop()


st.title("Technician Productivity")
st.caption("Dashboard สรุปข้อมูลจาก Google Sheets")


# =========================================================
# ตรวจว่ามีข้อมูลหรือไม่ พร้อมแสดงข้อมูลวินิจฉัย
# =========================================================
if not values:
    st.warning(f"อ่านแท็บ `{actual_tab_name}` ได้ แต่ไม่พบค่าในเซลล์")
    st.write(
        "ตรวจว่าแถวแรกและข้อมูลอยู่ในแท็บนี้จริง "
        "และข้อมูลไม่ได้อยู่ในช่วงที่ถูกซ่อนหรืออยู่ในแท็บอื่น"
    )
    st.stop()

if len(values) < 2:
    st.warning(
        f"อ่านได้ {len(values)} แถว แต่ยังไม่มีแถวข้อมูลใต้แถวหัวตาราง"
    )
    st.write("ข้อมูลแถวแรกที่อ่านได้:")
    st.code(str(values[0]))
    st.stop()


# แถวแรกใช้เป็นชื่อคอลัมน์
raw_headers = [str(value).strip() for value in values[0]]
data_rows = values[1:]


# เติมชื่อให้คอลัมน์ที่หัวตารางว่าง และแก้ชื่อซ้ำ
headers = []
seen_headers = {}

for index, header in enumerate(raw_headers):
    if not header:
        header = f"คอลัมน์_{index + 1}"

    count = seen_headers.get(header, 0)
    seen_headers[header] = count + 1

    if count > 0:
        header = f"{header}_{count + 1}"

    headers.append(header)


# ตัดแถวว่าง และทำให้ทุกแถวมีจำนวนช่องเท่ากับหัวตาราง
normalized_rows = []

for row in data_rows:
    row = list(row)

    if not any(str(cell).strip() for cell in row):
        continue

    if len(row) < len(headers):
        row.extend([""] * (len(headers) - len(row)))
    elif len(row) > len(headers):
        row = row[:len(headers)]

    normalized_rows.append(row)


raw = pd.DataFrame(normalized_rows, columns=headers)

if raw.empty:
    st.warning(
        f"พบหัวตาราง {len(headers)} คอลัมน์ แต่ไม่พบแถวข้อมูล "
        "หลังจากแถวหัวตาราง"
    )
    st.write("หัวตารางที่อ่านได้:")
    st.code(str(headers))
    st.stop()


# แสดงจำนวนแถวและคอลัมน์ที่อ่านได้
st.caption(
    f"อ่านแท็บ `{actual_tab_name}` ได้ "
    f"{len(raw):,} แถวข้อมูล และ {len(raw.columns):,} คอลัมน์"
)


# =========================================================
# ค้นหาคอลัมน์โดยไม่สนตัวพิมพ์ ช่องว่าง และเครื่องหมาย
# =========================================================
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

    # หาชื่อที่ตรงกันก่อน
    for possible_name in possible_names:
        key = normalize_name(possible_name)
        if key in normalized_headers:
            return normalized_headers[key]

    # ถ้าไม่ตรง ให้ลองหาหัวตารางที่ขึ้นต้นด้วยชื่อนั้น
    for possible_name in possible_names:
        key = normalize_name(possible_name)

        for normalized_header, original_header in normalized_headers.items():
            if normalized_header.startswith(key):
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
        "Repair Com",
    ]),
    "engineer": find_column([
        "Engineer Name",
        "Engineer",
    ]),
    "branch": find_column([
        "Branch_Brand",
        "Branch Brand",
        "Branch",
    ]),
    "product": find_column([
        "Product type",
        "Product Type",
    ]),
    "bu": find_column([
        "Group BU",
    ]),
    "service_type": find_column([
        "Service Type",
    ]),
    "warranty": find_column([
        "In Out Warranty",
        "In Out Warra",
    ]),
    "score": find_column([
        "Score Productive",
        "Score Prod",
    ]),
}


# สร้างตารางมาตรฐาน ถ้าหาคอลัมน์ใดไม่เจอให้ใส่ค่าว่าง
df = pd.DataFrame(index=raw.index)

for standard_name, original_name in source_columns.items():
    if original_name is not None:
        df[standard_name] = raw[original_name]
    else:
        df[standard_name] = ""


# =========================================================
# แปลงวันที่และคะแนน
# =========================================================
def parse_date_column(series):
    cleaned = series.astype(str).str.strip()

    cleaned = cleaned.replace({
        "": "",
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

df["closed"] = df["repair"].notna()
df["pending"] = ~df["closed"]


# =========================================================
# ตัวกรอง
# =========================================================
st.subheader("ตัวกรองข้อมูล")

col1, col2, col3, col4, col5 = st.columns(5)

filter_definitions = [
    (col1, "branch", "ศูนย์บริการ"),
    (col2, "bu", "Group BU"),
    (col3, "product", "ประเภทสินค้า"),
    (col4, "engineer", "Engineer"),
]

selected_filters = {}

for container, key, label in filter_definitions:
    options = sorted({
        str(value).strip()
        for value in df[key].dropna()
        if str(value).strip() and str(value).lower() != "nan"
    })

    with container:
        selected_filters[key] = st.selectbox(
            label,
            ["ทั้งหมด"] + options,
            key=f"filter_{key}",
        )


repair_months = sorted(
    df["repair"]
    .dropna()
    .dt.to_period("M")
    .astype(str)
    .unique(),
    reverse=True,
)

with col5:
    selected_month = st.selectbox(
        "เดือนที่ปิดงาน",
        ["ทั้งหมด"] + repair_months,
        key="filter_month",
    )


filtered = df.copy()

for key, selected_value in selected_filters.items():
    if selected_value != "ทั้งหมด":
        filtered = filtered[
            filtered[key].astype(str).str.strip() == selected_value
        ]

if selected_month != "ทั้งหมด":
    filtered = filtered[
        filtered["repair"].dt.to_period("M").astype(str) == selected_month
    ]


# =========================================================
# KPI
# =========================================================
total_jobs = len(filtered)
closed_jobs = int(filtered["closed"].sum())
pending_jobs = total_jobs - closed_jobs
close_rate = (closed_jobs / total_jobs * 100) if total_jobs else 0

kpi1, kpi2, kpi3, kpi4 = st.columns(4)

kpi1.metric("งานทั้งหมด", f"{total_jobs:,}")
kpi2.metric("งานปิดแล้ว", f"{closed_jobs:,}")
kpi3.metric("งานค้าง", f"{pending_jobs:,}")
kpi4.metric("% ปิดงาน", f"{close_rate:.1f}%")

if filtered.empty:
    st.info("ไม่พบข้อมูลตามตัวกรองที่เลือก")
    st.stop()


# =========================================================
# แนวโน้มงานรับเข้าและงานปิดรายเดือน
# =========================================================
st.subheader("แนวโน้มงานรายเดือน")

incoming = filtered[filtered["request"].notna()].copy()
incoming["เดือน"] = incoming["request"].dt.to_period("M").astype(str)

completed = filtered[filtered["repair"].notna()].copy()
completed["เดือน"] = completed["repair"].dt.to_period("M").astype(str)

incoming_counts = incoming.groupby("เดือน").size().to_dict()
completed_counts = completed.groupby("เดือน").size().to_dict()

months = sorted(set(incoming_counts) | set(completed_counts))

if months:
    monthly = pd.DataFrame({
        "เดือน": months,
        "งานรับเข้า": [incoming_counts.get(month, 0) for month in months],
        "งานปิด": [completed_counts.get(month, 0) for month in months],
    })

    chart = px.line(
        monthly,
        x="เดือน",
        y=["งานรับเข้า", "งานปิด"],
        markers=True,
        color_discrete_sequence=["#e07a12", "#08766e"],
    )

    chart.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        legend_title_text="",
    )

    st.plotly_chart(chart, use_container_width=True)
else:
    st.info("ไม่มีวันที่ที่อ่านได้สำหรับสร้างกราฟรายเดือน")


# =========================================================
# กราฟสถานะและอายุงานค้าง
# =========================================================
left, right = st.columns(2)

with left:
    st.subheader("จำนวนงานแยกตามสถานะ")

    status_counts = (
        filtered["status"]
        .fillna("")
        .astype(str)
        .str.strip()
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
        st.plotly_chart(status_chart, use_container_width=True)
    else:
        st.info("ไม่มีข้อมูลสถานะ")


with right:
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
        st.plotly_chart(aging_chart, use_container_width=True)
    else:
        st.info("ไม่มีงานค้างที่มีวันที่รับงาน")


# =========================================================
# งานปิดแยกตาม Engineer
# =========================================================
st.subheader("งานปิดแยกตาม Engineer")

engineer_data = filtered[filtered["closed"]].copy()

engineer_data["engineer"] = (
    engineer_data["engineer"]
    .fillna("")
    .astype(str)
    .str.strip()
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
        color_discrete_sequence=["#08766e"],
    )
    engineer_chart.update_layout(
        yaxis={"categoryorder": "total ascending"},
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    st.plotly_chart(engineer_chart, use_container_width=True)
else:
    st.info("ไม่พบงานที่มีวันที่ Repair Completed")


# =========================================================
# Score Productive แยกตามสาขาและ Engineer รายเดือน
# =========================================================
st.subheader("Score Productive แยกตามสาขาและ Engineer รายเดือน")

score_data = filtered[filtered["repair"].notna()].copy()

if not score_data.empty:
    score_data["เดือน"] = score_data["repair"].dt.to_period("M").astype(str)

    score_data["Branch_Brand"] = (
        score_data["branch"]
        .fillna("")
        .astype(str)
        .str.strip()
        .replace("", "ไม่ระบุสาขา")
    )

    score_data["Engineer"] = (
        score_data["engineer"]
        .fillna("")
        .astype(str)
        .str.strip()
        .replace("", "ไม่ระบุชื่อช่าง")
    )

    score_table = score_data.pivot_table(
        index=["Branch_Brand", "Engineer"],
        columns="เดือน",
        values="score",
        aggfunc="sum",
        fill_value=0,
    )

    score_table = score_table.reindex(
        sorted(score_table.columns),
        axis=1,
    )

    score_table["รวมคะแนน"] = score_table.sum(axis=1)
    score_table = score_table.reset_index()

    st.dataframe(
        score_table,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        label="ดาวน์โหลดตารางคะแนน CSV",
        data=score_table.to_csv(index=False).encode("utf-8-sig"),
        file_name="score_productive_by_month.csv",
        mime="text/csv",
    )
else:
    st.info("ไม่พบข้อมูลที่มีวันที่ Repair Completed")


# =========================================================
# ตารางรายละเอียดและดาวน์โหลด
# =========================================================
st.subheader("รายละเอียดงาน")

display = filtered.copy()

for date_column in ["request", "repair"]:
    display[date_column] = (
        display[date_column]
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
    column for column in display_columns
    if column in display.columns
]

st.dataframe(
    display[display_columns],
    use_container_width=True,
    hide_index=True,
)

st.download_button(
    label="ดาวน์โหลดข้อมูล CSV",
    data=display[display_columns].to_csv(index=False).encode("utf-8-sig"),
    file_name="mix_dashboard_data.csv",
    mime="text/csv",
)


# =========================================================
# ข้อมูลวินิจฉัย เผื่อหัวตารางไม่ตรงกับที่โค้ดคาดไว้
# =========================================================
with st.expander("ตรวจสอบข้อมูลที่อ่านได้"):
    st.write("ชื่อแท็บ:", actual_tab_name)
    st.write("จำนวนแถวข้อมูล:", len(raw))
    st.write("หัวตารางที่อ่านได้:")
    st.code(str(list(raw.columns)))

    st.write("ตัวอย่างข้อมูล 3 แถวแรก:")
    st.dataframe(
        raw.head(3),
        use_container_width=True,
        hide_index=True,
    )
