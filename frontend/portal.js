const API = "http://127.0.0.1:8000";
let authMode = "login";

const $ = (id) => document.getElementById(id);

const modal = $("authModal");
const form = $("authForm");
const message = $("authMessage");
const submitBtn = $("submitAuth");
const roleSelect = $("role");
const fullName = $("fullName");

function showModal(mode = "login") {
    authMode = mode;
    modal.style.display = "flex";
    updateForm();
}

function closeModal() {
    modal.style.display = "none";
    message.textContent = "";
}

function updateForm() {
    const signup = authMode === "signup";

    $("authTitle").textContent = signup ? "Create your account" : "Welcome back";
    $("authSubtitle").textContent = signup
        ? "Join MediRescue AI"
        : "Login to continue to MediRescue AI";

    $("loginTab").classList.toggle("active", !signup);
    $("signupTab").classList.toggle("active", signup);

    fullName.closest(".form-group")?.style && 
        (fullName.closest(".form-group").style.display = signup ? "" : "none");

    roleSelect.closest(".form-group")?.style &&
        (roleSelect.closest(".form-group").style.display = signup ? "" : "none");

    $("nameRequired").style.display = signup ? "" : "none";

    submitBtn.textContent = signup ? "Create Account" : "Login";
    message.textContent = "";
}

$("getStarted").addEventListener("click", () => showModal("signup"));
$("navLogin").addEventListener("click", () => showModal("login"));
$("closeModal").addEventListener("click", closeModal);
$("loginTab").addEventListener("click", () => {
    authMode = "login";
    updateForm();
});
$("signupTab").addEventListener("click", () => {
    authMode = "signup";
    updateForm();
});

roleSelect.addEventListener("change", updateForm);

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const signup = authMode === "signup";
    const payload = {
        email: $("email").value.trim(),
        password: $("password").value
    };

    if (signup) {
        payload.full_name = fullName.value.trim();
        payload.role = roleSelect.value;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = "Please wait...";
    message.textContent = "";

    try {
        const response = await fetch(
            `${API}/api/auth/${signup ? "signup" : "login"}`,
            {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Authentication failed");
        }

        localStorage.setItem("medirescue_token", result.access_token);
        localStorage.setItem("medirescue_user", JSON.stringify(result.user));

        message.style.color = "#16803c";
        message.textContent = signup
            ? "Account created successfully! Redirecting..."
            : "Login successful! Redirecting...";

        submitBtn.textContent = "Success!";

        const dashboard = result.user.role === "admin"
            ? "admin.html"
            : "staff.html";

        window.location.href = dashboard;
    } catch (error) {
        message.style.color = "#dc2626";
        message.textContent = error.message;
        submitBtn.disabled = false;
        submitBtn.textContent = signup ? "Create Account" : "Login";
    }
});

updateForm();


