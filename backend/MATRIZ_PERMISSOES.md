# Matriz de permissões — 2ª entrega

A matriz definida na Primeira Unidade foi implementada no arquivo
[`app/services/access_control.py`](app/services/access_control.py) e é usada de verdade pelas
rotas (dependência `require_permission` em `app/core/deps.py`). O seed do banco também
lê esse arquivo para preencher as tabelas `roles`, `permissions` e `role_permissions`,
então o código, o banco e este documento usam a mesma tabela.

> Para conferir ao vivo: `GET /api/v1/auth/matriz` (pública) mostra a matriz em JSON e
> `GET /api/v1/auth/permissoes` mostra as permissões do usuário logado.

## 1. Perfis

| Perfil | Quem é | Resumo do que pode |
|---|---|---|
| `participante` | Aluno | Consulta cursos/eventos, se inscreve, cancela e emite certificado **das próprias inscrições** e edita o próprio cadastro. |
| `professor` | Docente | Tudo do participante + cadastra cursos e eventos, consulta usuários e **gerencia somente os eventos em que é responsável** (editar, excluir, presença, inscritos). |
| `admin` | Secretaria | Tudo. Único que cria professor/admin, altera perfil, desativa contas e vê o relatório geral. |

## 2. Permissões por perfil

| Permissão | Para que serve | Participante | Professor | Admin |
|---|---|:-:|:-:|:-:|
| `view_public` | Consultar cursos e eventos | ✅ | ✅ | ✅ |
| `manage_own_registration` | Fazer, consultar e cancelar as próprias inscrições | ✅ | ✅ | ✅ |
| `view_users` | Consultar cadastro de outros usuários | ❌ | ✅ | ✅ |
| `manage_events` | Cadastrar eventos | ❌ | ✅ | ✅ |
| `manage_own_events` | Editar/excluir eventos sob sua responsabilidade | ❌ | ✅ ¹ | ✅ |
| `control_attendance` | Confirmar presença / excluir inscrição | ❌ | ✅ ¹ | ✅ |
| `manage_courses` | Cadastrar cursos | ❌ | ✅ | ✅ |
| `manage_users` | Criar perfis elevados, alterar perfil, desativar/reativar | ❌ | ❌ | ✅ |
| `view_reports` | Relatório geral do sistema | ❌ | ❌ | ✅ |

¹ Somente nos eventos em que ele é o `responsible_id` (checado no service).

## 3. Endpoints protegidos

Legenda: ✅ permitido · **401** sem autenticação · **403** sem permissão ·
🔒 *próprio* = só no recurso que é dele.

| # | Endpoint | Permissão exigida | Sem token | Participante | Professor | Admin |
|---|---|---|:-:|:-:|:-:|:-:|
| 1 | `GET /auth/me` | logado | **401** | ✅ | ✅ | ✅ |
| 2 | `GET /auth/permissoes` | logado | **401** | ✅ | ✅ | ✅ |
| 3 | `POST /auth/logout` | logado | **401** | ✅ | ✅ | ✅ |
| 4 | `POST /auth/change-password` | logado | **401** | ✅ | ✅ | ✅ |
| 5 | `GET /dashboard` | logado | **401** | ✅ | ✅ | ✅ |
| 6 | `POST /usuarios` (role = participante) | — (público) | ✅ | ✅ | ✅ | ✅ |
| 7 | `POST /usuarios` (role = professor/admin) | `manage_users` | **401** | **403** | **403** | ✅ |
| 8 | `GET /usuarios` | logado / `view_users` | **401** | 🔒 só ele mesmo | ✅ | ✅ (+ inativos) |
| 9 | `GET /usuarios/{id}` | `view_users` ou próprio | **401** | 🔒 próprio (outro = **403**) | ✅ | ✅ |
| 10 | `PATCH /usuarios/{id}` | próprio; `role` = `manage_users` | **401** | 🔒 próprio, sem `role` | 🔒 próprio, sem `role` | ✅ |
| 11 | `DELETE /usuarios/{id}` (desativa) | `manage_users` | **401** | **403** | **403** | ✅ |
| 12 | `PATCH /usuarios/{id}/reativar` | `manage_users` | **401** | **403** | **403** | ✅ |
| 13 | `POST /cursos` | `manage_courses` | **401** | **403** | ✅ | ✅ |
| 14 | `POST /eventos` | `manage_events` | **401** | **403** | ✅ | ✅ |
| 15 | `PATCH /eventos/{id}` | `manage_own_events` | **401** | **403** | 🔒 responsável (outro = **403**) | ✅ |
| 16 | `DELETE /eventos/{id}` | `manage_own_events` | **401** | **403** | 🔒 responsável (outro = **403**) | ✅ |
| 17 | `POST /inscricoes` | `manage_own_registration` | **401** | 🔒 só ele mesmo | 🔒 ele mesmo ou alunos no evento dele | ✅ |
| 18 | `GET /inscricoes` | `manage_own_registration` | **401** | 🔒 só as dele | 🔒 as dele + dos eventos dele | ✅ |
| 19 | `POST /inscricoes/{id}/cancelar` | dono / responsável | **401** | 🔒 só a dele | 🔒 eventos dele | ✅ |
| 20 | `PATCH /inscricoes/{id}/presenca` | `control_attendance` | **401** | **403** | 🔒 responsável | ✅ |
| 21 | `DELETE /inscricoes/{id}` | `control_attendance` | **401** | **403** | 🔒 responsável | ✅ |
| 22 | `GET /inscricoes/{id}/certificado` | dono / responsável | **401** | 🔒 só a dele | 🔒 eventos dele | ✅ |
| 23 | `GET /relatorios/resumo` | `view_reports` | **401** | **403** | **403** | ✅ |

