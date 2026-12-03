"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../../components/ui/alert-dialog";

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const API_URL = API_BASE_URL.endsWith("/api/v1") ? API_BASE_URL : `${API_BASE_URL}/api/v1`;
type Curso = { id: number; name: string; code: string; coordinator_name?: string | null; events_count: number };
type Evento = { id: number; title: string; description: string; start_at: string; location: string; capacity: number; available_spots: number; course_id?: number | null; course_name?: string | null; finished: boolean };
type Usuario = { id: number; name: string; email?: string; role?: string };
type Inscricao = { id?: number; event_id: number; status: string; created_at?: string };
type ApiMessage = { detail?: string | Array<{ msg?: string }> };
type Filtro = "todos" | "disponiveis" | "nao-disponiveis" | "esgotados" | "inscritos";

function getToken() {
  if (typeof window === "undefined") return "";
  return localStorage.getItem("access_token") ?? sessionStorage.getItem("access_token") ?? "";
}

function authHeaders(token: string): HeadersInit { return token ? { Authorization: `Bearer ${token}` } : {}; }
function messageFrom(data: ApiMessage | null, fallback: string) {
  if (Array.isArray(data?.detail)) return data.detail.map((item) => item.msg).filter(Boolean).join(" ") || fallback;
  return data?.detail || fallback;
}

function isInscricaoAtiva(inscricao: { status: string }) {
  return String(inscricao.status).toLowerCase() === "inscrita";
}

function roleLabel(role?: string) {
  if (role === "professor") return "Organizador";
  if (role === "admin") return "Administrador";
  return "Participante";
}

const dateFormatter = new Intl.DateTimeFormat("pt-BR", { dateStyle: "medium", timeStyle: "short" });
const filterOptions: Array<{ value: Filtro; label: string }> = [
  { value: "todos", label: "Todos" },
  { value: "disponiveis", label: "Disponíveis" },
  { value: "nao-disponiveis", label: "Não disponíveis" },
  { value: "esgotados", label: "Esgotados" },
  { value: "inscritos", label: "Inscritos" },
];

