/* ===== InfraSight Frontend (Assignment 5: Flask + SQLite + YOLO) ===== */

const API_BASE = "/api/complaints";

let selectedComplaintId = null;
let currentPreviewUrl = null;

/* ===== Formatting & Badge Helpers ===== */

function getStatusBadge(status) {
    const slug = String(status).toLowerCase().replace(/\s+/g, "-");
    return `<span class="badge status-${slug}">${escapeHtml(status)}</span>`;
}

function getPriorityBadge(priority) {
    const slug = String(priority).toLowerCase();
    return `<span class="badge priority-${slug}">${escapeHtml(priority)}</span>`;
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str == null ? "" : String(str);
    return div.innerHTML;
}

/* ===== User Portal Logic (templates/index.html) ===== */

function initUserPortal() {
    const form = document.getElementById("complaint-form");
    if (!form) return;

    const nameInput = document.getElementById("name");
    const locationInput = document.getElementById("location");
    const defectSelect = document.getElementById("defect-type");
    const descriptionInput = document.getElementById("description");
    const photoInput = document.getElementById("defect-photo");

    const photoPreviewBox = document.getElementById("photo-preview");
    const photoPreviewImg = document.getElementById("photo-preview-img");
    const removePhotoBtn = document.getElementById("remove-photo");

    const confirmationBox = document.getElementById("confirmation");
    const confirmIdEl = document.getElementById("confirm-id");
    const newComplaintBtn = document.getElementById("new-complaint");
    const goTrackBtn = document.getElementById("go-track");

    const trackSearch = document.getElementById("track-search");
    const trackStatus = document.getElementById("track-status");
    const trackClear = document.getElementById("track-clear");

    function setFieldError(inputEl, errorId, message) {
        const errorEl = document.getElementById(errorId);
        if (!errorEl) return;
        if (message) {
            inputEl.classList.add("has-error");
            inputEl.setAttribute("aria-invalid", "true");
            errorEl.textContent = message;
        } else {
            inputEl.classList.remove("has-error");
            inputEl.removeAttribute("aria-invalid");
            errorEl.textContent = "";
        }
    }

    function clearPhoto() {
        photoInput.value = "";
        if (currentPreviewUrl) {
            URL.revokeObjectURL(currentPreviewUrl);
            currentPreviewUrl = null;
        }
        photoPreviewImg.removeAttribute("src");
        photoPreviewBox.hidden = true;
        setFieldError(photoInput, "photo-error", "");
    }

    photoInput.addEventListener("change", () => {
        const file = photoInput.files[0];
        if (!file) {
            clearPhoto();
            return;
        }
        if (!file.type.startsWith("image/")) {
            clearPhoto();
            setFieldError(photoInput, "photo-error", "Please select a valid image file (PNG, JPG, WebP, GIF).");
            return;
        }
        if (file.size > 5 * 1024 * 1024) {
            clearPhoto();
            setFieldError(photoInput, "photo-error", "Image must be smaller than 5 MB.");
            return;
        }
        if (currentPreviewUrl) URL.revokeObjectURL(currentPreviewUrl);
        currentPreviewUrl = URL.createObjectURL(file);
        photoPreviewImg.src = currentPreviewUrl;
        photoPreviewBox.hidden = false;
        setFieldError(photoInput, "photo-error", "");
    });

    removePhotoBtn.addEventListener("click", clearPhoto);

    nameInput.addEventListener("input", () => setFieldError(nameInput, "name-error", ""));
    locationInput.addEventListener("input", () => setFieldError(locationInput, "location-error", ""));
    defectSelect.addEventListener("change", () => setFieldError(defectSelect, "defect-error", ""));
    descriptionInput.addEventListener("input", () => setFieldError(descriptionInput, "description-error", ""));

    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        const formData = new FormData(form);
        const submitBtn = document.getElementById("submit-btn");
        submitBtn.disabled = true;
        submitBtn.textContent = "Submitting...";

        try {
            const response = await fetch(API_BASE, {
                method: "POST",
                body: formData,
            });
            const data = await response.json();

            if (!response.ok) {
                const details = data.details || {};
                setFieldError(nameInput, "name-error", details.name || "");
                setFieldError(locationInput, "location-error", details.location || "");
                setFieldError(defectSelect, "defect-error", details.defect_type || "");
                setFieldError(descriptionInput, "description-error", details.description || "");
                setFieldError(photoInput, "photo-error", details.defect_photo || "");
                return;
            }

            const saved = data.complaint;
            const analysis = data.analysis || null;
            form.reset();
            clearPhoto();
            form.hidden = true;

            if (analysis && analysis.predicted_class) {
                const confText =
                    analysis.confidence != null
                        ? ` (${(analysis.confidence * 100).toFixed(1)}% conf)`
                        : "";
                confirmIdEl.textContent = `${saved.id} | AI: ${analysis.predicted_class}${confText} [${analysis.analysis_source}]`;
            } else {
                confirmIdEl.textContent = `${saved.id} (${saved.analysis_source})`;
            }

            confirmationBox.hidden = false;
            confirmationBox.focus();

            await renderTrackingTable();
        } catch (err) {
            setFieldError(
                descriptionInput,
                "description-error",
                "Could not connect to the Flask server. Make sure app.py is running."
            );
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = "Submit Complaint";
        }
    });

    newComplaintBtn.addEventListener("click", () => {
        confirmationBox.hidden = true;
        form.hidden = false;
        nameInput.focus();
    });

    goTrackBtn.addEventListener("click", async () => {
        const rawText = confirmIdEl.textContent.trim();
        trackSearch.value = rawText.split(" ")[0];
        trackStatus.value = "";
        await renderTrackingTable();
    });

    trackSearch.addEventListener("input", renderTrackingTable);
    trackStatus.addEventListener("change", renderTrackingTable);
    trackClear.addEventListener("click", () => {
        trackSearch.value = "";
        trackStatus.value = "";
        renderTrackingTable();
    });

    renderTrackingTable();
}

