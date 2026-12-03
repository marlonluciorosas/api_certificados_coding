"""Pacote principal do Sistema de Eventos Acadêmicos.

Organização das pastas:

    app/api       -> rotas HTTP versionadas
    app/core      -> configurações, segurança e dependências
    app/models    -> modelos de domínio (User, Course, Event, Registration)
    app/schemas   -> validação de entrada/saída (Pydantic)
    app/services  -> regras de negócio
    app/repositories -> consultas SQL
    app/database  -> conexão, tabelas e dados de exemplo

Os testes ficam fora do pacote, na pasta tests/ da raiz.
"""

__version__ = "2.8.0"
