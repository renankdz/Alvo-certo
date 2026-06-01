import { useEffect, useState } from "react";
import { fetchSavedLeads } from "../services/api";
import type { Lead } from "../types";
import { LeadCard } from "../components/LeadCard";

export function SavedLeadsPage() {
    const [leads, setLeads] = useState<Lead[]>([]);
    const [status, setStatus] = useState("Carregando leads salvos...");
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const load = async () => {
            try {
                const result = await fetchSavedLeads();
                setLeads(result);
                setStatus(result.length === 0 ? "Nenhum lead salvo encontrado." : "Leads salvos carregados com sucesso.");
            } catch (error) {
                setStatus(error instanceof Error ? error.message : "Erro ao carregar os leads salvos.");
            } finally {
                setLoading(false);
            }
        };

        load();
    }, []);

    return (
        <div className="page-section">
            <div className="card">
                <div className="panel-header">
                    <h2>Leads salvos</h2>
                    <p>Os leads salvos são carregados diretamente da API.</p>
                </div>
            </div>

            <div className="status-panel">{status}</div>
            <div className="leads-list">
                {loading ? <p>Carregando...</p> : leads.map((lead) => <LeadCard key={lead.id} lead={lead} />)}
            </div>
        </div>
    );
}
