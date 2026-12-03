# Sistema de Eventos Acadêmicos

**Aluno:** Victor Ricardo, Julio César, Rayanne França, Marlon Lúcio e Lucas Gabriel França
**Curso:** Análise e Desenvolvimento de Sistemas (ADS)
**Versão:** 2.8.0 (2ª entrega: matriz de permissões aplicada nas rotas + testes com Pytest)

> Documentos da 2ª entrega: [ENTREGA_2.md](ENTREGA_2.md) (checklist dos requisitos),
> [MATRIZ_PERMISSOES.md](MATRIZ_PERMISSOES.md) e a pasta [evidencias/](evidencias/).

---

## Sobre o projeto

API em FastAPI para gerenciar **usuários**, **cursos**, **eventos**, **inscrições**,
**presença**, **certificados** e relatórios administrativos. O banco é o SQLite (arquivo `eventos.db`, criado
automaticamente) e não precisa instalar servidor de banco.

O modelo também representa departamentos, campi, salas, categorias, tags,
sessões, palestrantes, histórico de inscrições, presença por sessão,
certificados verificáveis, lista de espera, notificações, avaliações,
pré-requisitos de cursos e permissões persistidas.

Nesta versão o projeto foi organizado em camadas, ganhou **login com senha**,
hash PBKDF2, JWT, departamento no perfil, filtros administrativos, relatório geral, banco de demonstração
ampliado e um guia de funcionamento para facilitar a apresentação.

---

## Como iniciar (pronto para rodar)

Extraia o ZIP, abra o terminal **dentro da pasta do projeto** e rode:

```bash
python executar.py
```

Pronto. O script faz tudo sozinho:

1. cria o ambiente virtual (`.venv`)
2. instala as dependências
3. gera a chave JWT em `.env`
4. prepara o banco SQLite com dados de demonstração
5. sobe o servidor em **http://127.0.0.1:8000**

Depois abra no navegador: **http://127.0.0.1:8000/docs**

Login de demonstração:

| Perfil        | E-mail                         | Senha    |
|---------------|--------------------------------|----------|
| Admin         | victor.araujo@faculdade.edu    | admin123 |
| Professor     | carla.mendes@faculdade.edu     | prof123  |
| Participante  | (vários no seed)               | aluno123 |

No Swagger clique em **Authorize**, cole só o `access_token` do login e teste as rotas.

**Windows:** também pode dar dois cliques em `executar.bat`.  
**Linux/macOS:** `chmod +x executar.sh && ./executar.sh`

Na primeira execução precisa de internet (só para o `pip install`).  
Nas próximas sobe bem mais rápido. Para parar: `Ctrl+C`.

### Execução manual (se preferir)

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python popular_banco.py            # cria as tabelas e os dados de exemplo
uvicorn main:app --reload
```

---

## Checklist para entregar ao professor

- Entregar o ZIP completo, mantendo o arquivo `eventos.db`.
- Executar `python executar.py` ou abrir `executar.bat`.
- Abrir `/docs` no navegador.
- Testar o login com `victor.araujo@faculdade.edu` e `admin123`.
- Clicar em **Authorize** no Swagger e colar o token recebido.
- Mostrar `GET /api/v1/dashboard` e `GET /api/v1/relatorios/resumo`.
- Rodar `pytest -v` e mostrar os 227 testes passando.
- Mostrar um acesso negado: login como aluno e `GET /api/v1/relatorios/resumo` (403).
- Usar [COMO_FUNCIONA.md](COMO_FUNCIONA.md) como roteiro de apresentação.

---
## Estrutura de pastas

```text
app/
├── api/v1/routers/           # um arquivo de rotas por assunto
│   ├── auth.py
│   ├── cursos.py
│   ├── dashboard.py          # resumo do usuário logado
│   ├── eventos.py
│   ├── info.py
│   ├── inscricoes.py
│   └── usuarios.py
├── core/
│   ├── config.py             # configurações (banco, token, paginação...)
│   ├── security.py           # hash de senha e token de acesso
│   └── deps.py               # quem está logado (401) e require_permission (403)
├── models/
│   └── entities.py           # User, Course, Event, Registration
├── schemas/                  # validação de entrada/saída (Pydantic)
│   ├── auth.py
│   ├── course.py
│   ├── event.py
│   ├── registration.py
│   └── user.py
├── services/                 # regras de negócio
│   ├── auth_service.py
│   ├── course_service.py
│   ├── access_control.py     # matriz de permissões (RBAC)
│   ├── errors.py
│   ├── event_service.py
│   ├── permissions.py        # regras de "dono do recurso"
│   ├── registration_service.py
│   └── user_service.py
├── repositories/             # somente SQL
│   ├── course_repository.py
│   ├── event_repository.py
│   ├── registration_repository.py
│   ├── user_repository.py
│   └── catalog_repository.py # métricas do modelo acadêmico expandido
├── database/
│   ├── converters.py         # conversão de datas (UTC)
│   ├── schema.py
│   ├── schema.sql            # criação das tabelas
│   ├── seed.py               # dados de exemplo
│   └── session.py            # conexão e transações
└── main.py                   # cria a aplicação FastAPI

