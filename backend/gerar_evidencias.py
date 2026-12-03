"""Gera as evidências da 2ª entrega na pasta `evidencias/`.

    python gerar_evidencias.py

O que ele faz:
1. cria um banco TEMPORÁRIO com os mesmos dados de demonstração do eventos.db
   (o banco da apresentação não é alterado);
2. faz login com as contas de demonstração (admin, professores e alunos);
3. dispara requisições permitidas e negadas e grava o resultado em
   `evidencias/requisicoes_permitidas_e_negadas.md`;
4. roda `pytest -v` e grava a saída em `evidencias/pytest_resultado.txt`.

Usei o TestClient do FastAPI, que faz as mesmas requisições HTTP que o Swagger
faria, só que sem precisar deixar o servidor rodando em outro terminal.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PASTA = ROOT / "evidencias"

banco_temporario = Path(tempfile.gettempdir()) / "eventos_evidencias.sqlite3"
os.environ["EVENTOS_DB_PATH"] = str(banco_temporario)
os.environ["EVENTOS_PASSWORD_ITERATIONS"] = "1000"

from fastapi.testclient import TestClient  # noqa: E402

from api_certificados_coding.backend.app.database.seed import populate_database  # noqa: E402
from api_certificados_coding.backend.app.main import app  # noqa: E402

API = "/api/v1"

CONTAS = {
    "admin": ("victor.araujo@faculdade.edu", "admin123"),
    "professor": ("carla.mendes@faculdade.edu", "prof123"),
    "outro_professor": ("rafael.souza@faculdade.edu", "prof123"),
    "aluno": ("ana.ribeiro@aluno.faculdade.edu", "aluno123"),
    "outro_aluno": ("bruno.ferreira@aluno.faculdade.edu", "aluno123"),
}

NOMES = {
    "anonimo": "Sem token",
    "admin": "Admin (Victor)",
    "professor": "Professora (Carla)",
    "outro_professor": "Outro professor (Rafael)",
    "aluno": "Aluna (Ana)",
    "outro_aluno": "Outro aluno (Bruno)",
}


def resumo_corpo(resposta) -> str:
    """Pega só um pedaço da resposta para caber na tabela."""
    if resposta.status_code == 204 or not resposta.content:
        return "(sem corpo)"
    try:
        dados = resposta.json()
    except ValueError:
        return resposta.text[:80]
    if isinstance(dados, dict) and "detail" in dados:
        detalhe = dados["detail"]
        return detalhe if isinstance(detalhe, str) else json.dumps(detalhe, ensure_ascii=False)[:90]
    if isinstance(dados, list):
        return f"lista com {len(dados)} item(ns)"
    for chave in ("title", "name", "email", "attended", "certificate_id", "total_usuarios", "status"):
        if isinstance(dados, dict) and chave in dados:
            return f"{chave}: {dados[chave]}"
    return json.dumps(dados, ensure_ascii=False)[:90]


def main() -> int:
    if banco_temporario.exists():
        banco_temporario.unlink()
    populate_database(force=True)
    PASTA.mkdir(exist_ok=True)

    linhas: list[dict] = []
    with TestClient(app) as client:
        ids, headers = {}, {"anonimo": {}}
        for perfil, (email, senha) in CONTAS.items():
            resposta = client.post(f"{API}/auth/login", json={"email": email, "password": senha})
            resposta.raise_for_status()
            headers[perfil] = {"Authorization": f"Bearer {resposta.json()['access_token']}"}
            ids[perfil] = resposta.json()["user"]["id"]

        inicio = (datetime.now(timezone.utc) + timedelta(days=7)).replace(microsecond=0)
        evento = client.post(f"{API}/eventos", headers=headers["professor"], json={
            "title": "Oficina de Testes com Pytest", "description": "Evento das evidências.",
            "start_at": inicio.isoformat(), "location": "Laboratório 4", "capacity": 30,
            "duration_hours": 3, "responsible_id": ids["professor"], "course_id": 1,
        }).json()
        evento_livre = client.post(f"{API}/eventos", headers=headers["professor"], json={
            "title": "Evento sem inscritos", "description": "Usado para testar exclusão.",
            "start_at": inicio.isoformat(), "location": "Sala 12", "capacity": 10,
            "duration_hours": 2, "responsible_id": ids["professor"], "course_id": 1,
        }).json()
        inscricao = client.post(f"{API}/inscricoes", headers=headers["aluno"], json={
            "user_id": ids["aluno"], "event_id": evento["id"]
        }).json()

        def chamar(grupo, descricao, perfil, metodo, rota, corpo=None, esperado=None):
            resposta = client.request(metodo, API + rota, headers=headers[perfil], json=corpo)
            linhas.append({
                "grupo": grupo, "descricao": descricao, "perfil": NOMES[perfil],
                "requisicao": f"{metodo} {API}{rota}", "corpo": corpo,
                "status": resposta.status_code, "esperado": esperado,
                "resposta": resumo_corpo(resposta),
            })

        ev, livre, insc = evento["id"], evento_livre["id"], inscricao["id"]
        novo_curso = {"name": "Ciência de Dados", "code": "CD"}
        novo_prof = {"name": "Prof. Evidência", "email": "prof.evidencia@faculdade.edu",
                     "password": "senha123", "role": "professor"}

        g = "1. Autenticação (401)"
        chamar(g, "Sem token", "anonimo", "GET", "/auth/me", esperado=401)
        client_headers_invalido = {"Authorization": "Bearer token.invalido.aqui"}
        resposta = client.get(f"{API}/auth/me", headers=client_headers_invalido)
        linhas.append({"grupo": g, "descricao": "Token adulterado", "perfil": "Token inválido",
                       "requisicao": f"GET {API}/auth/me", "corpo": None,
                       "status": resposta.status_code, "esperado": 401,
                       "resposta": resumo_corpo(resposta)})
        chamar(g, "Token válido", "aluno", "GET", "/auth/me", esperado=200)

        g = "2. Cursos"
        chamar(g, "Aluno tenta cadastrar curso", "aluno", "POST", "/cursos", novo_curso, 403)
        chamar(g, "Professora cadastra curso", "professor", "POST", "/cursos", novo_curso, 201)

        g = "3. Eventos"
        corpo_evento = {"title": "Palestra indevida", "description": "x", "start_at": inicio.isoformat(),
                        "location": "Sala 1", "capacity": 5, "duration_hours": 1,
                        "responsible_id": ids["aluno"]}
        chamar(g, "Aluno tenta criar evento", "aluno", "POST", "/eventos", corpo_evento, 403)
        chamar(g, "Outro professor edita evento que não é dele", "outro_professor",
               "PATCH", f"/eventos/{ev}", {"location": "Sala 99"}, 403)
        chamar(g, "Professora responsável edita o próprio evento", "professor",
               "PATCH", f"/eventos/{ev}", {"location": "Laboratório 5"}, 200)
        chamar(g, "Aluno tenta excluir evento", "aluno", "DELETE", f"/eventos/{livre}", esperado=403)
        chamar(g, "Admin exclui evento sem inscritos", "admin", "DELETE", f"/eventos/{livre}", esperado=204)

        g = "4. Inscrições e recursos próprios"
        chamar(g, "Aluno tenta inscrever outra pessoa", "aluno", "POST", "/inscricoes",
               {"user_id": ids["outro_aluno"], "event_id": ev}, 403)
        chamar(g, "Outro aluno tenta ver inscrições da Ana", "outro_aluno", "GET",
               f"/inscricoes?user_id={ids['aluno']}", esperado=403)
        chamar(g, "Outro aluno tenta cancelar inscrição da Ana", "outro_aluno", "POST",
               f"/inscricoes/{insc}/cancelar", esperado=403)
        chamar(g, "Outro professor tenta ver inscritos do evento da Carla", "outro_professor",
               "GET", f"/inscricoes?event_id={ev}", esperado=403)
        chamar(g, "Professora vê inscritos do próprio evento", "professor", "GET",
               f"/inscricoes?event_id={ev}", esperado=200)

        g = "5. Presença e certificado"
        chamar(g, "Aluna tenta marcar a própria presença", "aluno", "PATCH",
               f"/inscricoes/{insc}/presenca", {"attended": True}, 403)
        chamar(g, "Outro professor tenta marcar presença", "outro_professor", "PATCH",
               f"/inscricoes/{insc}/presenca", {"attended": True}, 403)
        chamar(g, "Professora responsável marca presença", "professor", "PATCH",
               f"/inscricoes/{insc}/presenca", {"attended": True}, 200)
        chamar(g, "Outro aluno tenta emitir certificado da Ana", "outro_aluno", "GET",
               f"/inscricoes/{insc}/certificado", esperado=403)
        chamar(g, "Aluna emite o próprio certificado", "aluno", "GET",
               f"/inscricoes/{insc}/certificado", esperado=200)

        g = "6. Usuários"
        chamar(g, "Cadastro de professor sem login", "anonimo", "POST", "/usuarios", novo_prof, 401)
        chamar(g, "Aluno tenta cadastrar professor", "aluno", "POST", "/usuarios", novo_prof, 403)
        chamar(g, "Admin cadastra professor", "admin", "POST", "/usuarios", novo_prof, 201)
        chamar(g, "Aluno tenta virar admin", "aluno", "PATCH", f"/usuarios/{ids['aluno']}",
               {"role": "admin"}, 403)
        chamar(g, "Aluno consulta outro usuário", "aluno", "GET", f"/usuarios/{ids['outro_aluno']}",
               esperado=403)
        chamar(g, "Aluno consulta o próprio usuário", "aluno", "GET", f"/usuarios/{ids['aluno']}",
               esperado=200)
        chamar(g, "Professor tenta desativar aluno", "professor", "DELETE",
               f"/usuarios/{ids['outro_aluno']}", esperado=403)
        chamar(g, "Admin desativa aluno", "admin", "DELETE", f"/usuarios/{ids['outro_aluno']}",
               esperado=200)
        chamar(g, "Aluno desativado usa o token antigo", "outro_aluno", "GET", "/auth/me",
               esperado=401)

        g = "7. Relatórios"
        chamar(g, "Professora tenta ver relatório geral", "professor", "GET",
               "/relatorios/resumo", esperado=403)
        chamar(g, "Admin vê relatório geral", "admin", "GET", "/relatorios/resumo", esperado=200)

    ok = all(linha["status"] == linha["esperado"] for linha in linhas)
    escrever_markdown(linhas)
    print(f"{len(linhas)} requisições registradas em evidencias/requisicoes_permitidas_e_negadas.md")
    print("Todas com o status esperado." if ok else "ATENÇÃO: alguma requisição fugiu do esperado!")

    print("Rodando pytest -v ...")
    saida = subprocess.run(
        [sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True,
    )
    (PASTA / "pytest_resultado.txt").write_text(saida.stdout + saida.stderr, encoding="utf-8")
    print(saida.stdout.strip().splitlines()[-1])
    banco_temporario.unlink(missing_ok=True)
    return 0 if ok and saida.returncode == 0 else 1


def escrever_markdown(linhas: list[dict]) -> None:
    gerado = datetime.now().strftime("%d/%m/%Y %H:%M")
    partes = [
        "# Evidências: requisições permitidas e negadas",
        "",
        f"Gerado automaticamente por `python gerar_evidencias.py` em {gerado}, usando as",
        "contas de demonstração do seed (ver README). Legenda: ✅ permitido, ⛔ negado.",
        "",
        "- **401** = não autenticado (sem token, token inválido ou conta desativada)",
        "- **403** = autenticado, mas sem permissão para a operação",
        "",
    ]
    grupo_atual = None
    for linha in linhas:
        if linha["grupo"] != grupo_atual:
            grupo_atual = linha["grupo"]
            partes += ["", f"## {grupo_atual}", "",
                       "| | Cenário | Quem | Requisição | Status | Resposta |",
                       "|---|---|---|---|---:|---|"]
        icone = "✅" if linha["status"] < 400 else "⛔"
        confere = "" if linha["status"] == linha["esperado"] else " ⚠️"
        resposta = str(linha["resposta"]).replace("|", "/")
        partes.append(
            f"| {icone} | {linha['descricao']} | {linha['perfil']} | `{linha['requisicao']}` "
            f"| **{linha['status']}**{confere} | {resposta} |"
        )
    total = len(linhas)
    negadas = sum(1 for linha in linhas if linha["status"] >= 400)
    partes += ["", "---", "",
               f"Total: {total} requisições ({total - negadas} permitidas, {negadas} negadas)."]
    (PASTA / "requisicoes_permitidas_e_negadas.md").write_text("\n".join(partes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
