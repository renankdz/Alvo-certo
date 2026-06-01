import { useState, useEffect } from "react";

interface Stats {
    totalLeads: number;
    savedLeads: number;
    prospectionRuns: number;
}

export function DashboardPage() {
    const [stats, setStats] = useState<Stats>({
        totalLeads: 0,
        savedLeads: 0,
        prospectionRuns: 0,
    });

    useEffect(() => {
        // Simulando dados de estatísticas
        // Em um cenário real, isso viria da API
        setStats({
            totalLeads: 1250,
            savedLeads: 45,
            prospectionRuns: 12,
        });
    }, []);

    return (
        <div className="page-section">
            <h2>Dashboard</h2>
            <div className="stats-grid">
                <div className="stat-card">
                    <h3>Total de Leads</h3>
                    <p className="stat-value">{stats.totalLeads}</p>
                    <p className="stat-label">Prospects encontrados</p>
                </div>
                <div className="stat-card">
                    <h3>Leads Salvos</h3>
                    <p className="stat-value">{stats.savedLeads}</p>
                    <p className="stat-label">Para seguimento</p>
                </div>
                <div className="stat-card">
                    <h3>Buscas Realizadas</h3>
                    <p className="stat-value">{stats.prospectionRuns}</p>
                    <p className="stat-label">Esta semana</p>
                </div>
            </div>
        </div>
    );
}
