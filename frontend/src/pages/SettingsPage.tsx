import { useState } from "react";

export function SettingsPage() {
    const [settings, setSettings] = useState({
        theme: "dark",
        emailNotifications: true,
        resultsPerPage: 20,
        autoSave: true,
    });

    const handleThemeChange = (theme: string) => {
        setSettings({ ...settings, theme });
        // Aplicar tema globalmente
        if (theme === "light") {
            document.documentElement.style.colorScheme = "light";
        } else {
            document.documentElement.style.colorScheme = "dark";
        }
    };

    const handleSave = () => {
        localStorage.setItem("appSettings", JSON.stringify(settings));
        alert("Configurações salvas com sucesso!");
    };

    return (
        <div className="page-section">
            <h2>Configurações</h2>

            <div className="settings-container">
                <section className="settings-section">
                    <h3>Aparência</h3>
                    <label>
                        Tema:
                        <select value={settings.theme} onChange={(e) => handleThemeChange(e.target.value)}>
                            <option value="dark">Escuro</option>
                            <option value="light">Claro</option>
                            <option value="auto">Automático</option>
                        </select>
                    </label>
                </section>

                <section className="settings-section">
                    <h3>Notificações</h3>
                    <label>
                        <input
                            type="checkbox"
                            checked={settings.emailNotifications}
                            onChange={(e) => setSettings({ ...settings, emailNotifications: e.target.checked })}
                        />
                        Receber notificações por email
                    </label>
                </section>

                <section className="settings-section">
                    <h3>Exibição</h3>
                    <label>
                        Resultados por página:
                        <select value={settings.resultsPerPage} onChange={(e) => setSettings({ ...settings, resultsPerPage: Number(e.target.value) })}>
                            <option value={10}>10</option>
                            <option value={20}>20</option>
                            <option value={50}>50</option>
                            <option value={100}>100</option>
                        </select>
                    </label>
                </section>

                <section className="settings-section">
                    <h3>Comportamento</h3>
                    <label>
                        <input
                            type="checkbox"
                            checked={settings.autoSave}
                            onChange={(e) => setSettings({ ...settings, autoSave: e.target.checked })}
                        />
                        Salvar automaticamente
                    </label>
                </section>

                <div className="settings-actions">
                    <button onClick={handleSave}>Salvar Configurações</button>
                    <button className="secondary-button">Restaurar Padrões</button>
                </div>
            </div>
        </div>
    );
}
