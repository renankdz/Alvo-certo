export interface Lead {
    id?: string;
    nome_empresa: string;
    segmento: string;
    cidade: string;
    estado: string;
    cnpj?: string;
    razao_social?: string;
    nome_fantasia?: string;
    cnae?: string;
    porte?: string;
    situacao_cadastral?: string;
    telefone?: string;
    email?: string;
    site?: string;
    endereco?: string;
    score?: number;
    score_final?: number;
    prioridade?: string;
    qualidade_contato?: string;
    status?: string;
    fonte?: string;
    motivos?: string[];
}

export interface LeadListResponse {
    total: number;
    items: Lead[];
}

export interface ProspectFilters {
    uf: string;
    cidade: string;
    segmento?: string;
    limite: number;
    score_minimo: number;
}
