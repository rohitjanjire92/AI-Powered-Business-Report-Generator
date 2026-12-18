# AI-Powered Automated Business Report Generator

**Prepared by:** Rohit Santosh Janjire  


## Features
- Professional Streamlit dashboard with KPI cards (Revenue, Profit, Orders, Profit Margin)
- Interactive date, region and sales-channel filters
- Monthly sales trend, revenue by product, profit by region and sales-channel charts
- Business insights calculated from the filtered dataset
- Optional AI-written insights through Groq
- CSV / Excel upload and included 50,000-row sample sales dataset
- Download business report as Word and PDF

## Project files
- `app.py` — complete dashboard application
- `big_sales_data.csv` — 50,000-row synthetic sales dataset
- `Project_Report.pdf` — project documentation
- `requirements.txt` — Python dependencies
- `.env.example` — example API configuration

## Setup (Windows)
1. Install Python 3.10 or newer.
2. Extract the ZIP and open the folder in VS Code.
3. Open Terminal in this folder.
4. Create a virtual environment: `python -m venv venv`
5. Activate it: `venv\Scripts\activate`
6. Install libraries: `pip install -r requirements.txt`
7. Optional AI setup: copy `.env.example` to `.env` and add your Groq API key.
8. Run the app: `streamlit run app.py`

The dashboard and calculated insights work without a Groq API key. Only AI-written insights require the key.

## Dataset
The sample contains 50,000 synthetic sales orders from 2025 with Order_ID, Order_Date, Month, Region, Product, Channel, Units_Sold, Revenue, Expenses and Profit. Values are for academic demonstration and are not real company data.

## Privacy and limitations
AI-generated insights require sending the selected summary/context to the configured Groq service. Review AI-generated content before using it for business decisions. PDF text extraction is available in the project code's supporting workflow; the dashboard's primary tabular analysis accepts CSV and Excel.