async function renderTrackingTable() {
    const tbody = document.getElementById("track-body");
    if (!tbody) return;

    const searchVal = document.getElementById("track-search").value.trim();
    const statusVal = document.getElementById("track-status").value;
    const countEl = document.getElementById("track-count");
    const emptyEl = document.getElementById("track-empty");
    const tableWrap = document.getElementById("track-table").closest(".table-wrap");

    const params = new URLSearchParams();
    if (searchVal) params.set("search", searchVal);
    if (statusVal) params.set("status", statusVal);

    try {
        const response = await fetch(`${API_BASE}?${params.toString()}`);
        const data = await response.json();
        const complaints = data.complaints || [];

        countEl.textContent = `Showing ${complaints.length} complaint${complaints.length === 1 ? "" : "s"}`;

        if (complaints.length === 0) {
            tbody.innerHTML = "";
            tableWrap.hidden = true;
            emptyEl.hidden = false;
            return;
        }

        tableWrap.hidden = false;
        emptyEl.hidden = true;

        tbody.innerHTML = complaints
            .map(
                (c) => `
                <tr>
                    <td data-label="ID"><strong>${escapeHtml(c.id)}</strong></td>
                    <td data-label="Defect">${escapeHtml(c.defect)}</td>
                    <td data-label="Location">${escapeHtml(c.location)}</td>
                    <td data-label="Date">${escapeHtml(c.date)}</td>
                    <td data-label="Priority">${getPriorityBadge(c.priority)}</td>
                    <td data-label="Status">${getStatusBadge(c.status)}</td>
                </tr>
            `
            )
            .join("");
    } catch (err) {
        countEl.textContent = "Error loading complaints from server.";
    }
}

/* ===== Staff Portal Logic (templates/staff.html) ===== */

function initStaffPortal() {
    const staffTable = document.getElementById("staff-table");
    if (!staffTable) return;

    const searchInput = document.getElementById("staff-search");
    const categorySelect = document.getElementById("staff-category");
    const prioritySelect = document.getElementById("staff-priority");
    const statusSelect = document.getElementById("staff-status");
    const clearBtn = document.getElementById("staff-clear");
    const resetDemoBtn = document.getElementById("reset-demo");
    const saveStatusBtn = document.getElementById("d-save");

    searchInput.addEventListener("input", renderStaffView);
    categorySelect.addEventListener("change", renderStaffView);
    prioritySelect.addEventListener("change", renderStaffView);
    statusSelect.addEventListener("change", renderStaffView);

    clearBtn.addEventListener("click", () => {
        searchInput.value = "";
        categorySelect.value = "";
        prioritySelect.value = "";
        statusSelect.value = "";
        renderStaffView();
    });

    if (resetDemoBtn) {
        resetDemoBtn.textContent = "Refresh from DB";
        resetDemoBtn.addEventListener("click", () => {
            renderStaffView();
            if (selectedComplaintId) showComplaintDetails(selectedComplaintId);
        });
    }

    saveStatusBtn.addEventListener("click", async () => {
        if (!selectedComplaintId) return;
        const newStatus = document.getElementById("d-status-select").value;
        const feedbackEl = document.getElementById("d-feedback");

        try {
            const response = await fetch(`${API_BASE}/${encodeURIComponent(selectedComplaintId)}/status`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ status: newStatus }),
            });
            const data = await response.json();

            if (!response.ok) {
                feedbackEl.style.color = "#b91c1c";
                feedbackEl.textContent = data.error || "Failed to update status.";
                return;
            }

            feedbackEl.style.color = "#065f46";
            feedbackEl.textContent = `Status updated to "${newStatus}" in SQLite.`;
            await renderStaffView();
            await showComplaintDetails(selectedComplaintId);
        } catch (err) {
            feedbackEl.style.color = "#b91c1c";
            feedbackEl.textContent = "Network error while updating status.";
        }
    });

    renderStaffView();
}

