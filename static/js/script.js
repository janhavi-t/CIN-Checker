
const validateBtn = document.getElementById("validateBtn");
const identifiersInput = document.getElementById("identifiers");
const resultsDiv = document.getElementById("results");
const clearBtn = document.getElementById("clearBtn");
const inputCount = document.getElementById("inputCount");

let latestResults = [];

function updateInputCount() {
    const identifiers = identifiersInput.value
        .split(/\r?\n/)
        .map(item => item.trim())
        .filter(item => item !== "");

    inputCount.textContent = `${identifiers.length} identifier(s) entered`;
}
document.querySelectorAll(".sample-btn").forEach(button => {
    button.addEventListener("click", () => {
        const identifier = button.dataset.identifier;

        identifiersInput.value = identifiersInput.value.trim()
            ? identifiersInput.value.trim() + "\n" + identifier
            : identifier;

        updateInputCount();
        identifiersInput.focus();
    });
});

identifiersInput.addEventListener("input", updateInputCount);

clearBtn.addEventListener("click", function () {
    identifiersInput.value = "";
    resultsDiv.innerHTML = "";
    latestResults = [];
    updateInputCount();
});

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

function escapeCSV(value) {
    let text = String(value ?? "");

    // Prevent spreadsheet formula injection
    if (/^[\s]*[=+\-@]/.test(text)) {
        text = "'" + text;
    }

    // Escape double quotes for CSV format
    return `"${text.replace(/"/g, '""')}"`;
}

function downloadCSV() {
    if (!latestResults.length) return;

    const headers = [
        "Identifier", "Type", "Status", "Duplicate",
        "Listing Status", "Industry Code", "State", "State Code",
        "Incorporation Year", "Company Type", "Company Type Code",
        "Registration Number", "Warnings"
    ];

    const rows = latestResults.map(result => {
        const info = result.details || {};

        return [
            result.identifier,
            result.type,
            result.status,
            result.duplicate ? "Yes" : "No",
            info.listing_status,
            info.industry_code,
            info.state,
            info.state_code,
            info.incorporation_year,
            info.company_type,
            info.company_type_code,
            info.registration_number,
            (result.warnings || []).join("; ")
        ];
    });

    const csv = [
        headers.map(escapeCSV).join(","),
        ...rows.map(row => row.map(escapeCSV).join(","))
    ].join("\r\n");

    const blob = new Blob(["\uFEFF" + csv], {
        type: "text/csv;charset=utf-8;"
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = "cin_checker_results.csv";

    document.body.appendChild(link);
    link.click();
    link.remove();

    URL.revokeObjectURL(url);
}

function renderRows() {
    const search = document.getElementById("searchResults").value
        .trim().toUpperCase();

    const filter = document.getElementById("statusFilter").value;

    const filteredResults = latestResults.filter(result => {
        const matchesSearch = result.identifier.includes(search);

        const matchesFilter =
            filter === "all" ||
            (filter === "valid" && result.valid) ||
            (filter === "invalid" && !result.valid);

        return matchesSearch && matchesFilter;
    });

    const tableBody = document.getElementById("resultsBody");

    if (!filteredResults.length) {
        tableBody.innerHTML = `
            <tr>
                <td colspan="5">No matching results found.</td>
            </tr>
        `;
        return;
    }

    tableBody.innerHTML = filteredResults.map(result => {
        const info = result.details || {};
        let details = "";

        if (result.type === "CIN") {
            details = `
                Listing: ${escapeHTML(info.listing_status)}<br>
                Industry code: ${escapeHTML(info.industry_code)}<br>
                State: ${escapeHTML(info.state)} (${escapeHTML(info.state_code)})<br>
                Incorporation year: ${escapeHTML(info.incorporation_year)}<br>
                Company type: ${escapeHTML(info.company_type)} (${escapeHTML(info.company_type_code)})<br>
                Registration number: ${escapeHTML(info.registration_number)}

                ${(result.warnings || []).length > 0
                    ? `<p class="warning">Warnings: ${result.warnings.map(escapeHTML).join(" ")}</p>`
                    : ""}
            `;
        } else if (result.type === "LLPIN") {
            details = escapeHTML(info.entity_type);
        } else {
            details = escapeHTML(info.message);
        }

        return `
            <tr>
                <td>${escapeHTML(result.identifier)}</td>
                <td>${escapeHTML(result.type)}</td>
                <td class="${result.valid ? "valid" : "invalid"}">
                    ${escapeHTML(result.status)}
                </td>
                <td>${details}</td>
                <td>${result.duplicate ? "Yes" : "No"}</td>
            </tr>
        `;
    }).join("");
}

validateBtn.addEventListener("click", async function () {
    const identifiers = identifiersInput.value
        .split(/\r?\n/)
        .map(item => item.trim())
        .filter(item => item !== "");

    if (!identifiers.length) {
        resultsDiv.innerHTML = "<p>Please enter at least one identifier.</p>";
        return;
    }

    validateBtn.disabled = true;
    validateBtn.textContent = "Validating...";

    try {
        const response = await fetch("/validate", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ identifiers })
        });

        const data = await response.json();
        console.log("Validation response:", data);

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Validation failed.");
        }

        latestResults = data.results;

        resultsDiv.innerHTML = `
            <h3>Validation Summary</h3>
            <p>
                Total: ${data.summary.total} |
                Valid: ${data.summary.valid} |
                Invalid: ${data.summary.invalid} |
                Duplicates: ${data.summary.duplicates}
            </p>

            <div class="results-heading">
                <h3>Validation Results</h3>
                <button id="downloadBtn" type="button">Download CSV</button>
            </div>

            <div class="results-controls">
                <input type="text" id="searchResults"
                    placeholder="Search identifier...">

                <select id="statusFilter">
                    <option value="all">All results</option>
                    <option value="valid">Valid only</option>
                    <option value="invalid">Invalid only</option>
                </select>
            </div>

            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Identifier</th>
                            <th>Type</th>
                            <th>Status</th>
                            <th>Details</th>
                            <th>Duplicate</th>
                        </tr>
                    </thead>
                    <tbody id="resultsBody"></tbody>
                </table>
            </div>

            <p class="result-note">${escapeHTML(data.verification_note)}</p>
        `;

        document.getElementById("downloadBtn")
            .addEventListener("click", downloadCSV);

        document.getElementById("searchResults")
            .addEventListener("input", renderRows);

        document.getElementById("statusFilter")
            .addEventListener("change", renderRows);

        renderRows();

    } catch (error) {
        latestResults = [];
        resultsDiv.innerHTML =
            `<p class="invalid">Error: ${escapeHTML(error.message)}</p>`;
    } finally {
        validateBtn.disabled = false;
        validateBtn.textContent = "Validate";
    }
});

updateInputCount();
