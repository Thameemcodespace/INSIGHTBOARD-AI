
from flask import Flask, request, render_template_string, send_file
import pandas as pd
import plotly.express as px
import plotly.io as pio
import io

app = Flask(__name__)

def demo_data():
    return pd.DataFrame({
        "Category": ["Electronics", "Clothing", "Food", "Books",
                     "Electronics", "Clothing", "Food", "Books"],
        "Month": ["Jan", "Jan", "Jan", "Jan",
                  "Feb", "Feb", "Feb", "Feb"],
        "Revenue": [85000, 52000, 68000, 30000,
                    98000, 61000, 74000, 38000],
        "Customers": [120, 90, 150, 60, 145, 110, 170, 75],
        "Profit": [18000, 12000, 14000, 8000,
                   23000, 15000, 17000, 10000]
    })

def analyze(df):
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    aliases = {
        "category": ["category", "product", "product_category", "segment"],
        "month": ["month", "date", "period"],
        "revenue": ["revenue", "sales", "amount", "total_sales"],
        "customers": ["customers", "customer_count", "users", "visitors"],
        "profit": ["profit", "net_profit", "earnings"]
    }

    for target, names in aliases.items():
        if target not in df.columns:
            for name in names:
                if name in df.columns:
                    df.rename(columns={name: target}, inplace=True)
                    break

    if "revenue" not in df.columns:
        raise ValueError("Dataset must contain a Revenue or Sales column.")

    if "category" not in df.columns:
        df["category"] = "All Data"

    if "month" not in df.columns:
        df["month"] = [f"Record {i+1}" for i in range(len(df))]

    if "customers" not in df.columns:
        df["customers"] = 0

    if "profit" not in df.columns:
        df["profit"] = 0

    for col in ["revenue", "customers", "profit"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    if df.empty:
        raise ValueError("The uploaded dataset is empty.")

    return df

HTML = """
<!DOCTYPE html>
<html>
<head>
<title>INSIGHTBOARD AI</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f4f6fb;color:#20243a;font-family:Arial}
header{background:#172554;color:white;padding:25px 6%}
header h1{margin:0;font-size:29px}
header p{color:#cbd5e1}
main{max-width:1200px;margin:28px auto;padding:0 18px}
.card{background:white;padding:22px;border-radius:13px;
box-shadow:0 3px 14px #0000000b;margin-bottom:20px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:15px}
.stat{background:#eef2ff;padding:18px;border-radius:10px}
.stat h2{color:#4338ca;margin:10px 0;font-size:25px}
button{background:#4f46e5;color:white;border:0;border-radius:7px;
padding:12px 20px;cursor:pointer;font-weight:bold}
input,select{padding:11px;border:1px solid #ddd;border-radius:7px;margin:5px}
.chart{width:100%;min-height:350px}
table{width:100%;border-collapse:collapse}
th,td{padding:12px;text-align:left;border-bottom:1px solid #eee}
th{background:#eef2ff}
.error{background:#fee2e2;color:#991b1b;padding:12px;border-radius:8px}
.insight{padding:12px;background:#f0fdfa;border-left:4px solid #0d9488;
margin:10px 0;border-radius:5px}
</style>
</head>
<body>
<header>
<h1>INSIGHTBOARD AI</h1>
<p>Interactive Business Intelligence & Analytics Dashboard</p>
</header>
<main>
<div class="card">
<h2>Upload Your Dataset</h2>
<p>Upload a CSV or Excel file to generate interactive business insights.</p>
<form action="/analyse" method="POST" enctype="multipart/form-data">
<input type="file" name="dataset" accept=".csv,.xlsx,.xls" required>
<button type="submit">Analyze Dataset</button>
</form>
<br>
<form action="/demo" method="POST">
<button type="submit">Explore Demo Dashboard</button>
</form>
</div>

{% if error %}<div class="error">{{ error }}</div>{% endif %}

{% if result %}
<div class="card">
<h2>Dashboard Filters</h2>
<label>Category:</label>
<select id="categoryFilter" onchange="filterDashboard()">
<option value="All">All Categories</option>
{% for c in categories %}<option value="{{ c }}">{{ c }}</option>{% endfor %}
</select>
</div>

<div class="stats">
<div class="stat"><p>Total Revenue</p><h2 id="revenue">₹{{ revenue }}</h2></div>
<div class="stat"><p>Total Profit</p><h2 id="profit">₹{{ profit }}</h2></div>
<div class="stat"><p>Total Customers</p><h2 id="customers">{{ customers }}</h2></div>
<div class="stat"><p>Total Records</p><h2 id="records">{{ records }}</h2></div>
</div>

<div class="card"><h2>Revenue Trend</h2><div id="trend" class="chart"></div></div>
<div class="card"><h2>Category Performance</h2><div id="categoryChart" class="chart"></div></div>
<div class="card"><h2>Profit Analysis</h2><div id="profitChart" class="chart"></div></div>

<div class="card">
<h2>Business Insights</h2>
<div id="insights"></div>
</div>

<div class="card">
<h2>Dataset Overview</h2>
<table>
<tr><th>Category</th><th>Revenue</th><th>Profit</th><th>Customers</th></tr>
{% for r in rows %}
<tr><td>{{ r.category }}</td><td>₹{{ r.revenue }}</td>
<td>₹{{ r.profit }}</td><td>{{ r.customers }}</td></tr>
{% endfor %}
</table>
<br>
<a href="/download"><button>Download Analysis CSV</button></a>
</div>

<script>
const data = {{ data|tojson }};

function filterDashboard(){
 const selected=document.getElementById('categoryFilter').value;
 const d=selected==='All'?data:data.filter(x=>x.category===selected);
 const sum=k=>d.reduce((a,x)=>a+Number(x[k]||0),0);
 const revenue=sum('revenue'), profit=sum('profit'), customers=sum('customers');
 document.getElementById('revenue').innerText='₹'+revenue.toLocaleString('en-IN');
 document.getElementById('profit').innerText='₹'+profit.toLocaleString('en-IN');
 document.getElementById('customers').innerText=customers.toLocaleString('en-IN');
 document.getElementById('records').innerText=d.length;

 const months=[...new Set(d.map(x=>x.month))];
 const monthRevenue=months.map(m=>d.filter(x=>x.month===m).reduce((a,x)=>a+Number(x.revenue),0));
 Plotly.react('trend',[{x:months,y:monthRevenue,type:'scatter',mode:'lines+markers'}],
 {margin:{t:20},yaxis:{title:'Revenue (₹)'},xaxis:{title:'Period'}},{responsive:true});

 const cats=[...new Set(d.map(x=>x.category))];
 const catRevenue=cats.map(c=>d.filter(x=>x.category===c).reduce((a,x)=>a+Number(x.revenue),0));
 Plotly.react('categoryChart',[{x:cats,y:catRevenue,type:'bar'}],
 {margin:{t:20},yaxis:{title:'Revenue (₹)'}},{responsive:true});

 const catProfit=cats.map(c=>d.filter(x=>x.category===c).reduce((a,x)=>a+Number(x.profit),0));
 Plotly.react('profitChart',[{labels:cats,values:catProfit,type:'pie',hole:.45}],
 {margin:{t:20}},{responsive:true});

 const best=d.reduce((a,b)=>Number(a.revenue)>Number(b.revenue)?a:b);
 const avg=d.length?revenue/d.length:0;
 document.getElementById('insights').innerHTML=
 '<div class="insight">Total revenue is ₹'+revenue.toLocaleString('en-IN')+'.</div>'+
 '<div class="insight">Highest-revenue record: '+best.category+' (₹'+Number(best.revenue).toLocaleString('en-IN')+').</div>'+
 '<div class="insight">Average revenue per record: ₹'+avg.toLocaleString('en-IN',{maximumFractionDigits:2})+'.</div>'+
 '<div class="insight">Total profit: ₹'+profit.toLocaleString('en-IN')+'.</div>';
}
filterDashboard();
</script>
{% endif %}
</main>
</body>
</html>
"""

last_data = None

def show_dashboard(df=None,error=None):
    global last_data
    if df is None:
        return render_template_string(HTML,result=False,error=error)

    last_data=df.copy()
    rows=df.groupby("category",as_index=False).agg({
        "revenue":"sum","profit":"sum","customers":"sum"
    })

    return render_template_string(
        HTML,result=True,error=error,
        revenue=f'{df.revenue.sum():,.0f}',
        profit=f'{df.profit.sum():,.0f}',
        customers=f'{df.customers.sum():,.0f}',
        records=len(df),
        categories=sorted(df.category.astype(str).unique().tolist()),
        rows=rows.to_dict(orient="records"),
        data=df.to_dict(orient="records")
    )

@app.route("/")
def home():
    return show_dashboard()

@app.route("/demo",methods=["POST"])
def demo():
    return show_dashboard(analyze(demo_data()))

@app.route("/analyse",methods=["POST"])
def upload():
    file=request.files.get("dataset")
    if not file or not file.filename:
        return show_dashboard(error="Please choose a dataset.")
    try:
        content=file.read()
        if file.filename.lower().endswith(".csv"):
            df=pd.read_csv(io.BytesIO(content))
        elif file.filename.lower().endswith((".xlsx",".xls")):
            df=pd.read_excel(io.BytesIO(content))
        else:
            return show_dashboard(error="Upload a CSV or Excel file.")
        return show_dashboard(analyze(df))
    except Exception as e:
        return show_dashboard(error=str(e))

@app.route("/download")
def download():
    global last_data
    if last_data is None:
        return "Please analyze a dataset first."
    output=io.BytesIO()
    last_data.to_csv(output,index=False)
    output.seek(0)
    return send_file(output,as_attachment=True,
                     download_name="dashboard_analysis.csv",
                     mimetype="text/csv")

if __name__=="__main__":
    app.run(debug=True)
