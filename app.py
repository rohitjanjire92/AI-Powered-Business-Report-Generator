import os
import io
from datetime import datetime

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

load_dotenv()
st.set_page_config(page_title="AI Business Report Generator", page_icon="📊", layout="wide")

# ----------------------------- Styling ---------------------------------------
st.markdown("""
<style>
.main {background-color:#f5f7fb;}
.block-container {padding-top:1.5rem; padding-bottom:2rem;}
[data-testid="stMetric"] {background:#ffffff; border:1px solid #e8edf5;
  padding:16px 18px; border-radius:14px; box-shadow:0 2px 8px rgba(25,45,80,.05);}
[data-testid="stMetricLabel"] {color:#52627a;}
h1,h2,h3 {color:#183153;}
</style>
""", unsafe_allow_html=True)

st.title("📊 AI-Powered Automated Business Report Generator")
st.caption("Professional sales analytics dashboard • Python + Streamlit + Pandas + Plotly + AI")

REPORT_TYPES = ["Executive Summary", "Sales Report", "Financial Report", "Market Research Report"]
DEFAULT_SECTIONS = ["Overview", "Key Metrics", "Product Performance", "Regional Performance",
                    "Sales Channel Analysis", "Business Insights", "Recommendations"]

@st.cache_data
def load_sample():
    return pd.read_csv("big_sales_data.csv", parse_dates=["Order_Date"])

def read_uploaded_file(uploaded):
    name = uploaded.name.lower()
    if name.endswith(".csv"):
        return pd.read_csv(uploaded)
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded)
    raise ValueError("Dashboard analysis supports CSV and Excel files. PDF/TXT can be used as document context.")

def normalize_data(df):
    df = df.copy()
    for col in ["Revenue", "Expenses", "Profit", "Units_Sold"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "Order_Date" in df.columns:
        df["Order_Date"] = pd.to_datetime(df["Order_Date"], errors="coerce")
        if "Month" not in df.columns:
            df["Month"] = df["Order_Date"].dt.strftime("%B")
    return df

def summarize_table(data):
    numeric = data.select_dtypes(include="number")
    categorical = data.select_dtypes(exclude="number")
    grouped = {}
    for col in categorical.columns[:4]:
        if len(numeric.columns):
            grouped[col] = data.groupby(col, dropna=False)[numeric.columns[:4]].sum().round(2).head(20).to_dict()
    return {
        "rows": int(len(data)),
        "columns": list(data.columns),
        "missing_values": data.isna().sum().to_dict(),
        "numeric_summary": numeric.describe().round(2).to_dict(),
        "grouped_totals": grouped
    }

def groq_generate(prompt):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None, "Groq API key is not configured. Add GROQ_API_KEY in your .env file."
    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            messages=[
                {"role":"system","content":"You are a careful business analyst. Use only supplied facts and never invent numerical values."},
                {"role":"user","content":prompt}
            ],
            temperature=0.2
        )
        return response.choices[0].message.content, None
    except Exception as exc:
        return None, f"AI generation error: {exc}"

def build_docx(title, content):
    doc = Document()
    doc.add_heading(title, 0)
    doc.add_paragraph(f"Generated on {datetime.now().strftime('%d %B %Y, %I:%M %p')}")
    for line in content.splitlines():
        line=line.strip()
        if not line: continue
        if line.startswith("#"):
            doc.add_heading(line.lstrip("# ").strip(), level=min(line.count("#"),3) or 1)
        else:
            doc.add_paragraph(line)
    buf=io.BytesIO()
    doc.save(buf); buf.seek(0)
    return buf

def build_pdf(title, content):
    buf=io.BytesIO()
    styles=getSampleStyleSheet()
    story=[Paragraph(title,styles["Title"]),Spacer(1,14)]
    for line in content.splitlines():
        line=line.strip()
        if not line: story.append(Spacer(1,6)); continue
        safe=line.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        if line.startswith("#"):
            story.append(Paragraph(safe.lstrip("# "),styles["Heading2"]))
        else:
            story.append(Paragraph(safe,styles["BodyText"]))
            story.append(Spacer(1,5))
    SimpleDocTemplate(buf,pagesize=A4).build(story)
    buf.seek(0)
    return buf

def money(x):
    return f"₹{x/10000000:,.2f} Cr"

