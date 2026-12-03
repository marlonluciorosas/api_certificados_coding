# Histórico de versões

## v2.8.0 — 2ª entrega (permissões e testes)

- Matriz `ROLE_PERMISSIONS` passou a ser usada pelas rotas com
  `Depends(require_permission(...))`; nova permissão `view_users`.
- Corrigido: rotas que só validavam o token aceitavam conta desativada. Agora todas
  usam `get_current_user` e respondem 401.
- Professor só vê/cancela inscrições e só inscreve alunos nos eventos que coordena.
- Novos endpoints: `PATCH /usuarios/{id}`, `DELETE /usuarios/{id}` (desativa),
  `PATCH /usuarios/{id}/reativar`, `GET /auth/permissoes`, `GET /auth/matriz`.
- Senha atual errada na troca de senha: 401 → 400.
- Seed lê a matriz do código para preencher `roles`/`permissions`/`role_permissions`.
- Testes movidos para `tests/` na raiz com `conftest.py` e `pytest.ini`; 57 → 227 testes.
- Pasta `evidencias/`, `gerar_evidencias.py`, `requisicoes.http` e GitHub Actions.

## v2.6.0 / v2.7.0 — autenticação e banco expandido

Trabalho de faculdade aprimorado com foco em autenticação, banco e organização.

### Autenticação e segurança

- Hash de senha com **PBKDF2-HMAC-SHA256** (salt aleatório + 120.000 iterações).
- Comparação em tempo constante (`hmac.compare_digest`) na verificação.
- JWT **implementado à mão** (HS256), sem biblioteca externa de JWT:
  - claims: `sub`, `iat`, `exp`, `jti` e `role`
  - validação de assinatura, algoritmo, expiração e emissão no futuro
- Login bloqueia contas com `is_active = 0` (mesma mensagem genérica).
- Novo endpoint: `POST /api/v1/auth/change-password` (exige senha atual).
- Token inválido / conta desativada → 401 com `WWW-Authenticate: Bearer`.
- Logout com revogação persistida por `jti`, sem guardar o JWT completo.
- Bloqueio de brute force: cinco falhas bloqueiam o e-mail por 15 minutos.
- Auditoria de login, logout, emissão de token e falhas em `audit_logs`.
- Headers HTTP defensivos e CSP compatível com o Swagger.
- Matriz declarativa de permissões em `app/services/access_control.py`.

### Banco de dados

- Colunas novas em `users`:
  - `is_active` (soft delete / desativação)
  - `updated_at`
- Migração leve automática em `init_db()` (ALTER TABLE se a coluna não existir).
- Índices adicionais: `idx_users_role_active`, `idx_events_start`.
- PRAGMAs: `journal_mode=WAL`, `synchronous=NORMAL`, `busy_timeout`.
- FOREIGN KEYS e CHECKs mantidos.
- Novas tabelas: `revoked_tokens`, `audit_logs` e `login_attempts`.
- Modelo acadêmico expandido com `academic_departments`, `campuses`, `venues`,
  `event_categories`, `event_tags`, `event_sessions` e `event_speakers`.
- Operação acadêmica detalhada com `registration_history`, `attendance_records`,
  `certificates`, `waitlist_entries`, `notifications` e `event_feedback`.
- Relacionamento entre cursos com `course_prerequisites`.
- RBAC persistido em `roles`, `permissions` e `role_permissions`, espelhando a
  matriz de autorização da aplicação.
- Seed idempotente com 80 usuários, 8 cursos, 22 eventos e dados relacionados.

### Código e arquitetura

- Camadas preservadas (router → service → repository → database).
- `User` e `Registration` com campos extras sem quebrar consultas.
- Mensagens de erro de negócio centralizadas em `ServiceError`.
- Versão da API: **2.6.0**.

### Como rodar localmente

```bash
python executar.py
# ou
python popular_banco.py
uvicorn main:app --reload
```

Abrir: http://127.0.0.1:8000/docs  
Login demo: `victor.araujo@faculdade.edu` / `admin123`

### Observação para a apresentação

Tudo continua 100% local (SQLite + venv). As melhorias de segurança e banco
foram feitas de forma didática, sem depender de bibliotecas pesadas de JWT
ou ORM, para deixar claro o funcionamento interno de hash e token.
