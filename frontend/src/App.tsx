import { FormEvent, useMemo, useState } from "react";
import { ProspectFilters } from "./types";
import { ProspectionPage } from "./pages/ProspectionPage";
import { SavedLeadsPage } from "./pages/SavedLeadsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { SettingsPage } from "./pages/SettingsPage";
import { UsersPage } from "./pages/UsersPage";
import { loginUser, setStoredToken, getStoredToken as getApiStoredToken, clearStoredToken } from "./services/api";

function getStoredToken() {
    return getApiStoredToken();
}

const tabs = [
    { key: "dashboard", label: "Dashboard" },
    { key: "prospection", label: "Prospecção" },
    { key: "saved", label: "Leads salvos" },
    { key: "users", label: "Usuários" },
    { key: "settings", label: "Configurações" },
] as const;

type TabKey = (typeof tabs)[number]["key"];

type LoginState = {
    email: string;
    password: string;
};

export default function App() {
    const [selectedTab, setSelectedTab] = useState<TabKey>("prospection");
    const [isLoggedIn, setIsLoggedIn] = useState<boolean>(Boolean(getStoredToken()));
    const [loginState, setLoginState] = useState<LoginState>({
        email: "",
        password: "",
    });
    const [loginError, setLoginError] = useState<string>("");

    const initialFilters: ProspectFilters = {
        uf: "MG",
        cidade: "Contagem",
        segmento: "industria",
        limite: 20,
        score_minimo: 40,
    };

    const selectedComponent = useMemo(() => {
        if (selectedTab === "saved") {
            return <SavedLeadsPage />;
        }
        if (selectedTab === "dashboard") {
            return <DashboardPage />;
        }

        return <ProspectionPage initialFilters={initialFilters} />;
    }, [selectedTab]);

    const handleLogin = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        setLoginError("");

        try {
            const response = await loginUser(loginState.email, loginState.password);
            setStoredToken(response.access_token);
            setIsLoggedIn(true);
            setLoginState({ email: "", password: "" });
        } catch (error) {
            setLoginError("Falha no login. Verifique email e senha.");
        }
    };

    const handleLogout = () => {
        clearStoredToken();
        setIsLoggedIn(false);
    };

    if (!isLoggedIn) {
        return (
            <div className="app-shell">
                <header className="app-header">
                    <div className="brand">
                        <span className="brand-mark">AC</span>
                        <div>
                            <h1>Alvo Certo</h1>
                            <p>Entre para acessar prospecção e leads salvos.</p>
                        </div>
                    </div>
                </header>
                <main className="app-main">
                    <section className="panel login-panel">
                        <h2>Login</h2>
                        <form onSubmit={handleLogin}>
                            <label>
                                Email
                                <input
                                    type="email"
                                    value={loginState.email}
                                    onChange={(e) => setLoginState({ ...loginState, email: e.target.value })}
                                    required
                                />
                            </label>
                            <label>
                                Senha
                                <input
                                    type="password"
                                    value={loginState.password}
                                    onChange={(e) => setLoginState({ ...loginState, password: e.target.value })}
                                    required
                                />
                            </label>
                            <button type="submit">Entrar</button>
                            {loginError && <p className="error-message">{loginError}</p>}
                        </form>
                    </section>
                </main>
                <footer className="app-footer">
                    <p>API backend esperada em <strong>http://localhost:8000</strong></p>
                </footer>
            </div>
        );
    }

    return (
        <div className="app-shell">
            <header className="app-header">
                <div className="brand">
                    <span className="brand-mark">AC</span>
                    <div>
                        <h1>Alvo Certo</h1>
                        <p>Pesquisa de prospects logísticos com pontuação e prioridade.</p>
                    </div>
                </div>
                <button className="logout-button" onClick={handleLogout}>
                    Sair
                </button>
            </header>

            <main className="app-main">
                <section className="panel">
                    <div className="tabs" role="tablist">
                        {tabs.map((tab) => (
                            <button
                                key={tab.key}
                                type="button"
                                className={tab.key === selectedTab ? "tab-button active" : "tab-button"}
                                aria-selected={tab.key === selectedTab}
                                onClick={() => setSelectedTab(tab.key)}
                            >
                                {tab.label}
                            </button>
                        ))}
                    </div>

                    <div className="page-content" aria-live="polite">
                        {selectedComponent}
                    </div>
                </section>
            </main>

            <footer className="app-footer">
                <p>API backend esperada em <strong>http://localhost:8000</strong></p>
            </footer>
        </div>
    );
}