async function updateDashboardCounts() {
    try {
        const response = await fetch(API_BASE);
        const data = await response.json();
        const complaints = data.complaints || [];

        document.getElementById("count-total").textContent = complaints.length;
        document.getElementById("count-pending").textContent = complaints.filter((c) => c.status === "Pending").length;
        document.getElementById("count-progress").textContent = complaints.filter((c) => c.status === "In Progress").length;
        document.getElementById("count-resolved").textContent = complaints.filter((c) => c.status === "Resolved").length;
    } catch (_err) {
        // Ignore silent dashboard count refresh errors
    }
}

async function renderStaffView() {
    const tbody = document.getElementById("staff-body");
    if (!tbody) return;

    await updateDashboardCounts();

    const searchVal = document.getElementById("staff-search").value.trim();
    const categoryVal = document.getElementById("staff-category").value;
    const priorityVal = document.getElementById("staff-priority").value;
    const statusVal = document.getElementById("staff-status").value;

    const countEl = document.getElementById("staff-count");
    const emptyEl = document.getElementById("staff-empty");
    const tableWrap = document.getElementById("staff-table").closest(".table-wrap");

    const params = new URLSearchParams();
    if (searchVal) params.set("search", searchVal);
    if (categoryVal) params.set("category", categoryVal);
    if (priorityVal) params.set("priority", priorityVal);
    if (statusVal) params.set("status", statusVal);

    try {
        const response = await fetch(`${API_BASE}?${params.toString()}`);
        const data = await response.json();
        const filtered = data.complaints || [];

        countEl.textContent = `Showing ${filtered.length} complaint${filtered.length === 1 ? "" : "s"}`;

        if (filtered.length === 0) {
            tbody.innerHTML = "";
            tableWrap.hidden = true;
            emptyEl.hidden = false;
            return;
        }

        tableWrap.hidden = false;
        emptyEl.hidden = true;

        tbody.innerHTML = filtered
            .map((c) => {
                const isSelected = c.id === selectedComplaintId ? ' class="is-selected"' : "";
                return `
                    <tr${isSelected}>
                        <td data-label="ID"><strong>${escapeHtml(c.id)}</strong></td>
                        <td data-label="Defect">${escapeHtml(c.defect)}</td>
                        <td data-label="Category">${escapeHtml(c.category)}</td>
                        <td data-label="Priority">${getPriorityBadge(c.priority)}</td>
                        <td data-label="Status">${getStatusBadge(c.status)}</td>
                        <td data-label="Actions">
                            <button type="button" class="btn btn-secondary btn-small view-btn" data-id="${escapeHtml(c.id)}">View</button>
                        </td>
                    </tr>
                `;
            })
            .join("");

        tbody.querySelectorAll(".view-btn").forEach((btn) => {
            btn.addEventListener("click", async () => {
                const id = btn.getAttribute("data-id");
                await showComplaintDetails(id);
                await renderStaffView();
                document.getElementById("detail-panel").focus({ preventScroll: true });
            });
        });
    } catch (err) {
        countEl.textContent = "Error loading complaints from server.";
    }
}

async function showComplaintDetails(id) {
    try {
        const response = await fetch(`${API_BASE}/${encodeURIComponent(id)}`);
        if (!response.ok) return;
        const data = await response.json();
        const record = data.complaint;
        if (!record) return;

        selectedComplaintId = record.id;

        document.getElementById("detail-placeholder").hidden = true;
        document.getElementById("detail-content").hidden = false;

        document.getElementById("d-id").textContent = record.id;
        document.getElementById("d-name").textContent = record.name;
        document.getElementById("d-date").textContent = record.created_at;

        const analysis = record.analysis || null;
        if (analysis) {
            const confText =
                analysis.confidence != null
                    ? ` (${(analysis.confidence * 100).toFixed(1)}% conf)`
                    : "";
            document.getElementById("d-defect").textContent =
                `${record.defect} | AI: ${analysis.predicted_class || "N/A"}${confText} [${analysis.analysis_source}]`;
        } else {
            document.getElementById("d-defect").textContent =
                `${record.defect} (${record.analysis_source})`;
        }

        document.getElementById("d-category").textContent = record.category;
        document.getElementById("d-priority").innerHTML = getPriorityBadge(record.priority);
        document.getElementById("d-status").innerHTML = getStatusBadge(record.status);
        document.getElementById("d-location").textContent = record.location;
        document.getElementById("d-description").textContent = record.description;

        const imgEl = document.getElementById("d-image");
        const noImgEl = document.getElementById("d-no-image");
        const displayImageUrl =
            (analysis && analysis.annotated_image_url) || record.image_url;

        if (displayImageUrl) {
            imgEl.src = displayImageUrl;
            imgEl.alt = `Uploaded photo for ${record.id} (${record.defect})`;
            imgEl.hidden = false;
            noImgEl.hidden = true;
        } else {
            imgEl.removeAttribute("src");
            imgEl.hidden = true;
            noImgEl.hidden = false;
        }

        document.getElementById("d-status-select").value = record.status;
    } catch (_err) {
        // Ignore silent detail fetch errors
    }
}

document.addEventListener("DOMContentLoaded", () => {
    initUserPortal();
    initStaffPortal();
});