"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const API_URL = API_BASE_URL.endsWith("/api/v1") ? API_BASE_URL : `${API_BASE_URL}/api/v1`;

type Curso = { id: number; name: string; code: string };
type Usuario = { id: number; name: string; email: string; role: string; department: string; course_id?: number | null; course_name?: string | null; is_active: boolean };
type ApiMessage = { detail?: string | Array<{ msg?: string }> };
type UserForm = { name: string; email: string; password: string; role: string; department: string; courseId: string };

const emptyForm: UserForm = { name: "", email: "", password: "", role: "participante", department: "Acadêmico", courseId: "" };

function getToken() {
  if (typeof window === "undefined") return "";
  return localStorage.getItem("access_token") ?? sessionStorage.getItem("access_token") ?? "";
}

function headers(json = false) {
  return { ...(json ? { "Content-Type": "application/json" } : {}), Authorization: `Bearer ${getToken()}` };
}

function messageFrom(data: ApiMessage | null, fallback: string) {
  if (Array.isArray(data?.detail)) return data.detail.map((item) => item.msg).filter(Boolean).join(" ") || fallback;
  return data?.detail || fallback;
}

function roleLabel(role: string) {
  if (role === "admin") return "Administrador";
  if (role === "professor") return "Organizador";
  return "Participante";
}