tests/                        # testes automatizados (Pytest) - ver ENTREGA_2.md
├── conftest.py               # banco temporário e fixtures
├── test_autenticacao.py
├── test_matriz_permissoes.py
├── test_401_vs_403.py
├── test_recursos_proprios.py
├── test_funcionalidades.py
└── ...                       # testes da 1ª parcial
evidencias/                   # saída do pytest -v e requisições permitidas/negadas

main.py                       # atalho para "uvicorn main:app"
pytest.ini                    # configuração do pytest
requisicoes.http              # requisições prontas para demonstrar (REST Client)
gerar_evidencias.py           # gera a pasta evidencias/
COMO_FUNCIONA.md              # guia completo de uso e arquitetura
popular_banco.py              # popula o banco pela linha de comando
backtest_api.py               # testa a API rodando, por HTTP
```

**O caminho de um pedido:** `router` → `service` (regra de negócio) → `repository`
(SQL) → `database`. Cada camada só conversa com a de baixo, o que deixa o código
fácil de achar e de corrigir.

---

## Autenticação

1. Faça o cadastro em `POST /api/v1/usuarios` (nome, e-mail, senha e, se
   quiser, o curso). O cadastro público cria participante; professor e admin
   só podem ser criados por um administrador autenticado.
2. Faça login em `POST /api/v1/auth/login` e copie o `access_token`.
3. No Swagger, clique em **Authorize**, cole somente o `access_token` (sem o
   prefixo `Bearer `) e confirme.
4. `GET /api/v1/auth/me` mostra quem está logado.

Os endpoints estão agrupados por assunto e os principais formulários já vêm com
payloads de exemplo. Para começar, faça login e use **Try it out** após autorizar a sessão; as consultas
de cursos e eventos continuam públicas.

Exemplo com `curl`:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"victor.araujo@faculdade.edu","password":"admin123"}' \
  | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

curl -s http://127.0.0.1:8000/api/v1/eventos -H "Authorization: Bearer $TOKEN"
```

> **Segurança:** as rotas protegidas aceitam exclusivamente `Authorization: Bearer <token>`;
> enviar apenas um identificador de usuário não autentica a requisição e retorna 401.

O token pode ser invalidado em `POST /api/v1/auth/logout`. O sistema persiste
apenas o `jti`, nunca o JWT completo, registra ações importantes em `audit_logs`
e bloqueia temporariamente novas tentativas após cinco falhas consecutivas para
o mesmo e-mail.

---

## Usuários e senhas do banco de exemplo

Criados pelo `popular_banco.py`. Todos já podem ser usados no login:

| Perfil | E-mail | Senha |
|---|---|---|
| admin | `victor.araujo@faculdade.edu` | `admin123` |
| professor (coordenadora ADS) | `carla.mendes@faculdade.edu` | `prof123` |
| professor (ADS) | `rafael.souza@faculdade.edu` | `prof123` |
| professor (CC) | `juliana.lima@faculdade.edu` | `prof123` |
| professor (REDES) | `marcos.prado@faculdade.edu` | `prof123` |
| professor (SI) | `patricia.andrade@faculdade.edu` | `prof123` |
| participante | `ana.ribeiro@aluno.faculdade.edu` | `aluno123` |
| participante | `bruno.ferreira@aluno.faculdade.edu` | `aluno123` |
| participante | `camila.rocha@aluno.faculdade.edu` | `aluno123` |
| participante | `diego.santos@aluno.faculdade.edu` | `aluno123` |
| participante | `eduarda.alves@aluno.faculdade.edu` | `aluno123` |
| participante | `felipe.gomes@aluno.faculdade.edu` | `aluno123` |
| participante | `gabriela.nunes@aluno.faculdade.edu` | `aluno123` |
| participante | `henrique.dias@aluno.faculdade.edu` | `aluno123` |
| participante | `isabela.moraes@aluno.faculdade.edu` | `aluno123` |
| participante | `joao.martins@aluno.faculdade.edu` | `aluno123` |
| participante | `karina.lopes@aluno.faculdade.edu` | `aluno123` |
| participante | `lucas.barbosa@aluno.faculdade.edu` | `aluno123` |
| participante | `mariana.teixeira@aluno.faculdade.edu` | `aluno123` |
| participante | `nathalia.campos@aluno.faculdade.edu` | `aluno123` |