Rotas **públicas** (sem token): `POST /auth/login`, `GET /auth/matriz`, `GET /cursos`,
`GET /cursos/{id}`, `GET /eventos`, `GET /eventos/{id}` e as rotas de apresentação
(`/`, `/sobre`, `/health`, `/regras-negocio`).

## 4. 401 x 403

| Situação | Código | Exemplo |
|---|:-:|---|
| Não mandou o cabeçalho `Authorization` | **401** | `GET /auth/me` sem nada |
| Mandou `Basic` em vez de `Bearer` | **401** | |
| Token com assinatura errada ou expirado | **401** | token adulterado |
| Token revogado no logout | **401** | usar o token depois de `POST /auth/logout` |
| Usuário do token foi desativado ou não existe | **401** | aluno desativado pelo admin |
| Logado, mas o perfil não tem a permissão | **403** | aluno em `GET /relatorios/resumo` |
| Logado, tem a permissão, mas o recurso é de outra pessoa | **403** | professor editando evento do colega |

Toda resposta 401 vem com o cabeçalho `WWW-Authenticate: Bearer`. A 403 não, porque
fazer login de novo não resolveria.

A ordem das checagens garante a diferença: primeiro `get_current_user` (pode dar 401),
depois `require_permission` (pode dar 403), e por último o service confere o dono do
recurso (pode dar 403). Uma requisição com token inválido nunca chega a receber 403.

## 5. Onde cada coisa está no código

| Arquivo | O que faz |
|---|---|
| `app/services/access_control.py` | Matriz `ROLE_PERMISSIONS` (perfil → permissões) |
| `app/core/deps.py` | `get_current_user` (401) e `require_permission(...)` (403) |
| `app/services/permissions.py` | Regras de dono: `can_register_for`, `can_manage_registration`, `require_event_manager` |
| `app/services/registration_service.py` | Aplica as regras de dono nas inscrições, presença e certificado |
| `app/services/event_service.py` | Professor só edita/exclui evento em que é responsável |
| `app/services/user_service.py` | Só admin altera `role`; ninguém edita cadastro alheio |
| `app/api/v1/routers/*.py` | Cada rota declara a permissão que exige |

## 6. Testes que comprovam a matriz

- `tests/test_matriz_permissoes.py` — cada célula da tabela da seção 3 vira um teste
  (20 endpoints × 6 perfis = 120 casos), além de conferir que o código, o banco e
  este documento têm a mesma matriz.
- `tests/test_401_vs_403.py` — mesmo endpoint sem token (401), com perfil errado (403)
  e com perfil certo (2xx).
- `tests/test_recursos_proprios.py` — restrições de "só o que é seu".
- `evidencias/requisicoes_permitidas_e_negadas.md` — requisições reais com as contas
  de demonstração.
