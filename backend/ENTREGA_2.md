# 2ª Entrega — Permissões nos recursos da API e testes automatizados

**Aluno:** Victor Ricardo Batista de Araújo — ADS
**Versão do sistema:** 2.8.0

Objetivo: aplicar permissões aos recursos da API e iniciar a implementação dos
testes automatizados.

## Requisitos mínimos

| # | Requisito | Situação | Onde ver |
|---|---|:-:|---|
| 1 | Manter os requisitos da 1ª parcial funcionando | ✅ | `tests/test_parcial1_api.py` (33 testes, as 10 regras de negócio) e `backtest_resultado.txt` (70/70) |
| 2 | Pelo menos dois perfis com permissões distintas | ✅ | 3 perfis: participante, professor e admin — `app/services/access_control.py` |
| 3 | Implementar a matriz de permissões da 1ª unidade | ✅ | `ROLE_PERMISSIONS` em `access_control.py`, usada pelas rotas via `require_permission` |
| 4 | Controle de acesso em pelo menos 4 endpoints | ✅ | 23 endpoints protegidos (tabela na seção 3 do `MATRIZ_PERMISSOES.md`) |
| 5 | Impedir operações incompatíveis com o perfil | ✅ | aluno não cria curso/evento, não marca presença, não vê relatório, não vira admin... |
| 6 | Restringir acesso aos próprios recursos | ✅ | `app/services/permissions.py` + `tests/test_recursos_proprios.py` |
| 7 | Diferenciar 401 e 403 | ✅ | `app/core/deps.py` + `tests/test_401_vs_403.py` |
| 8 | Ambiente de testes com Pytest | ✅ | `pytest.ini`, `tests/conftest.py` (fixtures e banco temporário) |
| 9 | Pelo menos 8 testes (autenticação, autorização e funcionalidades) | ✅ | **227 testes** — ver tabela abaixo |
| 10 | Demonstrar a execução dos testes | ✅ | `evidencias/pytest_resultado.txt` (saída do `pytest -v`) |

## Evidências obrigatórias

| Evidência | Arquivo |
|---|---|
| GitHub atualizado | repositório + `.github/workflows/testes.yml` (roda o `pytest -v` a cada push, aba *Actions*) |
| Matriz de permissões com os endpoints protegidos | [`MATRIZ_PERMISSOES.md`](MATRIZ_PERMISSOES.md) |
| Requisições com acessos permitidos e negados | [`evidencias/requisicoes_permitidas_e_negadas.md`](evidencias/requisicoes_permitidas_e_negadas.md) e [`requisicoes.http`](requisicoes.http) para demonstrar ao vivo |
| Estrutura da pasta `tests/` | seção abaixo |
| Resultado do `pytest -v` | [`evidencias/pytest_resultado.txt`](evidencias/pytest_resultado.txt) |

## Estrutura da pasta `tests/`

```text
tests/
├── __init__.py
├── conftest.py                    # banco temporário + fixtures (client, usuarios, headers, evento...)
├── base.py                        # classe base dos testes da 1ª parcial (estilo unittest)
│
├── test_autenticacao.py           # login, token inválido/expirado/revogado, conta desativada  (13)
├── test_matriz_permissoes.py      # cada célula da matriz vira um teste (parametrize)          (127)
├── test_401_vs_403.py             # mesmo endpoint: sem token, perfil errado, perfil certo      (7)
├── test_recursos_proprios.py      # participante/professor só mexem no que é deles             (15)
├── test_funcionalidades.py        # fluxo evento → inscrição → presença → certificado, usuários (8)
├── test_entrega2.py               # primeiros testes da 2ª entrega                              (10)
│
├── test_parcial1_api.py           # 1ª parcial: rotas e as 10 regras de negócio                 (33)
├── test_refinamentos.py           # filtros de usuários e relatório                             (2)
├── test_seguranca_senha_token.py  # hash PBKDF2 e JWT (unitários)                               (8)
├── test_seguranca_jwt.py          # jti único e matriz explícita                                (2)
└── test_banco_expandido.py        # tabelas do modelo acadêmico                                  (2)
```

Distribuição por assunto:

| Assunto | Testes |
|---|---:|
| Autenticação (login, token, 401) | 13 + 8 + 2 |
| Autorização (matriz, 401 x 403, recursos próprios) | 127 + 7 + 15 + 10 |
| Funcionalidades da API (regras de negócio, fluxos, consultas) | 33 + 8 + 2 + 2 |
| **Total** | **227** |

## Como rodar

```bash
pip install -r requirements.txt
pytest -v                     # todos os testes
pytest -v tests/test_matriz_permissoes.py   # só a matriz
pytest -v -k "401"            # só os testes com 401 no nome
python gerar_evidencias.py    # regenera a pasta evidencias/
```

Os testes usam um banco SQLite temporário configurado no `tests/conftest.py`, então
não mexem no `eventos.db` da apresentação.

## O que mudou em relação à 1ª parcial

1. **Matriz ligada ao código.** Antes o `ROLE_PERMISSIONS` existia mas nenhuma rota
   usava. Agora as rotas usam `Depends(require_permission(Permission.X))`.
2. **Bug corrigido: conta desativada.** Várias rotas só validavam o token e não olhavam
   se a conta ainda estava ativa. Agora todas passam por `get_current_user` → 401.
3. **Professor restrito aos próprios eventos.** Antes o professor via todas as inscrições
   do sistema e podia cancelar inscrição de qualquer evento. Agora só as dos eventos
   em que é responsável.
4. **Novos endpoints:** `PATCH /usuarios/{id}`, `DELETE /usuarios/{id}`,
   `PATCH /usuarios/{id}/reativar`, `GET /auth/permissoes` e `GET /auth/matriz`.
5. **Troca de senha com senha atual errada** passou de 401 para 400 (o usuário está
   logado, só errou o campo; 401 faria o front achar que a sessão caiu).
6. **Testes** mudaram de `app/tests/` para `tests/` na raiz, com `conftest.py` e
   `pytest.ini`. Passaram de 57 para 227.
