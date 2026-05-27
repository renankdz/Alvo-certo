# Security Checklist

- [ ] Autenticação e autorização
- [ ] Proteção contra injeção de SQL
- [ ] Verificação de entrada de dados
- [ ] Rate limiting e logging
 
Decisões obrigatórias para o Alvo Certo

- Senhas: nunca armazenar em texto puro. Use `argon2id` (argon2-cffi) ou `bcrypt`.
- Tokens de API: armazenar apenas em variáveis de ambiente ou em secret manager (não no banco nem em código).
- Banco em produção: backups criptografados e com rotação de chaves.
- Logs: nunca gravar tokens, senhas, cookies ou cabeçalhos `Authorization`. Use filtros para mascarar dados sensíveis antes de gravar.
- Exportação (CSV/JSON): exigir permissão (role) e registrar auditoria para cada exportação.
- Histórico de ações: manter `lead_events` com usuário, tipo de evento e diferença antiga/nova (auditoria imutável sempre que possível).

Referência
- Use OWASP ASVS como base para transformar estes requisitos em verificações concretas (autenticação, autorização, criptografia, logging, validação de entrada, configuração segura).