# ----------------------------- Sidebar ---------------------------------------
with st.sidebar:
    st.header("⚙️ Report Controls")
    source_choice = st.radio("Data source", ["Included sample dataset", "Upload your own file"])
    uploaded = None
    if source_choice == "Upload your own file":
        uploaded = st.file_uploader("Upload CSV or Excel", type=["csv","xlsx","xls"])
    st.divider()
    report_type = st.selectbox("Report category", REPORT_TYPES)
    report_title = st.text_input("Report title", "Business Performance Report")
    sections = st.multiselect("Report sections", DEFAULT_SECTIONS, default=DEFAULT_SECTIONS)
    instructions = st.text_area("Additional instructions", placeholder="Example: Focus on profit trends and regional performance.")
    st.caption("AI report writing requires a Groq API key in the .env file.")

# ----------------------------- Load data -------------------------------------
df = None
if source_choice == "Included sample dataset":
    try:
        df = load_sample()
    except Exception as exc:
        st.error(f"Sample CSV could not be loaded: {exc}")
elif uploaded is not None:
    try:
        df = read_uploaded_file(uploaded)
    except Exception as exc:
        st.error(str(exc))

if df is None:
    st.info("Choose the included sample dataset or upload a CSV/Excel file to open the dashboard.")
    st.stop()

df = normalize_data(df)
required = ["Revenue", "Profit", "Expenses"]
missing_required = [c for c in required if c not in df.columns]
if missing_required:
    st.error("This dashboard needs these columns: " + ", ".join(missing_required))
    st.stop()

# ----------------------------- Filters ---------------------------------------
st.subheader("🔎 Dashboard Filters")
f1, f2, f3 = st.columns(3)
filtered = df.copy()

if "Order_Date" in filtered.columns and filtered["Order_Date"].notna().any():
    min_date = filtered["Order_Date"].min().date()
    max_date = filtered["Order_Date"].max().date()
    selected_dates = f1.date_input("Date range", value=(min_date,max_date), min_value=min_date, max_value=max_date)
    if isinstance(selected_dates, tuple) and len(selected_dates)==2:
        filtered = filtered[filtered["Order_Date"].dt.date.between(selected_dates[0],selected_dates[1])]
else:
    f1.caption("Date filter unavailable")

if "Region" in filtered.columns:
    regions = sorted(filtered["Region"].dropna().astype(str).unique().tolist())
    chosen_regions = f2.multiselect("Region", regions, default=regions)
    filtered = filtered[filtered["Region"].astype(str).isin(chosen_regions)]
else:
    f2.caption("Region filter unavailable")

if "Channel" in filtered.columns:
    channels = sorted(filtered["Channel"].dropna().astype(str).unique().tolist())
    chosen_channels = f3.multiselect("Sales channel", channels, default=channels)
    filtered = filtered[filtered["Channel"].astype(str).isin(chosen_channels)]
else:
    f3.caption("Channel filter unavailable")

if filtered.empty:
    st.warning("No records match the selected filters. Change the filters to view results.")
    st.stop()

# ----------------------------- KPI Cards -------------------------------------
st.divider()
st.subheader("📌 Business Overview")
revenue = float(filtered["Revenue"].sum())
profit = float(filtered["Profit"].sum())
expenses = float(filtered["Expenses"].sum())
orders = len(filtered)
margin = (profit/revenue*100) if revenue else 0
k1,k2,k3,k4 = st.columns(4)
k1.metric("Total Revenue", money(revenue))
k2.metric("Total Profit", money(profit))
k3.metric("Total Orders", f"{orders:,}")
k4.metric("Profit Margin", f"{margin:.2f}%")
st.caption(f"Expenses in selected period: {money(expenses)}")

# ----------------------------- Charts ----------------------------------------
st.divider()
st.subheader("📈 Sales & Performance Analytics")
left,right = st.columns(2)

with left:
    if "Order_Date" in filtered.columns and filtered["Order_Date"].notna().any():
        monthly = filtered.dropna(subset=["Order_Date"]).copy()
        monthly["Month_Start"] = monthly["Order_Date"].dt.to_period("M").dt.to_timestamp()
        trend = monthly.groupby("Month_Start",as_index=False)["Revenue"].sum()
        fig=px.line(trend,x="Month_Start",y="Revenue",markers=True,title="Monthly Sales Trend",
                    labels={"Month_Start":"Month","Revenue":"Revenue (₹)"})
        fig.update_layout(plot_bgcolor="white",paper_bgcolor="white")
        st.plotly_chart(fig,use_container_width=True)
    else:
        st.info("Monthly trend requires an Order_Date column.")

