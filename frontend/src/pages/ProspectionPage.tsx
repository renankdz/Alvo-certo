import { useState, type ChangeEvent, type FormEvent } from "react";
import { fetchProspects, saveLead } from "../services/api";
import type { Lead, ProspectFilters } from "../types";
import { LeadCard } from "../components/LeadCard";

interface ProspectionPageProps {
    initialFilters: ProspectFilters;
}

export function ProspectionPage({ initialFilters }: ProspectionPageProps) {
    const [filters, setFilters] = useState<ProspectFilters>(initialFilters);
    const [leads, setLeads] = useState<Lead[]>([]);
    const [status, setStatus] = useState("Use o formulário para buscar prospects");
    const [loading, setLoading] = useState(false);
    const [savingLeadId, setSavingLeadId] = useState<string | null>(null);

    const handleChange = (event: ChangeEvent<HTMLInputElement>) => {
        const { name, value } = event.target;
        setFilters((current) => ({
            ...current,
            [name]: name === "limite" || name === "score_minimo" ? Number(value) : value,
        }));
    };

    const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        setLoading(true);
        setStatus("Buscando prospects...");

        try {
            const result = await fetchProspects(filters);
            setLeads(result);
            setStatus(result.length === 0 ? "Nenhum prospect encontrado para estes filtros." : "Resultados carregados com sucesso.");
        } catch (error) {
            setStatus(error instanceof Error ? error.message : "Erro ao buscar prospects.");
            setLeads([]);
        } finally {
            setLoading(false);
        }
    };

    const handleSaveLead = async (lead: Lead) => {
        setSavingLeadId(lead.id ?? `${lead.nome_empresa}-${lead.cidade}-${lead.estado}`);
        setStatus(`Salvando lead ${lead.nome_empresa}...`);

        try {
            await saveLead({
                nome_empresa: lead.nome_empresa,
                segmento: lead.segmento,
                cidade: lead.cidade,
                estado: lead.estado,
                telefone: lead.telefone,
                email: lead.email,
                site: lead.site,
                cnpj: lead.cnpj,
                razao_social: lead.razao_social,
                nome_fantasia: lead.nome_fantasia,
                cnae: lead.cnae,
                porte: lead.porte,
                situacao_cadastral: lead.situacao_cadastral,
                origem: lead.origem || lead.fonte,
                fonte: lead.fonte || lead.origem,
                score_oportunidade: lead.score_final ?? lead.score ?? 0,
            });
            setStatus(`Lead ${lead.nome_empresa} salva com sucesso.`);
        } catch (error) {
            setStatus(error instanceof Error ? error.message : "Erro ao salvar lead.");
        } finally {
            setSavingLeadId(null);
        }
    };

    return (
        <div className="page-section">
            <div className="card">
                <h2>Buscar leads de prospecção</h2>
                <form className="form-grid" onSubmit={handleSubmit}>
                    <label>
                        UF
                        <input name="uf" value={filters.uf} onChange={handleChange} maxLength={2} required />
                    </label>
                    <label>
                        Cidade
                        <input name="cidade" value={filters.cidade} onChange={handleChange} required />
                    </label>
                    <label>
                        Segmento
                        <input name="segmento" value={filters.segmento} onChange={handleChange} />
                    </label>
                    <label>
                        Limite
                        <input name="limite" type="number" min={1} max={100} value={filters.limite} onChange={handleChange} />
                    </label>
                    <label>
                        Score mínimo
                        <input name="score_minimo" type="number" min={0} max={100} value={filters.score_minimo} onChange={handleChange} />
                    </label>
                    <div className="form-actions">
                        <button type="submit" disabled={loading}>
                            {loading ? "Buscando..." : "Buscar"}
                        </button>
                    </div>
                </form>
            </div>

            <div className="page-section">
                <div className="status-panel">{status}</div>
                <div className="leads-list">
                    {leads.map((lead, index) => (
                        <LeadCard
                            key={lead.id ?? `${lead.nome_empresa}-${lead.cidade}-${index}`}
                            lead={lead}
                            onSave={() => handleSaveLead(lead)}
                            saving={savingLeadId === (lead.id ?? `${lead.nome_empresa}-${lead.cidade}-${lead.estado}`)}
                        />
                    ))}
                </div>
            </div>
        </div>
    );
}