export default function AdminPage() {
  const router = useRouter();
  const [usuarios, setUsuarios] = useState<Usuario[]>([]);
  const [cursos, setCursos] = useState<Curso[]>([]);
  const [usuarioAtual, setUsuarioAtual] = useState<Usuario | null>(null);
  const [filtro, setFiltro] = useState({ busca: "", role: "", courseId: "", incluirInativos: true });
  const [form, setForm] = useState<UserForm>(emptyForm);
  const [editando, setEditando] = useState<Usuario | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function carregarCursos() {
    const response = await fetch(`${API_URL}/cursos?limit=100`);
    if (response.ok) setCursos(await response.json());
  }

  async function buscarUsuarios(event?: FormEvent) {
    event?.preventDefault();
    setError("");
    const params = new URLSearchParams({ limit: "200", incluir_inativos: String(filtro.incluirInativos) });
    if (filtro.busca.trim().length >= 2) params.set("busca", filtro.busca.trim());
    if (filtro.role) params.set("role", filtro.role);
    if (filtro.courseId) params.set("course_id", filtro.courseId);
    try {
      const response = await fetch(`${API_URL}/usuarios?${params.toString()}`, { headers: headers() });
      const data = await response.json().catch(() => null);
      if (response.status === 401 || response.status === 403) { router.replace("/"); return; }
      if (!response.ok) throw new Error(messageFrom(data, "Não foi possível consultar os usuários."));
      setUsuarios(data);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Não foi possível consultar os usuários.");
    }
  }

  useEffect(() => {
    async function inicializar() {
      const accessToken = getToken();
      if (!accessToken) { router.replace("/"); return; }
      try {
        const response = await fetch(`${API_URL}/auth/me`, { headers: headers() });
        const me = await response.json();
        if (!response.ok || me.role !== "admin") { router.replace("/eventos"); return; }
        setUsuarioAtual(me);
        await carregarCursos();
        await buscarUsuarios();
      } catch {
        setError("Não foi possível carregar a área administrativa.");
      } finally {
        setLoading(false);
      }
    }
    void inicializar();
  }, [router]);

  function updateForm(field: keyof UserForm, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function iniciarEdicao(usuario: Usuario) {
    setEditando(usuario);
    setForm({ name: usuario.name, email: usuario.email, password: "", role: usuario.role, department: usuario.department, courseId: usuario.course_id ? String(usuario.course_id) : "" });
    setMessage("");
    setError("");
  }

  function cancelarEdicao() {
    setEditando(null);
    setForm(emptyForm);
  }

  async function salvarUsuario(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const payload = { name: form.name, email: form.email, password: form.password, role: form.role, department: form.department, course_id: form.courseId ? Number(form.courseId) : null };
      const response = editando
        ? await fetch(`${API_URL}/usuarios/${editando.id}`, { method: "PATCH", headers: headers(true), body: JSON.stringify({ name: form.name, department: form.department, role: form.role, course_id: form.courseId ? Number(form.courseId) : null }) })
        : await fetch(`${API_URL}/usuarios`, { method: "POST", headers: headers(true), body: JSON.stringify(payload) });
      const data = await response.json().catch(() => null);
      if (!response.ok) throw new Error(messageFrom(data, "Não foi possível salvar o usuário."));
      setMessage(editando ? "Usuário atualizado com sucesso." : "Usuário cadastrado com sucesso.");
      cancelarEdicao();
      await buscarUsuarios();
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Não foi possível salvar o usuário.");
    } finally {
      setSaving(false);
    }
  }

  async function alterarAtivo(usuario: Usuario) {
    const confirmar = window.confirm(usuario.is_active ? `Desativar ${usuario.name}?` : `Reativar ${usuario.name}?`);
    if (!confirmar) return;
    const response = usuario.is_active
      ? await fetch(`${API_URL}/usuarios/${usuario.id}`, { method: "DELETE", headers: headers() })
      : await fetch(`${API_URL}/usuarios/${usuario.id}/reativar`, { method: "PATCH", headers: headers() });
    const data = await response.json().catch(() => null);
    if (!response.ok) { setError(messageFrom(data, "Não foi possível alterar o status do usuário.")); return; }
    setMessage(usuario.is_active ? "Usuário desativado." : "Usuário reativado.");
    await buscarUsuarios();
  }

  function sair() {
    localStorage.removeItem("access_token");
    sessionStorage.removeItem("access_token");
    router.replace("/");
  }

  if (loading) return <main className="events-page min-h-screen p-8"><p className="events-feedback">Carregando área administrativa...</p></main>;

  return (
    <main className="events-page min-h-screen px-4 py-6 sm:px-8 lg:px-12">
      <div className="events-content mx-auto max-w-7xl">  
        <header className="events-header mb-8 flex flex-col gap-5 border-b border-slate-200 pb-8 sm:flex-row sm:items-end sm:justify-between">
          <div><p className="login-eyebrow mb-3">CERTIFICA+</p><h1>Administração</h1><p>Gerencie usuários, perfis e vínculos com cursos.</p></div>
          <div className="flex gap-2"><button className="filter-button" type="button" onClick={() => router.push("/eventos")}>Ver catálogo</button><button className="sidebar-logout" type="button" onClick={sair}>Sair</button></div>
        </header>

        <section className="admin-panel mb-8">
          <div className="admin-panel-heading"><div><p className="section-kicker">USUÁRIOS</p><h2>Consultar usuários</h2></div><span className="result-count">{usuarios.length} encontrados</span></div>
          <form className="admin-filters" onSubmit={buscarUsuarios}><input value={filtro.busca} onChange={(event) => setFiltro({ ...filtro, busca: event.target.value })} placeholder="Nome ou e-mail" /><select value={filtro.role} onChange={(event) => setFiltro({ ...filtro, role: event.target.value })}><option value="">Todos os perfis</option><option value="participante">Participantes</option><option value="professor">Organizadores</option><option value="admin">Administradores</option></select><select value={filtro.courseId} onChange={(event) => setFiltro({ ...filtro, courseId: event.target.value })}><option value="">Todos os cursos</option>{cursos.map((curso) => <option key={curso.id} value={curso.id}>{curso.code} — {curso.name}</option>)}</select><label className="admin-checkbox"><input type="checkbox" checked={filtro.incluirInativos} onChange={(event) => setFiltro({ ...filtro, incluirInativos: event.target.checked })} /> Incluir inativos</label><button className="event-button" type="submit">Filtrar</button></form>
        </section>

        <section className="admin-panel mb-8">
          <div className="admin-panel-heading"><div><p className="section-kicker">{editando ? "EDIÇÃO" : "NOVO CADASTRO"}</p><h2>{editando ? "Atualizar usuário" : "Cadastrar usuário"}</h2></div>{editando && <button className="filter-button" type="button" onClick={cancelarEdicao}>Cancelar edição</button>}</div>
          <form className="admin-user-form" onSubmit={salvarUsuario}><label><span>Nome</span><input required minLength={2} value={form.name} onChange={(event) => updateForm("name", event.target.value)} /></label><label><span>E-mail</span><input required type="email" disabled={Boolean(editando)} value={form.email} onChange={(event) => updateForm("email", event.target.value)} /></label>{!editando && <label><span>Senha</span><input required minLength={6} type="password" value={form.password} onChange={(event) => updateForm("password", event.target.value)} /></label>}<label><span>Perfil</span><select value={form.role} onChange={(event) => updateForm("role", event.target.value)}><option value="participante">Participante</option><option value="professor">Organizador</option><option value="admin">Administrador</option></select></label><label><span>Departamento</span><input required value={form.department} onChange={(event) => updateForm("department", event.target.value)} /></label><label><span>Curso</span><select value={form.courseId} onChange={(event) => updateForm("courseId", event.target.value)}><option value="">Sem curso</option>{cursos.map((curso) => <option key={curso.id} value={curso.id}>{curso.code} — {curso.name}</option>)}</select></label><button className="event-button" type="submit" disabled={saving}>{saving ? "Salvando..." : editando ? "Atualizar usuário" : "Cadastrar usuário"}</button></form>
        </section>

        {error && <p className="events-feedback events-error mb-5" role="alert">{error}</p>}{message && <p className="event-status success mb-5" role="status">{message}</p>}
        <section className="admin-panel"><div className="admin-panel-heading"><div><p className="section-kicker">CADASTROS</p><h2>Usuários existentes</h2></div><span className="result-count">Administrador: {usuarioAtual?.name}</span></div><div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Nome</th><th>E-mail</th><th>Perfil</th><th>Curso</th><th>Status</th><th>Ações</th></tr></thead><tbody>{usuarios.map((usuario) => <tr key={usuario.id}><td>{usuario.name}</td><td>{usuario.email}</td><td>{roleLabel(usuario.role)}</td><td>{usuario.course_name ?? "—"}</td><td><span className={usuario.is_active ? "admin-status active" : "admin-status inactive"}>{usuario.is_active ? "Ativo" : "Inativo"}</span></td><td><div className="admin-actions"><button type="button" onClick={() => iniciarEdicao(usuario)}>Editar</button>{usuario.id !== usuarioAtual?.id && <button type="button" onClick={() => alterarAtivo(usuario)}>{usuario.is_active ? "Desativar" : "Reativar"}</button>}</div></td></tr>)}</tbody></table>{usuarios.length === 0 && <p className="events-feedback">Nenhum usuário encontrado.</p>}</div></section>
      </div>
    </main>
  );
}