with right:
    if "Product" in filtered.columns:
        prod=filtered.groupby("Product",as_index=False)["Revenue"].sum().sort_values("Revenue",ascending=False)
        fig=px.bar(prod,x="Product",y="Revenue",title="Revenue by Product",color="Revenue",
                   labels={"Revenue":"Revenue (₹)"})
        fig.update_layout(plot_bgcolor="white",paper_bgcolor="white")
        st.plotly_chart(fig,use_container_width=True)
    else:
        st.info("Product chart requires a Product column.")

left2,right2=st.columns(2)
with left2:
    if "Region" in filtered.columns:
        reg=filtered.groupby("Region",as_index=False)["Profit"].sum().sort_values("Profit",ascending=False)
        fig=px.bar(reg,x="Region",y="Profit",title="Profit by Region",color="Profit",
                   labels={"Profit":"Profit (₹)"})
        fig.update_layout(plot_bgcolor="white",paper_bgcolor="white")
        st.plotly_chart(fig,use_container_width=True)
    else:
        st.info("Region chart requires a Region column.")
with right2:
    if "Channel" in filtered.columns:
        ch=filtered.groupby("Channel",as_index=False)["Revenue"].sum()
        fig=px.pie(ch,names="Channel",values="Revenue",hole=.48,title="Sales by Channel")
        fig.update_layout(paper_bgcolor="white")
        st.plotly_chart(fig,use_container_width=True)
    else:
        st.info("Channel chart requires a Channel column.")

# ----------------------------- Insights --------------------------------------
st.divider()
st.subheader("💡 Business Insights")
insights=[]
if "Product" in filtered.columns:
    p=filtered.groupby("Product")["Revenue"].sum().sort_values(ascending=False)
    insights.append(f"Top revenue product: {p.index[0]} ({money(float(p.iloc[0]))}).")
if "Region" in filtered.columns:
    r=filtered.groupby("Region")["Profit"].sum().sort_values(ascending=False)
    insights.append(f"Highest-profit region: {r.index[0]} ({money(float(r.iloc[0]))}).")
if "Channel" in filtered.columns:
    c=filtered.groupby("Channel")["Revenue"].sum().sort_values(ascending=False)
    insights.append(f"Leading sales channel by revenue: {c.index[0]} ({money(float(c.iloc[0]))}).")
insights.append(f"Overall profit margin for the selected data is {margin:.2f}%.")
for item in insights:
    st.markdown("• "+item)

with st.expander("Generate AI-written business insights"):
    if st.button("✨ Generate AI Insights"):
        prompt = f"""Analyze this filtered business data. Use only the metrics below and do not invent facts.
Revenue: ₹{revenue:.2f}; Expenses: ₹{expenses:.2f}; Profit: ₹{profit:.2f}; Orders: {orders}; Profit margin: {margin:.2f}%.
Calculated observations: {insights}
Dataset summary: {str(summarize_table(filtered))[:9000]}
Provide a concise executive summary, key findings, risks/limitations, and practical recommendations."""
        with st.spinner("Generating AI insights..."):
            ai_text, ai_error = groq_generate(prompt)
        if ai_error:
            st.warning(ai_error)
        else:
            st.session_state["ai_insights"] = ai_text
    if "ai_insights" in st.session_state:
        st.markdown(st.session_state["ai_insights"])

# ----------------------------- Data table ------------------------------------
st.divider()
with st.expander("📄 View filtered data and calculated summary"):
    st.dataframe(filtered.head(100),use_container_width=True)
    st.json(summarize_table(filtered))

# ----------------------------- Download report ------------------------------
report_lines = [
    f"# {report_title}",
    f"Generated: {datetime.now().strftime('%d %B %Y, %I:%M %p')}",
    f"Report category: {report_type}",
    "## Overview",
    f"Orders: {orders:,}",
    f"Revenue: ₹{revenue:,.2f}",
    f"Expenses: ₹{expenses:,.2f}",
    f"Profit: ₹{profit:,.2f}",
    f"Profit margin: {margin:.2f}%",
    "## Key Insights",
    *insights
]
if "ai_insights" in st.session_state:
    report_lines += ["## AI Business Insights", st.session_state["ai_insights"]]
report_text = "\n\n".join(report_lines)

st.divider()
st.subheader("⬇️ Download Business Report")
d1,d2=st.columns(2)
with d1:
    st.download_button("Download Word Report",data=build_docx(report_title,report_text),
        file_name="Business_Report_Rohit_Janjire.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        use_container_width=True)
with d2:
    st.download_button("Download PDF Report",data=build_pdf(report_title,report_text),
        file_name="Business_Report_Rohit_Janjire.pdf",
        mime="application/pdf",use_container_width=True)

st.caption("Academic project by Rohit Santosh Janjire • | Review AI-generated content before business use.")