### O que já existe no banco

- **80 usuários** (1 administrador, 9 professores e 70 participantes);
- **8 cursos**, cada um com coordenação acadêmica;
- **22 eventos**, incluindo eventos passados, futuros e institucionais;
- **135 inscrições**, entre ativas e canceladas;
- **35 presenças confirmadas** para testar a emissão de certificados;
- **35 certificados verificáveis**, com código único e hash de validação;
- **5 salas** em **2 campi**, **5 categorias**, **7 tags** e **22 sessões**;
- **135 históricos de inscrição**, **12 avaliações**, **3 notificações**,
  **1 entrada de lista de espera** e **2 pré-requisitos**;
- catálogo RBAC com **3 papéis**, **9 permissões** e associações persistidas
  (geradas a partir da matriz do código).

Os eventos que já terminaram servem justamente para testar presença e
certificado; os futuros servem para testar inscrição e cancelamento.

---

## Rotas

Rotas de apresentação (continuam na raiz, sem versão):

| Método | Rota | O que faz |
|---|---|---|
| GET | `/` | Mensagem de boas-vindas |
| GET | `/sobre` | Dados do projeto |
| GET | `/saudacao/{nome}` | Saudação simples |
| GET | `/health` | Estado da API + resumo do banco |
| GET | `/regras-negocio` | Lista as regras implementadas |

Rotas do sistema (prefixo `/api/v1`):

| Método | Rota | Quem pode |
|---|---|---|
| POST | `/auth/login` | Todos |
| GET | `/auth/matriz` | Todos (matriz de permissões em JSON) |
| POST | `/auth/logout` | Usuário logado; revoga o token atual |
| GET | `/auth/me` | Usuário logado |
| GET | `/auth/permissoes` | Usuário logado (permissões do próprio perfil) |
| POST | `/auth/change-password` | Usuário logado |
| GET | `/dashboard` | Usuário logado (resumo pessoal) |
| GET | `/relatorios/resumo` | Administrador (indicadores gerais do banco) |
| POST | `/usuarios` | Todos para participante; professor/admin somente admin |
| GET | `/usuarios` | Usuário logado; participante vê somente si próprio |
| GET | `/usuarios/{id}` | Usuário logado; participante vê somente si próprio |
| PATCH | `/usuarios/{id}` | Dono ou admin; mudar o perfil só admin |
| DELETE | `/usuarios/{id}` | Admin (desativa a conta) |
| PATCH | `/usuarios/{id}/reativar` | Admin |
| POST | `/cursos` | Admin / Professor |
| GET | `/cursos` | Todos |
| GET | `/cursos/{id}` | Todos |
| POST | `/eventos` | Admin / Professor |
| GET | `/eventos` | Todos (aceita `course_id`, `busca`, `futuros`, `limit`, `offset`) |
| GET | `/eventos/{id}` | Todos |
| PATCH | `/eventos/{id}` | Admin / Professor responsável |
| DELETE | `/eventos/{id}` | Admin / Professor responsável |
| POST | `/inscricoes` | Logado (participante só por si; professor só no evento dele) |
| GET | `/inscricoes` | Logado (participante vê as suas; professor as dos eventos dele) |
| POST | `/inscricoes/{id}/cancelar` | Dono, professor responsável ou admin |
| DELETE | `/inscricoes/{id}` | Admin / Professor responsável |
| PATCH | `/inscricoes/{id}/presenca` | Admin / Professor responsável |
| GET | `/inscricoes/{id}/certificado` | Dono, responsável ou admin |

---

## Regras implementadas

### Regras de negócio (as 10 da atividade)

