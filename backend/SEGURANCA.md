# Segurança e arquitetura — Unifacil 2.8.0

Este projeto mantém uma arquitetura simples de faculdade, mas separada em camadas:

`router → service → repository → SQLite`

As rotas cuidam do HTTP, os services concentram regras de negócio, os repositories
concentram SQL e o domínio fica nos modelos e schemas. A aplicação não depende de
ORM ou de um servidor de banco externo.

## Banco acadêmico expandido

Além das tabelas originais, o SQLite possui cadastros normalizados de
departamentos, campi, salas, categorias, tags e sessões. A operação de eventos
também possui palestrantes, histórico de status de inscrição, presença por
sessão, certificados com código único, lista de espera, notificações, avaliações
e pré-requisitos de cursos. As colunas antigas (`events.location` e
`registrations.attended`) continuam presentes para manter compatibilidade com a
API da atividade.

O endpoint público `/health` apresenta contagens do catálogo expandido e
indicadores de eventos sem expor dados sensíveis.

## Autenticação

- Senhas são armazenadas com PBKDF2-HMAC-SHA256, salt aleatório e comparação em
  tempo constante.
- O JWT é HS256, possui `sub`, `iat`, `exp`, `jti` e `role`.
- A role do token é apenas informativa: as permissões reais continuam sendo
  consultadas no banco.
- `POST /api/v1/auth/logout` grava somente o `jti` em `revoked_tokens`.
- Tokens revogados são rejeitados antes de carregar o usuário.
- Toda rota protegida carrega o usuário do banco a cada requisição: se a conta foi
  desativada, o token antigo passa a receber 401 na hora.

## Controle de acesso

A matriz principal fica em `app/services/access_control.py` e associa cada papel a
permissões explícitas. Regras de propriedade permanecem nos services; por exemplo,
um professor pode gerenciar somente eventos sob sua responsabilidade.

| Papel | Escopo resumido |
|---|---|
| participante | consultar conteúdo e administrar as próprias inscrições |
| professor | conteúdo, eventos e presença dentro do escopo de responsável |
| admin | gestão completa, usuários, cursos e relatórios |

As rotas usam `Depends(require_permission(Permission.X))`, então a matriz não é só
documentação: se uma permissão for removida do perfil, a rota passa a devolver 403.
Detalhes e a lista dos endpoints protegidos em [MATRIZ_PERMISSOES.md](MATRIZ_PERMISSOES.md).

## Proteções adicionais

- Cinco falhas consecutivas de login para o mesmo e-mail geram bloqueio de 15
  minutos em `login_attempts`.
- `audit_logs` registra sucesso/falha de login, emissão de token e logout, sem
  guardar senhas ou tokens completos.
- SQLite usa foreign keys, WAL, timeout de bloqueio, índices e constraints CHECK.
- A API retorna headers contra MIME sniffing, clickjacking, uso indevido de
  recursos, exposição de referência e execução de scripts fora da política.
- A chave `EVENTOS_SECRET_KEY` deve ser longa e aleatória fora do ambiente local.

## Demonstração rápida

```bash
python executar.py
# abrir http://127.0.0.1:8000/docs
# POST /api/v1/auth/login
# usar Authorization: Bearer <access_token>
# POST /api/v1/auth/logout
```

A suíte automatizada (227 testes) pode ser executada com `pytest -v`.
