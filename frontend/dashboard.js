const API = "http://127.0.0.1:8000";
const token = localStorage.getItem("medirescue_token");
const role = document.body.dataset.role;
let inventoryData = [], facilitiesData = [], medicinesData = [], requestsData = [];

const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const dateText = value => value ? String(value).slice(0,10) : "—";

async function api(path, options = {}) {
    const response = await fetch(API + path, {
        ...options,
        headers: {
            Authorization: `Bearer ${token}`,
            ...(options.body ? {"Content-Type":"application/json"} : {}),
            ...(options.headers || {})
        }
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || data.message || `Request failed (${response.status})`);
    return data;
}

function notify(message, type = "success") {
    const box = $("message");
    if (!box) return;
    box.textContent = message;
    box.className = `message ${type}`;
    box.style.display = "block";
    window.scrollTo({top:0,behavior:"smooth"});
}

function logout() {
    localStorage.removeItem("medirescue_token");
    localStorage.removeItem("medirescue_user");
    location.replace("portal.html");
}

async function init() {
    if (!token) return location.replace("portal.html");
    try {
        const user = await api("/api/auth/me");
        if (user.role !== role) return location.replace(user.role === "admin" ? "admin.html" : "staff.html");
        $("userName").textContent = user.full_name;
        $("userEmail").textContent = user.email;

        if (role === "admin") await initAdmin();
        else await initStaff();
    } catch (error) {
        localStorage.removeItem("medirescue_token");
        localStorage.removeItem("medirescue_user");
        alert("Session expired or backend unavailable: " + error.message);
        location.replace("portal.html");
    }
}

function setupTabs() {
    document.querySelectorAll(".tab[data-tab]").forEach(button => {
        button.addEventListener("click", () => {
            document.querySelectorAll(".tab[data-tab]").forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
            button.classList.add("active");
            $(button.dataset.tab).classList.add("active");
        });
    });
}

async function initAdmin() {
    setupTabs();
    await Promise.all([loadInventory(), loadFacilities(), loadRequests(), loadStaff(), loadAudit()]);
    $("stockForm").addEventListener("submit", saveInventory);
    $("newFacilityForm").addEventListener("submit", createFacility);
    $("inventorySearch").addEventListener("input", renderInventory);
}

async function loadInventory() {
    inventoryData = await api("/api/inventory");
    medicinesData = await api("/api/medicines");
    renderInventory();
    fillSelect("stockMedicine", medicinesData, "name");
    fillSelect("stockFacility", facilitiesData, "name");
    if ($("batchCount")) $("batchCount").textContent = inventoryData.length;
}

function fillSelect(id, rows, label) {
    const select = $(id);
    if (!select) return;
    select.innerHTML = rows.map(row => `<option value="${row.id}">${esc(row[label])}</option>`).join("");
}

function renderInventory() {
    const body = $("inventoryBody");
    if (!body) return;
    const q = $("inventorySearch").value.toLowerCase();
    const rows = inventoryData.filter(x => `${x.medicine_name} ${x.facility_name} ${x.batch_number}`.toLowerCase().includes(q));
    body.innerHTML = rows.map(x => `<tr>
      <td>${esc(x.medicine_name)}</td><td>${esc(x.facility_name)}</td><td>${esc(x.batch_number)}</td>
      <td>${x.quantity} ${esc(x.unit)}</td><td>${x.daily_consumption}</td>
      <td>${x.days_of_cover ?? "—"}</td><td>${dateText(x.expiry_date)}</td>
      <td><button onclick="editInventory(${x.id})">Edit</button> <button class="danger" onclick="deleteInventory(${x.id})">Delete</button></td>
    </tr>`).join("") || '<tr><td colspan="8">No inventory batches found.</td></tr>';
}

function showInventoryForm() {
    $("inventoryForm").classList.remove("hidden");
    $("inventoryFormTitle").textContent = "Add Inventory Batch";
    $("stockForm").reset();
    $("stockId").value = "";
    $("dailyConsumption").value = 1;
    $("safetyStock").value = 5;
}
function hideInventoryForm() { $("inventoryForm").classList.add("hidden"); }

function editInventory(id) {
    const x = inventoryData.find(row => row.id === id);
    if (!x) return;
    showInventoryForm();
    $("inventoryFormTitle").textContent = "Edit Inventory Batch #" + id;
    $("stockId").value = id;
    $("stockFacility").value = x.facility_id;
    $("stockMedicine").value = x.medicine_id;
    $("batchNumber").value = x.batch_number;
    $("quantity").value = x.quantity;
    $("dailyConsumption").value = x.daily_consumption;
    $("safetyStock").value = x.safety_stock;
    $("expiryDate").value = dateText(x.expiry_date);
}

async function saveInventory(event) {
    event.preventDefault();
    const id = $("stockId").value;
    const payload = {
        facility_id:Number($("stockFacility").value),
        medicine_id:Number($("stockMedicine").value),
        batch_number:$("batchNumber").value.trim(),
        quantity:Number($("quantity").value),
        daily_consumption:Number($("dailyConsumption").value),
        safety_stock:Number($("safetyStock").value),
        expiry_date:$("expiryDate").value
    };
    try {
        await api(id ? `/api/admin/inventory/${id}` : "/api/admin/inventory", {
            method:id ? "PUT":"POST", body:JSON.stringify(payload)
        });
        hideInventoryForm();
        await loadInventory();
        notify(id ? "Inventory batch updated." : "Inventory batch created.");
    } catch(e) { notify(e.message,"error"); }
}

async function deleteInventory(id) {
    if (!confirm("Delete inventory batch #" + id + "? This action will be audited.")) return;
    try {
        await api(`/api/admin/inventory/${id}`,{method:"DELETE"});
        await loadInventory();
        await loadAudit();
        notify("Inventory batch deleted.");
    } catch(e) { notify(e.message,"error"); }
}

async function loadFacilities() {
    facilitiesData = await api("/api/facilities");
    $("facilityCount").textContent = facilitiesData.length;
    $("facilitiesBody").innerHTML = facilitiesData.map(f => `<tr>
      <td>${esc(f.name)}</td><td>${esc(f.location)}</td><td>${f.transport_days}</td>
      <td><button onclick="editFacility(${f.id})">Edit</button></td>
    </tr>`).join("") || '<tr><td colspan="4">No facilities found.</td></tr>';
    if ($("stockFacility")) fillSelect("stockFacility",facilitiesData,"name");
    if ($("staffBody")) await loadStaff();
}

async function createFacility(event) {
    event.preventDefault();
    const payload = {
        name:$("facilityName").value.trim(),
        location:$("facilityLocation").value.trim(),
        transport_days:Number($("transportDays").value)
    };
    try {
        await api("/api/admin/facilities",{method:"POST",body:JSON.stringify(payload)});
        $("newFacilityForm").reset();
        $("facilityForm").classList.add("hidden");
        await loadFacilities();
        await loadInventory();
        notify("Facility created successfully.");
    } catch(e) { notify(e.message,"error"); }
}

async function editFacility(id) {
    const f = facilitiesData.find(x => x.id === id);
    if (!f) return;
    const name = prompt("Facility name:",f.name);
    if (name === null) return;
    const location = prompt("Facility location:",f.location);
    if (location === null) return;
    const days = prompt("Transport days:",f.transport_days);
    if (days === null) return;
    try {
        await api(`/api/admin/facilities/${id}`,{
            method:"PUT",
            body:JSON.stringify({name:name.trim(),location:location.trim(),transport_days:Number(days)})
        });
        await loadFacilities();
        notify("Facility updated.");
    } catch(e) { notify(e.message,"error"); }
}

async function loadStaff() {
    const body = $("staffBody");
    if (!body) return;
    const staff = await api("/api/admin/staff");
    body.innerHTML = staff.map(person => `<tr>
      <td>${esc(person.full_name)}</td><td>${esc(person.email)}</td>
      <td>${esc(person.facility_name || "Not assigned")}</td>
      <td><select id="assign-${person.id}">${facilitiesData.map(f => `<option value="${f.id}" ${f.id===person.facility_id?"selected":""}>${esc(f.name)}</option>`).join("")}</select>
      <button onclick="assignStaff(${person.id})">Save</button></td>
    </tr>`).join("") || '<tr><td colspan="4">No staff accounts found.</td></tr>';
}

async function assignStaff(id) {
    try {
        await api(`/api/admin/staff/${id}/facility`,{
            method:"PUT",body:JSON.stringify({facility_id:Number($(`assign-${id}`).value)})
        });
        await loadStaff();
        notify("Staff facility assignment updated.");
    } catch(e) { notify(e.message,"error"); }
}

async function loadRequests() {
    requestsData = await api("/api/admin/requests");
    $("requestCount").textContent = requestsData.length;
    $("pendingCount").textContent = requestsData.filter(x => x.status === "pending").length;
    $("requestsBody").innerHTML = requestsData.map(r => {
        let actions = "";
        if (r.status === "pending") actions = `<button class="primary" onclick="decideRequest(${r.id},'approve')">Approve</button> <button class="danger" onclick="decideRequest(${r.id},'reject')">Reject</button>`;
        if (r.status === "approved") {
            const options = inventoryData.filter(s => s.medicine_id === r.medicine_id && s.quantity >= r.quantity)
                .map(s => `<option value="${s.id}">${esc(s.facility_name)} · ${esc(s.batch_number)} · ${s.quantity} available</option>`).join("");
            actions = options ? `<select id="source-${r.id}">${options}</select><button class="primary" onclick="dispatchRequest(${r.id})">Dispatch</button>` : "No matching batch with sufficient stock";
        }
        return `<tr><td>${esc(r.patient_reference)}</td><td>${esc(r.medicine_name)}</td><td>${esc(r.facility_name)}</td><td>${esc(r.staff_name)}</td><td>${r.quantity}</td><td>${esc(r.urgency)}</td><td><span class="status">${esc(r.status)}</span></td><td>${actions || "—"}</td></tr>`;
    }).join("") || '<tr><td colspan="8">No medicine requests yet.</td></tr>';
}

async function decideRequest(id, decision) {
    const reason = prompt(decision === "approve" ? "Optional approval note:" : "Reason for rejection:");
    if (reason === null) return;
    try {
        await api(`/api/admin/requests/${id}/decision`,{
            method:"PATCH",body:JSON.stringify({decision,reason})
        });
        await loadRequests();
        notify(`Request ${decision}d.`);
    } catch(e) { notify(e.message,"error"); }
}

async function dispatchRequest(id) {
    const source = $(`source-${id}`);
    if (!source) return;
    if (!confirm("Dispatch this request and deduct stock from the selected batch?")) return;
    try {
        await api(`/api/admin/requests/${id}/dispatch`,{
            method:"POST",body:JSON.stringify({inventory_id:Number(source.value)})
        });
        await Promise.all([loadRequests(),loadInventory(),loadAudit()]);
        notify("Request dispatched and stock deducted.");
    } catch(e) { notify(e.message,"error"); }
}

async function loadAudit() {
    const body = $("auditBody");
    if (!body) return;
    const rows = await api("/api/admin/audit");
    body.innerHTML = rows.map(x => `<tr>
      <td>${esc(x.created_at)}</td><td>${esc(x.action)}</td><td>${x.inventory_id ?? "—"}</td><td>${x.actor_id}</td>
      <td><pre>${esc(x.before || "—")}</pre></td><td><pre>${esc(x.after || "—")}</pre></td>
    </tr>`).join("") || '<tr><td colspan="6">No audit records.</td></tr>';
}

async function initStaff() {
    await loadStaffData();
    await loadMyFacility();
    await loadMyRequests();
    $("staffSearch").addEventListener("input",renderStaffInventory);
    $("requestForm").addEventListener("submit",submitRequest);
}

async function loadStaffData() {
    [inventoryData,facilitiesData,medicinesData] = await Promise.all([
        api("/api/inventory"),api("/api/facilities"),api("/api/medicines")
    ]);
    fillSelect("myFacility",facilitiesData,"name");
    fillSelect("requestMedicine",medicinesData,"name");
    renderStaffInventory();
}

function renderStaffInventory() {
    const q = $("staffSearch").value.toLowerCase();
    const rows = inventoryData.filter(x => `${x.medicine_name} ${x.facility_name} ${x.facility_location} ${x.batch_number}`.toLowerCase().includes(q));
    $("staffInventoryBody").innerHTML = rows.map(x => `<tr>
      <td>${esc(x.medicine_name)}</td><td>${esc(x.facility_name)}</td><td>${esc(x.facility_location)}</td>
      <td>${esc(x.batch_number)}</td><td>${x.quantity} ${esc(x.unit)}</td>
      <td>${x.days_of_cover ?? "—"}</td><td>${dateText(x.expiry_date)}</td>
    </tr>`).join("") || '<tr><td colspan="7">No matching stock found.</td></tr>';
}

async function loadMyFacility() {
    const result = await api("/api/staff/my-facility");
    if (result.assigned && result.facility) {
        $("myFacility").value = result.facility.id;
        $("facilityStatus").textContent = "Current facility: " + result.facility.name;
    } else {
        $("facilityStatus").textContent = "No facility selected. Select one before requesting medicine.";
    }
}

async function saveMyFacility() {
    try {
        await api("/api/staff/my-facility",{
            method:"POST",body:JSON.stringify({facility_id:Number($("myFacility").value)})
        });
        await loadMyFacility();
        notify("Your hospital facility has been saved.");
    } catch(e) { notify(e.message,"error"); }
}

async function submitRequest(event) {
    event.preventDefault();
    const payload = {
        medicine_id:Number($("requestMedicine").value),
        patient_reference:$("patientReference").value.trim(),
        quantity:Number($("requestQuantity").value),
        urgency:$("urgency").value,
        notes:$("requestNotes").value.trim() || null
    };
    try {
        await api("/api/staff/requests",{method:"POST",body:JSON.stringify(payload)});
        $("requestForm").reset();
        await loadMyRequests();
        notify("Medicine request submitted successfully.");
    } catch(e) { notify(e.message,"error"); }
}

async function loadMyRequests() {
    const rows = await api("/api/staff/requests");
    $("myRequestsBody").innerHTML = rows.map(r => `<tr>
      <td>#${r.id}</td><td>${esc(r.patient_reference)}</td><td>${esc(r.medicine_name)}</td>
      <td>${r.quantity}</td><td>${esc(r.urgency)}</td><td><span class="status">${esc(r.status)}</span></td>
      <td>${esc(r.decision_reason || "—")}</td>
      <td>${r.status === "dispatched" ? `<button class="primary" onclick="confirmReceipt(${r.id})">Confirm Receipt</button>` : "—"}</td>
    </tr>`).join("") || '<tr><td colspan="8">You have not submitted any requests.</td></tr>';
}

async function confirmReceipt(id) {
    if (!confirm("Confirm that the dispatched medicine has been received?")) return;
    try {
        await api(`/api/staff/requests/${id}/receipt`,{method:"POST"});
        await loadMyRequests();
        notify("Receipt confirmed. Request completed.");
    } catch(e) { notify(e.message,"error"); }
}

document.addEventListener("DOMContentLoaded",init);

