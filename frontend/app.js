const API = "http://127.0.0.1:8000";
let stockData = null;
let expiryData = null;
let transferData = null;
let procurementData = null;
let riskChart = null;

const money = n => "₹" + Number(n || 0).toLocaleString("en-IN", {maximumFractionDigits:0});
const number = n => Number(n || 0).toLocaleString("en-IN");
const safe = v => String(v ?? "—").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const badge = level => `<span class="status status-${String(level || "low").toLowerCase()}">${safe(level)}</span>`;

async function getAPI(path) {
    const response = await fetch(API + path);
    if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
    return response.json();
}

function showPage(page) {
    document.querySelectorAll(".page").forEach(el => el.classList.add("hidden"));
    document.getElementById(page).classList.remove("hidden");
    document.querySelectorAll(".nav").forEach(el => el.classList.toggle("active", el.dataset.page === page));
    const titles = {
        overview:"Overview Dashboard",
        stockout:"Stockout Risk Intelligence",
        expiry:"Expiry Risk Intelligence",
        redistribution:"Smart Redistribution",
        procurement:"Procurement Intelligence"
    };
    document.getElementById("page-title").textContent = titles[page];
}

document.querySelectorAll(".nav").forEach(btn => btn.addEventListener("click", () => showPage(btn.dataset.page)));

function renderTable(target, headers, rows) {
    const el = document.getElementById(target);
    if (!rows || !rows.length) {
        el.innerHTML = "<p>No records found for this snapshot.</p>";
        return;
    }
    el.innerHTML = `<table><thead><tr>${headers.map(h=>`<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.join("")}</tbody></table>`;
}

function renderStockout() {
    const d = stockData;
    document.getElementById("snapshot-date").textContent = "Snapshot: " + d.snapshot_date;
    document.getElementById("total-products").textContent = number(d.total_products);
    document.getElementById("critical-count").textContent = number(d.critical);
    ["critical","high","medium","low"].forEach(level => {
        document.getElementById("summary-"+level).textContent = number(d[level]);
        document.getElementById("stock-"+level).textContent = number(d[level]);
    });

    const chartData = [d.critical,d.high,d.medium,d.low];
    if (riskChart) riskChart.destroy();
    riskChart = new Chart(document.getElementById("riskChart"), {
        type:"doughnut",
        data:{labels:["Critical","High","Medium","Low"],datasets:[{data:chartData,backgroundColor:["#e85d68","#f2a34c","#e6c64c","#36b88a"],borderWidth:0,hoverOffset:5}]},
        options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:"bottom",labels:{usePointStyle:true,boxWidth:8,padding:18,font:{size:10}}}}}
    });

    const top = d.risks.slice(0,8);
    renderTable("priority-table",["MEDICINE","WAREHOUSE","STOCK","DAYS COVER","RISK"],top.map(r=>`<tr><td>${safe(r.medicine)}</td><td>${safe(r.warehouse_id)}</td><td>${number(r.stock)}</td><td>${r.days_of_cover}</td><td>${badge(r.risk_level)}</td></tr>`));

    renderTable("stockout-table",["MEDICINE","WAREHOUSE","STOCK","DAILY DEMAND","DAYS COVER","LEAD TIME","RISK SCORE","STATUS"],d.risks.map(r=>`<tr><td>${safe(r.medicine)}</td><td>${safe(r.warehouse_id)}</td><td>${number(r.stock)}</td><td>${r.daily_demand}</td><td>${r.days_of_cover}</td><td>${r.lead_time_days}</td><td>${r.risk_score}</td><td>${badge(r.risk_level)}</td></tr>`));
}

function renderExpiry() {
    const d = expiryData;
    document.getElementById("expiry-count").textContent = number(d.at_risk);
    document.getElementById("batch-count").textContent = number(d.total_batches);
    document.getElementById("at-risk-batches").textContent = number(d.at_risk);
    document.getElementById("potential-waste").textContent = number(d.potential_waste_units);
    document.getElementById("expiry-date").textContent = d.snapshot_date;
    renderTable("expiry-table",["SKU","WAREHOUSE","BATCH","STOCK","EXPIRY DATE","DAYS LEFT","POTENTIAL WASTE","RISK"],d.risks.map(r=>`<tr><td>${safe(r.sku_id)}</td><td>${safe(r.warehouse_id)}</td><td>${safe(r.batch_number)}</td><td>${number(r.stock_quantity)}</td><td>${safe(r.expiry_date)}</td><td>${r.days_to_expiry}</td><td>${number(r.potential_waste)}</td><td>${badge(r.risk_level)}</td></tr>`));
}

function renderTransfers() {
    const d = transferData;
    document.getElementById("transfer-count").textContent = number(d.total_recommendations);
    document.getElementById("transfer-total").textContent = number(d.total_recommendations);
    renderTable("redistribution-table",["SKU","FROM WAREHOUSE","TO WAREHOUSE","QUANTITY","STATUS","REASON"],d.recommendations.map(r=>`<tr><td>${safe(r.medicine_sku)}</td><td>${safe(r.from_warehouse)}</td><td>${safe(r.to_warehouse)}</td><td>${number(r.recommended_quantity)}</td><td>${safe(r.status)}</td><td>${safe(r.reason)}</td></tr>`));
}

function renderProcurement() {
    const d = procurementData;
    document.getElementById("procurement-total").textContent = number(d.total_recommendations);
    document.getElementById("procurement-value").textContent = money(d.estimated_procurement_value_inr);
    renderTable("procurement-table",["MEDICINE","SKU","WAREHOUSE","SUPPLIER","STOCK","SHORTAGE","ORDER QTY","ESTIMATED VALUE","STATUS"],d.recommendations.map(r=>`<tr><td>${safe(r.medicine)}</td><td>${safe(r.sku_id)}</td><td>${safe(r.warehouse_id)}</td><td>${safe(r.supplier_id)}</td><td>${number(r.current_stock)}</td><td>${number(r.shortage_quantity)}</td><td>${number(r.recommended_order_quantity)}</td><td>${money(r.estimated_order_value_inr)}</td><td>${safe(r.status)}</td></tr>`));
}

async function loadDashboard() {
    const error = document.getElementById("error-banner");
    error.classList.add("hidden");
    try {
        const results = await Promise.all([
            getAPI("/api/stockout-risks"),
            getAPI("/api/expiry-risks"),
            getAPI("/api/redistribution"),
            getAPI("/api/procurement")
        ]);
        [stockData,expiryData,transferData,procurementData] = results;
        renderStockout();
        renderExpiry();
        renderTransfers();
        renderProcurement();
    } catch (err) {
        error.textContent = "Could not load dashboard data. Make sure the FastAPI backend is running at http://127.0.0.1:8000. Details: " + err.message;
        error.classList.remove("hidden");
        console.error(err);
    }
}

loadDashboard();
