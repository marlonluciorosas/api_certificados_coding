"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const API_URL = API_BASE_URL.endsWith("/api/v1") ? API_BASE_URL : `${API_BASE_URL}/api/v1`;

type Usuario = { id: number; name: string; role: string };
type Curso = { id: number; name: string; code: string };
type Evento = {
  id: number;
  title: string;
  description: string;
  start_at: string;
  location: string;
  capacity: number;
  duration_hours: number;
  responsible_id: number;
  course_name?: string | null;
  available_spots: number;
  finished: boolean;
};
type ApiMessage = { detail?: string | Array<{ msg?: string }> };

function token() {
  if (typeof window === "undefined") return "";
  return localStorage.getItem("access_token") ?? sessionStorage.getItem("access_token") ?? "";
}

function authHeaders() {
  return { Authorization: `Bearer ${token()}` };
}

function messageFrom(data: ApiMessage | null, fallback: string) {
  if (Array.isArray(data?.detail)) return data.detail.map((item) => item.msg).filter(Boolean).join(" ") || fallback;
  return data?.detail || fallback;
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("pt-BR", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));
}

export default function OrganizadorPage() {
  const router = useRouter();
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [cursos, setCursos] = useState<Curso[]>([]);
  const [eventos, setEventos] = useState<Evento[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [form, setForm] = useState({ title: "", description: "", startAt: "", location: "", capacity: "", durationHours: "", courseId: "" });

  const meusEventos = useMemo(() => eventos.filter((evento) => evento.responsible_id === usuario?.id), [eventos, usuario]);

  useEffect(() => {
    async function carregar() {
      const accessToken = token();
      if (!accessToken) { router.replace("/"); return; }
      try {
        const [meResponse, coursesResponse, eventsResponse] = await Promise.all([
          fetch(`${API_URL}/auth/me`, { headers: authHeaders() }),
          fetch(`${API_URL}/cursos?limit=100`),
          fetch(`${API_URL}/eventos?limit=100`),
        ]);
        if (meResponse.status === 401) { router.replace("/"); return; }
        const me = await meResponse.json();
        if (me.role !== "professor" && me.role !== "admin") { router.replace("/eventos"); return; }
        setUsuario(me);
        setCursos(await coursesResponse.json());
        setEventos(await eventsResponse.json());
      } catch {
        setError("Não foi possível carregar os dados do organizador.");
      } finally {
        setLoading(false);
      }
    }
    void carregar();
  }, [router]);

  function updateField(field: keyof typeof form, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function criarEvento(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (!usuario || !form.startAt) { setError("Preencha a data e hora do evento."); return; }
    setSaving(true);
    try {
      const response = await fetch(`${API_URL}/eventos`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify({
          title: form.title,
          description: form.description,
          start_at: new Date(form.startAt).toISOString(),
          location: form.location,
          capacity: Number(form.capacity),
          duration_hours: Number(form.durationHours),
          responsible_id: usuario.id,
          course_id: form.courseId ? Number(form.courseId) : null,
        }),
      });
      const data = await response.json().catch(() => null);
      if (!response.ok) throw new Error(messageFrom(data, "Não foi possível criar o evento."));
      setEventos((current) => [data, ...current]);
      setForm({ title: "", description: "", startAt: "", location: "", capacity: "", durationHours: "", courseId: "" });
      setMessage("Evento criado com sucesso.");
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Não foi possível criar o evento.");
    } finally {
      setSaving(false);
    }
  }

  function sair() {
    localStorage.removeItem("access_token");
    sessionStorage.removeItem("access_token");
    router.replace("/");
  }

  if (loading) return <main className="events-page min-h-screen p-8"><p className="events-feedback">Carregando área do organizador...</p></main>;

  return (
    <main className="events-page min-h-screen px-4 py-6 sm:px-8 lg:px-12">
      <div className="events-content mx-auto max-w-6xl">
        <header className="events-header mb-8 flex flex-col gap-5 border-b border-slate-200 pb-8 sm:flex-row sm:items-end sm:justify-between">
          <div><p className="login-eyebrow mb-3">CERTIFICA+</p><h1>Área do organizador</h1><p>Crie e acompanhe os eventos sob sua responsabilidade.</p></div>
          <div className="flex gap-2"><button className="filter-button" type="button" onClick={() => router.push("/eventos")}>Ver catálogo</button><button className="sidebar-logout" type="button" onClick={sair}>Sair</button></div>
        </header>

        <section className="mb-10 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="mb-5">Criar novo evento</h2>
          <form className="grid gap-4 md:grid-cols-2" onSubmit={criarEvento}>
            <label className="grid gap-2 md:col-span-2"><span>Título</span><input required minLength={3} value={form.title} onChange={(event) => updateField("title", event.target.value)} placeholder="Ex.: Workshop de APIs REST" /></label>
            <label className="grid gap-2 md:col-span-2"><span>Descrição</span><textarea value={form.description} onChange={(event) => updateField("description", event.target.value)} placeholder="Explique o que será apresentado no evento." rows={3} /></label>
            <label className="grid gap-2"><span>Data e hora</span><input required type="datetime-local" value={form.startAt} onChange={(event) => updateField("startAt", event.target.value)} /></label>
            <label className="grid gap-2"><span>Local</span><input required minLength={2} value={form.location} onChange={(event) => updateField("location", event.target.value)} placeholder="Auditório principal" /></label>
            <label className="grid gap-2"><span>Vagas</span><input required min={1} type="number" value={form.capacity} onChange={(event) => updateField("capacity", event.target.value)} /></label>
            <label className="grid gap-2"><span>Duração em horas</span><input required min={0.1} step="0.1" type="number" value={form.durationHours} onChange={(event) => updateField("durationHours", event.target.value)} /></label>
            <label className="grid gap-2 md:col-span-2"><span>Curso relacionado</span><select value={form.courseId} onChange={(event) => updateField("courseId", event.target.value)}><option value="">Atividade geral</option>{cursos.map((curso) => <option key={curso.id} value={curso.id}>{curso.code} — {curso.name}</option>)}</select></label>
            {error && <p className="events-error md:col-span-2" role="alert">{error}</p>}
            {message && <p className="event-status success md:col-span-2" role="status">{message}</p>}
            <div className="md:col-span-2"><button className="event-button md:max-w-xs" type="submit" disabled={saving}>{saving ? "Criando..." : "Criar evento"}</button></div>
          </form>
        </section>

        <section><div className="mb-5 flex items-end justify-between"><div><p className="section-kicker">GESTÃO</p><h2>Meus eventos</h2></div><span className="result-count">{meusEventos.length} eventos</span></div>{meusEventos.length === 0 ? <p className="events-feedback">Você ainda não criou eventos.</p> : <div className="events-grid grid gap-5 md:grid-cols-2">{meusEventos.map((evento) => <article className="event-card" key={evento.id}><span className="event-badge open">Evento criado</span><h3>{evento.title}</h3><p className="event-description">{evento.description || "Sem descrição."}</p><div className="event-details"><p>◷ {formatDate(evento.start_at)}</p><p>⌖ {evento.location}</p><p>▣ {evento.available_spots} de {evento.capacity} vagas disponíveis</p></div></article>)}</div>}</section>
      </div>
    </main>
  );
}