| Código | Regra | Onde está |
|---|---|---|
| RN01 | Sem inscrição duplicada no mesmo evento | `registration_service.create_registration` + `UNIQUE` na tabela |
| RN02 | Bloqueia inscrição sem vagas | `registration_service.create_registration` |
| RN03 | Só admin/responsável edita e exclui | `services/permissions.py` |
| RN04 | Participante só age nas próprias inscrições | `create_registration`, `cancel_registration` |
| RN05 | Sem evento com data passada | `event_service.create_event` e `update_event` |
| RN06 | Certificado exige inscrição ativa + presença | `registration_service.issue_certificate` |
| RN07 | Evento finalizado não muda dados estruturais | `event_service.update_event` |
| RN08 | E-mail único (ignorando maiúsculas) | `user_service.create_user` + `COLLATE NOCASE` |
| RN09 | Carga horária maior que zero | `schemas/event.py` + `CHECK` na tabela |
| RN10 | Cancelamento com 24h de antecedência | `registration_service.cancel_registration` |

### Regras de segurança (novas)

| Código | Regra |
|---|---|
| RS01 | Login por e-mail e senha; senha gravada só como hash PBKDF2 |
| RS02 | Token de acesso assinado (HMAC-SHA256) com prazo de validade |
| RS03 | Senha com no mínimo 6 caracteres, contendo letra e número |
| RS04 | Participante consulta somente as próprias inscrições |
| RS05 | O hash da senha nunca aparece nas respostas da API |
| RS06 | Departamento é armazenado e retornado no perfil autenticado |
| RS07 | Sem token / token inválido / conta desativada → 401; sem permissão → 403 |
| RS08 | Permissões por perfil seguem a matriz de `access_control.py` (RBAC) |
| RS09 | Professor só gerencia eventos, presenças e inscrições dos eventos que coordena |
| RS10 | Só o administrador cria perfis elevados, altera perfil e desativa contas |

### Regras complementares

| Código | Regra |
|---|---|
| RC01 | Não excluir evento que ainda tem inscrições ativas |
| RC02 | Toda data é gravada em UTC (evita erro de fuso horário) |
| RC03 | Listagens paginadas (`limit`/`offset`) |

---

## Testes

Testes automatizados com **Pytest** (usam um banco temporário, não mexem no `eventos.db`):

```bash
pytest -v
```

Resultado desta entrega: **227 testes aprovados** (a saída completa fica em
[`evidencias/pytest_resultado.txt`](evidencias/pytest_resultado.txt)). Os testes ficam
na pasta `tests/` na raiz:

| Arquivo | O que testa |
|---|---|
| `test_autenticacao.py` | login, bloqueio por tentativas, token inválido/expirado/revogado, conta desativada |
| `test_matriz_permissoes.py` | cada célula da matriz (endpoint × perfil) vira um teste |
| `test_401_vs_403.py` | o mesmo endpoint sem token (401), com perfil errado (403) e com perfil certo |
| `test_recursos_proprios.py` | participante e professor só mexem no que é deles |
| `test_funcionalidades.py` | fluxo completo até o certificado, lotação, gestão de usuários |
| `test_parcial1_api.py` e outros | rotas e regras de negócio da 1ª parcial |

Para gerar de novo as evidências (saída do pytest e a tabela de requisições
permitidas/negadas com as contas de demonstração):

```bash
python gerar_evidencias.py
```

O arquivo [`requisicoes.http`](requisicoes.http) tem as mesmas requisições prontas
para mostrar ao vivo com a extensão REST Client do VS Code.

Backtest com o servidor rodando (conversa por HTTP, como o Swagger faria):

```bash
# terminal 1
python executar.py

# terminal 2
python backtest_api.py
```

Resultado atual: **70/70 verificações aprovadas** (o log fica em
`backtest_resultado.txt`). O backtest cria dados de teste com um sufixo de
tempo, então pode ser executado várias vezes seguidas. Para deixar o banco
limpo de novo:

```bash
python popular_banco.py --recriar
```

---

## Problemas comuns

| Situação | O que fazer |
|---|---|
| `ModuleNotFoundError: fastapi` | Ative o ambiente: `source .venv/bin/activate` |
| Porta 8000 ocupada | `uvicorn main:app --port 8001` |
| Quero o banco limpo de novo | `python popular_banco.py --recriar` |
| Esqueci de logar e recebi 401 | Faça `POST /api/v1/auth/login` e use o token |
| Quero ver os dados | `sqlite3 eventos.db "SELECT * FROM users;"` |