export default function EventosPage() {
  const router = useRouter();
  const [cursos, setCursos] = useState<Curso[]>([]);
  const [eventos, setEventos] = useState<Evento[]>([]);
  const [inscricoes, setInscricoes] = useState<Inscricao[]>([]);
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [search, setSearch] = useState("");
  const [filtro, setFiltro] = useState<Filtro>("disponiveis");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState<Record<number, { kind: "success" | "error"; text: string; details?: string }>>({});
  const [submitting, setSubmitting] = useState<number | null>(null);
  const [eventoPendente, setEventoPendente] = useState<Evento | null>(null);
  const [eventoCancelado, setEventoCancelado] = useState<Evento | null>(null);
  const [eventoParaCancelar, setEventoParaCancelar] = useState<Evento | null>(null);
  const inscricoesAtivas = useMemo(() => new Set(inscricoes.filter(isInscricaoAtiva).map((item) => item.event_id)), [inscricoes]);
  const normalizedSearch = search.trim().toLowerCase();

  useEffect(() => {
    async function carregarDados() {
      const token = getToken();
      try {
        const [coursesResponse, eventsResponse, meResponse, registrationsResponse] = await Promise.all([
          fetch(`${API_URL}/cursos?limit=100`), fetch(`${API_URL}/eventos?limit=100`),
          token ? fetch(`${API_URL}/auth/me`, { headers: authHeaders(token) }) : Promise.resolve(null),
          token ? fetch(`${API_URL}/inscricoes?limit=100`, { headers: authHeaders(token) }) : Promise.resolve(null),
        ]);
        const coursesData = await coursesResponse.json().catch(() => null);
        const eventsData = await eventsResponse.json().catch(() => null);
        if (!coursesResponse.ok || !eventsResponse.ok) throw new Error(messageFrom(!coursesResponse.ok ? coursesData : eventsData, "Não foi possível carregar o catálogo."));
        if (meResponse?.status === 401 || registrationsResponse?.status === 401) {
          localStorage.removeItem("access_token");
          sessionStorage.removeItem("access_token");
          router.push("/");
          return;
        }
        setCursos(coursesData); setEventos(eventsData);
        if (meResponse?.ok) {
          const userData = await meResponse.json();
          setUsuario(userData);
        }
        if (registrationsResponse?.ok) setInscricoes(await registrationsResponse.json());
      } catch (requestError) {
        setError(requestError instanceof TypeError ? "Não foi possível conectar ao backend." : requestError instanceof Error ? requestError.message : "Não foi possível carregar o catálogo.");
      } finally { setLoading(false); }
    }
    carregarDados();
  }, [router]);

  function isExpired(evento: Evento) { return new Date(evento.start_at).getTime() <= Date.now() || evento.finished; }
  function matchesFilter(evento: Evento) {
    const expired = isExpired(evento);
    if (filtro === "disponiveis") return !expired && evento.available_spots > 0;
    if (filtro === "nao-disponiveis") return expired;
    if (filtro === "esgotados") return evento.available_spots <= 0;
    if (filtro === "inscritos") return inscricoesAtivas.has(evento.id);
    return true;
  }
  function matchesSearch(evento: Evento) {
    return !normalizedSearch || [evento.title, evento.description, evento.location, evento.course_name].some((value) => value?.toLowerCase().includes(normalizedSearch));
  }



  const eventosFiltrados = eventos.filter((evento) => matchesFilter(evento) && matchesSearch(evento));
  const cursosFiltrados = cursos.filter((curso) => {
    const courseEvents = eventos.filter((evento) => evento.course_id === curso.id || evento.course_name === curso.name);
    const textMatch = !normalizedSearch || [curso.name, curso.code, curso.coordinator_name].some((value) => value?.toLowerCase().includes(normalizedSearch));
    if (!textMatch) return false;
    if (filtro === "todos") return true;
    return courseEvents.some(matchesFilter);
  });

  async function inscrever(evento: Evento) {
    const token = getToken();
    if (isExpired(evento)) { setFeedback((current) => ({ ...current, [evento.id]: { kind: "error", text: "Inscrição bloqueada: o prazo para inscrição já passou." } })); return; }
    if (!token || !usuario) { setFeedback((current) => ({ ...current, [evento.id]: { kind: "error", text: "Faça login para se inscrever neste evento." } })); return; }
    setSubmitting(evento.id);
    try {
      const response = await fetch(`${API_URL}/inscricoes`, { method: "POST", headers: { "Content-Type": "application/json", ...authHeaders(token) }, body: JSON.stringify({ user_id: usuario.id, event_id: evento.id }) });
      const data = await response.json().catch(() => null);
      if (!response.ok) throw new Error(messageFrom(data, "Não foi possível concluir a inscrição."));
      setInscricoes((current) => [...current, { id: data.id, event_id: evento.id, status: "inscrita", created_at: data.created_at }]);
      setEventos((current) => current.map((item) => item.id === evento.id ? { ...item, available_spots: Math.max(0, item.available_spots - 1) } : item));
      setFeedback((current) => ({ ...current, [evento.id]: { kind: "success", text: "Inscrição confirmada", details: `${dateFormatter.format(new Date(evento.start_at))} · ${evento.location}` } }));
    } catch (requestError) { setFeedback((current) => ({ ...current, [evento.id]: { kind: "error", text: requestError instanceof Error ? requestError.message : "Não foi possível concluir a inscrição." } }));
    } finally { setSubmitting(null); }
  }

  function solicitarInscricao(evento: Evento) {
    if (isExpired(evento)) { setFeedback((current) => ({ ...current, [evento.id]: { kind: "error", text: "Inscrição bloqueada: o prazo para inscrição já passou." } })); return; }
    if (!getToken() || !usuario) { setFeedback((current) => ({ ...current, [evento.id]: { kind: "error", text: "Faça login para se inscrever neste evento." } })); return; }
    if (inscricoes.some((item) => item.event_id === evento.id && String(item.status).toLowerCase() === "cancelada")) {
      setEventoCancelado(evento);
      return;
    }
    setEventoPendente(evento);
  }

  function confirmarInscricao() {
    if (!eventoPendente) return;
    const evento = eventoPendente;
    setEventoPendente(null);
    void inscrever(evento);
  }

  async function cancelarInscricao(evento: Evento) {
    const token = getToken();
    const inscricao = inscricoes.find((item) => item.event_id === evento.id && isInscricaoAtiva(item));
    if (!token || !inscricao?.id) {
      setFeedback((current) => ({ ...current, [evento.id]: { kind: "error", text: "Não foi possível localizar sua inscrição." } }));
      return;
    }

    setSubmitting(evento.id);
    try {
      const response = await fetch(`${API_URL}/inscricoes/${inscricao.id}/cancelar`, { method: "POST", headers: authHeaders(token) });
      const data = await response.json().catch(() => null);
      if (!response.ok) throw new Error(messageFrom(data, "Não foi possível cancelar a inscrição."));
      setInscricoes((current) => current.map((item) => item.id === inscricao.id ? { ...item, status: "cancelada" } : item));
      setEventos((current) => current.map((item) => item.id === evento.id ? { ...item, available_spots: Math.min(item.capacity, item.available_spots + 1) } : item));
      setFeedback((current) => ({ ...current, [evento.id]: { kind: "success", text: "Inscrição cancelada." } }));
    } catch (requestError) {
      setFeedback((current) => ({ ...current, [evento.id]: { kind: "error", text: requestError instanceof Error ? requestError.message : "Não foi possível cancelar a inscrição." } }));
    } finally { setSubmitting(null); }
  }

  function solicitarCancelamento(evento: Evento) {
    setEventoParaCancelar(evento);
  }

  function confirmarCancelamento() {
    if (!eventoParaCancelar) return;
    const evento = eventoParaCancelar;
    setEventoParaCancelar(null);
    void cancelarInscricao(evento);
  }

  async function sair() {
    const token = getToken();
    try {
      if (token) await fetch(`${API_URL}/auth/logout`, { method: "POST", headers: authHeaders(token) });
    } finally {
      localStorage.removeItem("access_token");
      sessionStorage.removeItem("access_token");
      router.push("/");
    }
  }

  return (
    <main className="events-page min-h-screen px-4 py-6 sm:px-8 lg:px-12">
      <div className="events-layout mx-auto max-w-7xl">
        <aside className="events-sidebar" aria-label="Navegação e pesquisa">
          <div className="sidebar-profile">
            <div className="profile-avatar">{(usuario?.name || "U").slice(0, 1).toUpperCase()}</div>
            <div className="min-w-1">
              <p className="profile-name">{usuario?.name ?? "Visitante"}</p>
              <span className="profile-role">{roleLabel(usuario?.role)}</span>
            </div>
          </div>
          <div className="sidebar-divider" />
          <label className="sidebar-search"><span aria-hidden="true">⌕</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Pesquisar..." aria-label="Pesquisar cursos e eventos" /></label>
          <p className="sidebar-caption">CATÁLOGO</p>
          <p className="sidebar-help">Encontre cursos e eventos acadêmicos no seu ritmo.</p>
          {usuario?.role === "professor" && <button className="sidebar-create-event" type="button" onClick={() => router.push("/organizador")}>Criar eventos</button>}
          <button className="sidebar-logout" type="button" onClick={sair}>Sair da conta</button>
        </aside>

        <div className="events-content">
          <header className="events-header mb-8 flex flex-col gap-5 border-b border-slate-200 pb-8 sm:flex-row sm:items-end sm:justify-between">
            <div><p className="login-eyebrow mb-3">CERTIFICA+</p><h1>Cursos e eventos</h1><p>Explore as oportunidades disponíveis para a sua formação.</p></div>
          </header>
          <div className="catalog-filter" aria-label="Filtrar catálogo"><div><p className="filter-label"></p><h2>O que você procura?</h2></div><div className="filter-options" role="group" aria-label="Filtros de disponibilidade">{filterOptions.map((option) => <button className={`filter-button ${filtro === option.value ? "active" : ""}`} key={option.value} type="button" onClick={() => setFiltro(option.value)}>{option.label}</button>)}</div></div>
          {eventoPendente && <AlertDialog open={Boolean(eventoPendente)} onOpenChange={(open) => { if (!open) setEventoPendente(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>Confirmar inscrição</AlertDialogTitle><AlertDialogDescription>Deseja se inscrever em <strong>{eventoPendente.title}</strong>?<br />Atenção: se você cancelar esta inscrição, não poderá se inscrever novamente neste evento.</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel onClick={() => setEventoPendente(null)}>Cancelar</AlertDialogCancel><AlertDialogAction onClick={confirmarInscricao}>Confirmar inscrição</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>}
          {eventoCancelado && <AlertDialog open={Boolean(eventoCancelado)} onOpenChange={(open) => { if (!open) setEventoCancelado(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>Inscrição não permitida</AlertDialogTitle><AlertDialogDescription>Você cancelou sua inscrição neste evento e não pode se inscrever novamente.</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogAction onClick={() => setEventoCancelado(null)}>Entendi</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>}
          {eventoParaCancelar && <AlertDialog open={Boolean(eventoParaCancelar)} onOpenChange={(open) => { if (!open) setEventoParaCancelar(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>Cancelar inscrição?</AlertDialogTitle><AlertDialogDescription>Tem certeza que deseja cancelar sua inscrição em <strong>{eventoParaCancelar.title}</strong>? Depois do cancelamento, não será possível se inscrever novamente neste evento.</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel onClick={() => setEventoParaCancelar(null)}>Voltar</AlertDialogCancel><AlertDialogAction onClick={confirmarCancelamento}>Confirmar cancelamento</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>}
          {loading && <div className="events-feedback">Carregando cursos e eventos...</div>}
          {error && <div className="events-feedback events-error" role="alert">{error}</div>}
          {!loading && !error && <>
            <section aria-labelledby="cursos-title" className="mb-10"><div className="mb-5 flex items-center justify-between gap-4"><div><p className="section-kicker"></p><h2 id="cursos-title">Cursos disponíveis</h2></div><span className="count-pill">{cursosFiltrados.length} cursos</span></div>{cursosFiltrados.length === 0 ? <p className="events-feedback">Nenhum curso encontrado para este filtro.</p> : <div className="courses-grid grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{cursosFiltrados.map((curso) => <article className="course-card rounded-2xl border border-slate-200 bg-white p-5 shadow-sm" key={curso.id}><div className="mb-8 flex items-start justify-between"><span className="course-code">{curso.code}</span><span className="text-xs font-semibold text-slate-400">{curso.events_count} eventos</span></div><h3>{curso.name}</h3>{curso.coordinator_name && <p className="course-coordinator">Coord. {curso.coordinator_name}</p>}</article>)}</div>}</section>
            <section aria-labelledby="eventos-title"><div className="mb-5 flex items-end justify-between gap-4"><div><p className="section-kicker"></p><h2 id="eventos-title">Eventos disponíveis</h2></div><span className="result-count">{eventosFiltrados.length} resultados</span></div>{eventosFiltrados.length === 0 ? <p className="events-feedback">Nenhum evento encontrado para este filtro.</p> : <div className="events-grid grid gap-5 md:grid-cols-2 xl:grid-cols-3">{eventosFiltrados.map((evento) => { const expired = isExpired(evento); const inscricaoAtiva = inscricoes.find((item) => item.event_id === evento.id && isInscricaoAtiva(item)); const enrolled = Boolean(inscricaoAtiva); const full = evento.available_spots <= 0; const status = feedback[evento.id]; return <article className={`event-card flex flex-col rounded-2xl border bg-white p-6 shadow-sm ${expired ? "border-red-200" : "border-slate-200"}`} key={evento.id}><div className="event-card-top flex items-center justify-between gap-3"><span className={`event-badge ${expired ? "closed" : "open"}`}>{expired ? "Prazo encerrado" : "Inscrições abertas"}</span><span className="event-course">{evento.course_name ?? "Atividade geral"}</span></div><h3>{evento.title}</h3><p className="event-description">{evento.description || "Mais informações em breve."}</p><div className="event-details"><p>◷ {dateFormatter.format(new Date(evento.start_at))}</p><p>⌖ {evento.location}</p><p>▣ {evento.available_spots} de {evento.capacity} vagas disponíveis</p></div>{expired && <div className="event-blocked" role="alert">Inscrição bloqueada: o prazo para inscrição já passou.</div>}{status && <div className={`event-status ${status.kind}`} role={status.kind === "error" ? "alert" : "status"}>{status.text}{status.details && <span>{status.details}</span>}</div>}{enrolled && <p className="event-policy">Ao cancelar, não será possível se inscrever novamente neste evento.</p>}<button className="event-button" type="button" disabled={expired || submitting === evento.id} onClick={() => enrolled ? solicitarCancelamento(evento) : solicitarInscricao(evento)}>{expired ? "Inscrições encerradas" : enrolled ? "Cancelar inscrição" : full ? "Evento lotado" : submitting === evento.id ? "Inscrevendo..." : "Inscrever-me"}</button></article>; })}</div>}</section>
          </>}
        </div>
      </div>
    </main>
  );
}
