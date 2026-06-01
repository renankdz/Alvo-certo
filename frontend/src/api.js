const apiBaseUrl = "http://localhost:8000";

async function requestJson(path, params = {}, options = {}) {
    const { method = "GET", body } = options;
    const url = new URL(`${apiBaseUrl}${path}`);

    if (method === "GET") {
        Object.entries(params).forEach(([key, value]) => {
            if (value !== undefined && value !== null && value !== "") {
                url.searchParams.append(key, value);
            }
        });
    }

    const response = await fetch(url.toString(), {
        method,
        headers: body ? { "Content-Type": "application/json" } : undefined,
        body: body ? JSON.stringify(body) : undefined,
    });
    if (!response.ok) {
        const text = await response.text();
        throw new Error(`${response.status} - ${text || response.statusText}`);
    }

    return response.json();
}

export function getProspects(filters) {
    return requestJson("/prospection/", filters);
}

export function getSavedLeads(params = {}) {
    return requestJson("/leads/", params).then((data) => data.items ?? []);
}

export function saveLead(lead) {
    return requestJson("/leads/", {}, { method: "POST", body: lead });
}
