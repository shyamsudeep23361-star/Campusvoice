function formatDate(isoString) {
    if (!isoString) return "Just now";
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) return isoString;
    return date.toLocaleDateString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric"
    });
}

function getStatusClass(status) {
    const normalized = (status || "open").toLowerCase().replace(/\s+/g, "_");
    if (normalized === "resolved" || normalized === "closed") return "status-resolved";
    if (normalized === "in_progress" || normalized === "in-progress") return "status-progress";
    return "status-open";
}

function formatStatusLabel(status) {
    return (status || "open").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function createComplaintElement(complaint) {
    const item = document.createElement("article");
    item.className = "complaint-item";

    const header = document.createElement("div");
    header.className = "complaint-header";

    const title = document.createElement("h3");
    title.className = "complaint-title";
    title.textContent = complaint.title || "Untitled Complaint";

    const statusBadge = document.createElement("span");
    const statusValue = complaint.status || "open";
    statusBadge.className = `badge ${getStatusClass(statusValue)}`;
    statusBadge.textContent = formatStatusLabel(statusValue);

    header.appendChild(title);
    header.appendChild(statusBadge);

    const meta = document.createElement("div");
    meta.className = "complaint-meta";

    const categoryBadge = document.createElement("span");
    categoryBadge.className = "badge badge-category";
    categoryBadge.textContent = complaint.category || "General";

    const dateSpan = document.createElement("span");
    dateSpan.className = "complaint-date";
    dateSpan.textContent = `Submitted ${formatDate(complaint.created_at)}`;

    meta.appendChild(categoryBadge);
    meta.appendChild(dateSpan);

    const description = document.createElement("p");
    description.className = "complaint-description";
    description.textContent = complaint.description || "";

    item.appendChild(header);
    item.appendChild(meta);
    item.appendChild(description);
    return item;
}

document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("complaint-form");
    const titleInput = document.getElementById("complaint-title");
    const categoryInput = document.getElementById("complaint-category");
    const descriptionInput = document.getElementById("complaint-description");
    const submitBtn = document.getElementById("submit-complaint-btn");
    const formFeedback = document.getElementById("complaint-form-feedback");

    const listContainer = document.getElementById("complaints-list");
    const listState = document.getElementById("complaints-state");
    const countBadge = document.getElementById("complaints-count");
    const refreshBtn = document.getElementById("refresh-complaints-btn");

    let activeUser = null;

    function setFormFeedback(message, type = "") {
        if (!formFeedback) return;
        formFeedback.textContent = message;
        formFeedback.className = "auth-feedback";
        if (type) formFeedback.classList.add(type);
    }

    function setListState(message, type = "") {
        if (!listState) return;
        listState.textContent = message;
        listState.className = "list-state";
        if (type) listState.classList.add(type);
        listState.hidden = !message;
    }

    async function loadComplaints() {
        if (!activeUser || !listContainer) return;

        setListState("Loading your complaints...");
        listContainer.innerHTML = "";

        try {
            const idToken = await activeUser.getIdToken();
            const response = await fetch("/api/complaints", {
                method: "GET",
                headers: {
                    Authorization: `Bearer ${idToken}`
                }
            });

            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.error || data.message || `HTTP ${response.status}`);
            }

            const complaints = data.complaints || [];
            if (countBadge) {
                countBadge.textContent = String(complaints.length);
            }

            if (complaints.length === 0) {
                setListState("You have not submitted any complaints yet.");
                return;
            }

            setListState("");
            const fragment = document.createDocumentFragment();
            complaints.forEach((complaint) => {
                fragment.appendChild(createComplaintElement(complaint));
            });
            listContainer.appendChild(fragment);
        } catch (err) {
            setListState(`Unable to load complaints: ${err.message}`, "error");
        }
    }

    form?.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (!activeUser) {
            setFormFeedback("Please sign in to submit a complaint.", "error");
            return;
        }

        const title = titleInput.value.trim();
        const category = categoryInput.value.trim();
        const description = descriptionInput.value.trim();

        if (!title || !category || !description) {
            setFormFeedback("Please fill in all complaint fields.", "error");
            return;
        }

        submitBtn.disabled = true;
        setFormFeedback("Submitting complaint...");

        try {
            const idToken = await activeUser.getIdToken();
            const response = await fetch("/api/complaints", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    Authorization: `Bearer ${idToken}`
                },
                body: JSON.stringify({ title, category, description })
            });

            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.error || data.message || `HTTP ${response.status}`);
            }

            setFormFeedback(data.message || "Complaint submitted successfully.", "ok");
            form.reset();
            await loadComplaints();
        } catch (err) {
            setFormFeedback(`Submission failed: ${err.message}`, "error");
        } finally {
            submitBtn.disabled = false;
        }
    });

    refreshBtn?.addEventListener("click", () => {
        loadComplaints();
    });

    window.addEventListener("campusvoice:auth-changed", (event) => {
        activeUser = event.detail?.user || null;
        if (activeUser) {
            setFormFeedback("");
            loadComplaints();
        } else {
            if (listContainer) listContainer.innerHTML = "";
            if (countBadge) countBadge.textContent = "0";
            setListState("");
        }
    });
});
