# Evidências: requisições permitidas e negadas

Gerado automaticamente por `python gerar_evidencias.py` em 25/11/2026 19:07, usando as
contas de demonstração do seed (ver README). Legenda: ✅ permitido, ⛔ negado.

- **401** = não autenticado (sem token, token inválido ou conta desativada)
- **403** = autenticado, mas sem permissão para a operação


## 1. Autenticação (401)

| | Cenário | Quem | Requisição | Status | Resposta |
|---|---|---|---|---:|---|
| ⛔ | Sem token | Sem token | `GET /api/v1/auth/me` | **401** | Autenticação obrigatória. Envie Authorization: Bearer <token>. |
| ⛔ | Token adulterado | Token inválido | `GET /api/v1/auth/me` | **401** | Assinatura do token não confere. |
| ✅ | Token válido | Aluna (Ana) | `GET /api/v1/auth/me` | **200** | name: Ana Paula Ribeiro |

## 2. Cursos

| | Cenário | Quem | Requisição | Status | Resposta |
|---|---|---|---|---:|---|
| ⛔ | Aluno tenta cadastrar curso | Aluna (Ana) | `POST /api/v1/cursos` | **403** | O perfil 'participante' não tem a permissão 'manage_courses'. |
| ✅ | Professora cadastra curso | Professora (Carla) | `POST /api/v1/cursos` | **201** | name: Ciência de Dados |

## 3. Eventos

| | Cenário | Quem | Requisição | Status | Resposta |
|---|---|---|---|---:|---|
| ⛔ | Aluno tenta criar evento | Aluna (Ana) | `POST /api/v1/eventos` | **403** | O perfil 'participante' não tem a permissão 'manage_events'. |
| ⛔ | Outro professor edita evento que não é dele | Outro professor (Rafael) | `PATCH /api/v1/eventos/23` | **403** | A operação exige perfil Administrador ou Professor responsável pelo evento. |
| ✅ | Professora responsável edita o próprio evento | Professora (Carla) | `PATCH /api/v1/eventos/23` | **200** | title: Oficina de Testes com Pytest |
| ⛔ | Aluno tenta excluir evento | Aluna (Ana) | `DELETE /api/v1/eventos/24` | **403** | O perfil 'participante' não tem a permissão 'manage_own_events'. |
| ✅ | Admin exclui evento sem inscritos | Admin (Victor) | `DELETE /api/v1/eventos/24` | **204** | (sem corpo) |

## 4. Inscrições e recursos próprios

| | Cenário | Quem | Requisição | Status | Resposta |
|---|---|---|---|---:|---|
| ⛔ | Aluno tenta inscrever outra pessoa | Aluna (Ana) | `POST /api/v1/inscricoes` | **403** | Você só pode fazer a própria inscrição (ou inscrever alunos nos eventos sob sua responsabilidade). |
| ⛔ | Outro aluno tenta ver inscrições da Ana | Outro aluno (Bruno) | `GET /api/v1/inscricoes?user_id=7` | **403** | Participante só pode consultar as próprias inscrições. |
| ⛔ | Outro aluno tenta cancelar inscrição da Ana | Outro aluno (Bruno) | `POST /api/v1/inscricoes/136/cancelar` | **403** | Só o dono da inscrição, o professor responsável ou um Administrador pode cancelar esta inscrição. |
| ⛔ | Outro professor tenta ver inscritos do evento da Carla | Outro professor (Rafael) | `GET /api/v1/inscricoes?event_id=23` | **403** | Professor só consulta inscrições dos eventos sob sua responsabilidade. |
| ✅ | Professora vê inscritos do próprio evento | Professora (Carla) | `GET /api/v1/inscricoes?event_id=23` | **200** | lista com 1 item(ns) |

## 5. Presença e certificado

| | Cenário | Quem | Requisição | Status | Resposta |
|---|---|---|---|---:|---|
| ⛔ | Aluna tenta marcar a própria presença | Aluna (Ana) | `PATCH /api/v1/inscricoes/136/presenca` | **403** | O perfil 'participante' não tem a permissão 'control_attendance'. |
| ⛔ | Outro professor tenta marcar presença | Outro professor (Rafael) | `PATCH /api/v1/inscricoes/136/presenca` | **403** | A operação exige perfil Administrador ou Professor responsável pelo evento. |
| ✅ | Professora responsável marca presença | Professora (Carla) | `PATCH /api/v1/inscricoes/136/presenca` | **200** | attended: True |
| ⛔ | Outro aluno tenta emitir certificado da Ana | Outro aluno (Bruno) | `GET /api/v1/inscricoes/136/certificado` | **403** | Somente o participante, o responsável pelo evento ou um Administrador pode emitir o certificado. |
| ✅ | Aluna emite o próprio certificado | Aluna (Ana) | `GET /api/v1/inscricoes/136/certificado` | **200** | certificate_id: CERT-0023-0007-000136 |

## 6. Usuários

| | Cenário | Quem | Requisição | Status | Resposta |
|---|---|---|---|---:|---|
| ⛔ | Cadastro de professor sem login | Sem token | `POST /api/v1/usuarios` | **401** | Faça login como administrador para criar este perfil. |
| ⛔ | Aluno tenta cadastrar professor | Aluna (Ana) | `POST /api/v1/usuarios` | **403** | Somente administradores podem criar professores ou admins. |
| ✅ | Admin cadastra professor | Admin (Victor) | `POST /api/v1/usuarios` | **201** | name: Prof. Evidência |
| ⛔ | Aluno tenta virar admin | Aluna (Ana) | `PATCH /api/v1/usuarios/7` | **403** | Somente administradores podem alterar o perfil de um usuário. |
| ⛔ | Aluno consulta outro usuário | Aluna (Ana) | `GET /api/v1/usuarios/8` | **403** | Participante só pode consultar o próprio usuário. |
| ✅ | Aluno consulta o próprio usuário | Aluna (Ana) | `GET /api/v1/usuarios/7` | **200** | name: Ana Paula Ribeiro |
| ⛔ | Professor tenta desativar aluno | Professora (Carla) | `DELETE /api/v1/usuarios/8` | **403** | O perfil 'professor' não tem a permissão 'manage_users'. |
| ✅ | Admin desativa aluno | Admin (Victor) | `DELETE /api/v1/usuarios/8` | **200** | name: Bruno Ferreira |
| ⛔ | Aluno desativado usa o token antigo | Outro aluno (Bruno) | `GET /api/v1/auth/me` | **401** | Conta desativada. Entre em contato com a administração. |

## 7. Relatórios

| | Cenário | Quem | Requisição | Status | Resposta |
|---|---|---|---|---:|---|
| ⛔ | Professora tenta ver relatório geral | Professora (Carla) | `GET /api/v1/relatorios/resumo` | **403** | O perfil 'professor' não tem a permissão 'view_reports'. |
| ✅ | Admin vê relatório geral | Admin (Victor) | `GET /api/v1/relatorios/resumo` | **200** | total_usuarios: 81 |

---

Total: 31 requisições (11 permitidas, 20 negadas).
