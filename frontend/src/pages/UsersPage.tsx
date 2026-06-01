import { useState } from "react";

interface User {
    id: number;
    name: string;
    email: string;
    role: string;
    lastLogin: string;
    status: "active" | "inactive";
}

export function UsersPage() {
    const [users, setUsers] = useState<User[]>([
        {
            id: 1,
            name: "Administrador",
            email: "comercial@mercam.com.br",
            role: "admin",
            lastLogin: "2026-06-01T18:40:00Z",
            status: "active",
        },
        {
            id: 2,
            name: "Gerente Comercial",
            email: "gerente@mercam.com.br",
            role: "commercial_manager",
            lastLogin: "2026-05-31T15:20:00Z",
            status: "active",
        },
    ]);

    const [showAddForm, setShowAddForm] = useState(false);
    const [newUser, setNewUser] = useState({ name: "", email: "", role: "sales" });

    const handleAddUser = () => {
        const user: User = {
            id: users.length + 1,
            name: newUser.name,
            email: newUser.email,
            role: newUser.role,
            lastLogin: new Date().toISOString(),
            status: "active",
        };
        setUsers([...users, user]);
        setNewUser({ name: "", email: "", role: "sales" });
        setShowAddForm(false);
        alert("Usuário adicionado com sucesso!");
    };

    const handleRemoveUser = (id: number) => {
        if (confirm("Tem certeza que deseja remover este usuário?")) {
            setUsers(users.filter((u) => u.id !== id));
        }
    };

    const formatDate = (date: string) => {
        return new Date(date).toLocaleDateString("pt-BR", { month: "short", day: "2-digit", year: "2-digit", hour: "2-digit", minute: "2-digit" });
    };

    return (
        <div className="page-section">
            <div className="section-header">
                <h2>Gerenciar Usuários</h2>
                <button onClick={() => setShowAddForm(!showAddForm)}>
                    {showAddForm ? "Cancelar" : "+ Novo Usuário"}
                </button>
            </div>

            {showAddForm && (
                <div className="add-user-form">
                    <input
                        type="text"
                        placeholder="Nome completo"
                        value={newUser.name}
                        onChange={(e) => setNewUser({ ...newUser, name: e.target.value })}
                    />
                    <input
                        type="email"
                        placeholder="Email"
                        value={newUser.email}
                        onChange={(e) => setNewUser({ ...newUser, email: e.target.value })}
                    />
                    <select value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}>
                        <option value="sales">Vendedor</option>
                        <option value="commercial_manager">Gerente Comercial</option>
                        <option value="read_only">Somente Leitura</option>
                    </select>
                    <button onClick={handleAddUser}>Adicionar Usuário</button>
                </div>
            )}

            <table className="users-table">
                <thead>
                    <tr>
                        <th>Nome</th>
                        <th>Email</th>
                        <th>Função</th>
                        <th>Último Acesso</th>
                        <th>Status</th>
                        <th>Ações</th>
                    </tr>
                </thead>
                <tbody>
                    {users.map((user) => (
                        <tr key={user.id}>
                            <td>{user.name}</td>
                            <td>{user.email}</td>
                            <td>
                                <span className="badge">{user.role}</span>
                            </td>
                            <td>{formatDate(user.lastLogin)}</td>
                            <td>
                                <span className={`status ${user.status}`}>
                                    {user.status === "active" ? "Ativo" : "Inativo"}
                                </span>
                            </td>
                            <td>
                                <button className="small-button">Editar</button>
                                {user.id !== 1 && (
                                    <button className="small-button danger" onClick={() => handleRemoveUser(user.id)}>
                                        Remover
                                    </button>
                                )}
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}
