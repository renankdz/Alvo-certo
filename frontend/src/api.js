const apiBaseUrl = "http://localhost:8000";

async function requestJson(path, params = {}) {
    const url = new URL(`${apiBaseUrl}${path}`);
    Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== "") {
            url.searchParams.append(key, value);
        }
    });

    const response = await fetch(url.toString());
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
    return requestJson("/leads/", params);
}
