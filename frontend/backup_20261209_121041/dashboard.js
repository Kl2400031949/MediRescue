(async function () {
    const expectedRole = document.body.dataset.role;
    const token = localStorage.getItem("medirescue_token");

    if (!token) {
        window.location.replace("portal.html");
        return;
    }

    try {
        const response = await fetch("http://127.0.0.1:8000/api/auth/me", {
            headers: { Authorization: `Bearer ${token}` }
        });

        if (!response.ok) throw new Error("Session expired");

        const user = await response.json();

        if (user.role !== expectedRole) {
            window.location.replace(
                user.role === "admin" ? "admin.html" : "staff.html"
            );
            return;
        }

        const name = document.getElementById("userName");
        if (name) name.textContent = user.full_name;

        const email = document.getElementById("userEmail");
        if (email) email.textContent = user.email;

    } catch (error) {
        localStorage.removeItem("medirescue_token");
        localStorage.removeItem("medirescue_user");
        alert("Your session has expired. Please log in again.");
        window.location.replace("portal.html");
    }
})();

function logout() {
    localStorage.removeItem("medirescue_token");
    localStorage.removeItem("medirescue_user");
    window.location.replace("portal.html");
}
