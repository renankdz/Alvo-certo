import type { Lead } from "../types";

interface LeadCardProps {
    lead: Lead;
    onSave?: () => void;
    saving?: boolean;
}

export function LeadCard({ lead, onSave, saving }: LeadCardProps) {
    return (
        <article className="lead-card">
            <header>
                <div>
                    <h3>{lead.nome_empresa}</h3>
                    <p className="meta-text">{lead.segmento} · {lead.cidade} / {lead.estado}</p>
                </div>
                <span className="badge">{lead.prioridade || "—"}</span>
            </header>

            <div className="lead-body">
                <p><strong>Score:</strong> {lead.score_final ?? 0}</p>
                <p><strong>CNPJ:</strong> {lead.cnpj || "—"}</p>
                <p><strong>Contato:</strong> {lead.email || lead.telefone || "Sem contato"}</p>
                <p><strong>Site:</strong> {lead.site || "—"}</p>
                <p><strong>Origem:</strong> {lead.origem || lead.fonte || "—"}</p>
            </div>

            {onSave ? (
                <div className="lead-actions">
                    <button className="secondary-button" type="button" onClick={onSave} disabled={saving}>
                        {saving ? "Salvando..." : "Salvar"}
                    </button>
                </div>
            ) : null}
        </article>
    );
}
