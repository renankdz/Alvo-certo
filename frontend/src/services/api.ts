import type { Lead, LeadListResponse, ProspectFilters } from "../types";

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const tokenKey = "alvo_certo_access_token";

export function getStoredToken(): string | null {
    return window.localStorage.getItem(tokenKey);
}

export function setStoredToken(token: string) {
    window.localStorage.setItem(tokenKey, token);
}

export function clearStoredToken() {
    window.localStorage.removeItem(tokenKey);
}

function getAuthHeaders(): Record<string, string> {
    const token = getStoredToken();
    return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const url = path.startsWith('http') ? path : `${apiBaseUrl}${path}`;
    const headers = {
        "Content-Type": "application/json",
        ...getAuthHeaders(),
        ...(options.headers as Record<string, string>),
    };

    const response = await fetch(url, {
        ...options,
        headers,
    });

    if (!response.ok) {
        const text = await response.text();
        throw new Error(`${response.status} - ${text || response.statusText}`);
    }

    return response.json();
}

export async function loginUser(email: string, password: string) {
    const response = await fetch(`${apiBaseUrl}/auth/login`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ email, password }),
    });

    if (!response.ok) {
        const text = await response.text();
        throw new Error(`${response.status} - ${text || response.statusText}`);
    }

    return response.json();
}

export async function fetchProspects(filters: ProspectFilters): Promise<Lead[]> {
    const url = new URL(`${apiBaseUrl}/prospection/`);

    Object.entries(filters).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== "") {
            url.searchParams.append(key, String(value));
        }
    });

    return request<Lead[]>(url.toString());
}

export async function fetchSavedLeads(): Promise<Lead[]> {
    const data = await request<LeadListResponse>("/leads/");
    return data.items;
}

export async function saveLead(lead: Partial<Lead>): Promise<Lead> {
    return request<Lead>("/leads/", {
        method: "POST",
        body: JSON.stringify(lead),
    });
}
