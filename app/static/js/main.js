document.addEventListener("DOMContentLoaded", async () => {
    const statusEl = document.getElementById("health-status");
    if (!statusEl) return;

    try {
        const response = await fetch("/health");
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();
        statusEl.textContent = `Backend: ${data.status.toUpperCase()} (Firebase: ${data.integrations.firebase_configured ? "configured" : "pending"}, Supabase: ${data.integrations.supabase_configured ? "configured" : "pending"})`;
        statusEl.classList.add("ok");
    } catch (err) {
        statusEl.textContent = `Backend unavailable (${err.message})`;
        statusEl.classList.add("error");
    }
});
