"""Inicializador oficial do Sistema de Eventos Acadêmicos.

Uso (qualquer sistema com Python 3.10+):

    python executar.py

Na primeira execução:
  1. cria o ambiente virtual local (.venv)
  2. instala as dependências
  3. gera a chave JWT em .env
  4. prepara o banco SQLite com dados de demonstração
  5. sobe o servidor em http://127.0.0.1:8000

Nas próximas vezes reaproveita o que já existe e sobe direto.
Para parar: Ctrl+C
"""
from __future__ import annotations

import os
import platform
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"
ENV_FILE = ROOT / ".env"


def venv_python() -> Path:
    """Retorna o executável Python dentro do ambiente virtual."""
    if platform.system().lower().startswith("win"):
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def run(command: list[str], description: str, step: str) -> None:
    """Executa uma etapa e mostra uma mensagem compreensível em caso de erro."""
    print(f"\n[{step}] {description}...", flush=True)
    try:
        subprocess.run(command, cwd=ROOT, check=True)
    except FileNotFoundError as error:
        print(f"\nPrograma não encontrado: {command[0]}")
        print("Instale o Python 3.10 ou mais recente e tente novamente.")
        raise SystemExit(1) from error
    except subprocess.CalledProcessError as error:
        print(f"\nNão foi possível concluir: {description} (código {error.returncode}).")
        print("Confira a conexão com a internet e as mensagens acima.")
        raise SystemExit(error.returncode) from error


def ensure_environment_file() -> None:
    """Cria uma configuração local somente se o usuário ainda não tiver uma."""
    if ENV_FILE.exists():
        print("      .env já existe (chave JWT local preservada).", flush=True)
        return
    jwt_key = secrets.token_urlsafe(32)
    ENV_FILE.write_text(
        "# Configuração local criada automaticamente pelo executar.py\n"
        f"EVENTOS_SECRET_KEY={jwt_key}\n"
        "EVENTOS_TOKEN_MINUTES=120\n",
        encoding="utf-8",
    )
    print("      configuração local criada em .env", flush=True)


def main() -> None:
    os.chdir(ROOT)
    print("=" * 68)
    print(" SISTEMA DE EVENTOS ACADÊMICOS  ·  v2.5.0")
    print(" Inicialização automática (pronta para apresentar)")
    print("=" * 68)

    # 1) Ambiente virtual
    if not venv_python().exists():
        run(
            [sys.executable, "-m", "venv", str(VENV)],
            "criando o ambiente virtual local (.venv)",
            "1/5",
        )
    else:
        print("\n[1/5] ambiente virtual já existe.", flush=True)

    python = str(venv_python())

    # 2) Dependências
    run(
        [
            python,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "-q",
            "-r",
            str(REQUIREMENTS),
        ],
        "instalando ou conferindo as dependências (FastAPI, Uvicorn...)",
        "2/5",
    )

    # 3) Configuração local + banco
    print("\n[3/5] preparando configuração e banco de dados...", flush=True)
    ensure_environment_file()
    run(
        [python, "-m", "app.database.seed", "--silencioso"],
        "populando o banco com cadastros de demonstração",
        "3/5",
    )

    # 4) Mensagens finais
    port = os.getenv("EVENTOS_PORT", "8000")
    print("\n[4/5] tudo pronto.", flush=True)
    print(f"      porta: {port}", flush=True)

    print("\n[5/5] iniciando o servidor...", flush=True)
    print("-" * 68)
    print(f"  Swagger (teste interativo):  http://127.0.0.1:{port}/docs")
    print(f"  Redoc:                       http://127.0.0.1:{port}/redoc")
    print()
    print("  Login de demonstração:")
    print("    e-mail : victor.araujo@faculdade.edu")
    print("    senha  : admin123")
    print()
    print("  No Swagger: clique em Authorize e cole o access_token do login.")
    print("  Para encerrar o servidor: Ctrl+C")
    print("-" * 68)

    # 5) Sobe o servidor (bloqueia até Ctrl+C)
    subprocess.run(
        [
            python,
            "-m",
            "uvicorn",
            "main:app",
            "--host",
            "127.0.0.1",
            "--port",
            port,
        ],
        cwd=ROOT,
        check=False,
    )


if __name__ == "__main__":
    main()
