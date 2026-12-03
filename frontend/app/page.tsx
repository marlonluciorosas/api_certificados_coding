"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const API_URL = API_BASE_URL.endsWith("/api/v1") ? API_BASE_URL : `${API_BASE_URL}/api/v1`;

type FormMode = "login" | "register" | "forgot";

export default function Home() {
  const router = useRouter();
  const [mode, setMode] = useState<FormMode>("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function changeMode(nextMode: FormMode) {
    setMode(nextMode);
    setMessage("");
    setError("");
    setPassword("");
    setConfirmPassword("");
  }

  function validateRegistration() {
    const normalizedName = name.trim();
    const normalizedEmail = email.trim().toLowerCase();

    if (normalizedName.length < 2 || normalizedName.length > 120) {
      return "Informe o nome.";
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalizedEmail)) {
      return "Informe um e-mail válido.";
    }
    if (password.length < 8 || password.length > 128) {
      return "A senha deve ter no mínimo 8 caracteres ";
    }
    if (!/[A-Za-zÀ-ÿ]/.test(password)) {
      return "A senha deve conter pelo menos uma letra.";
    }
    if (!/\d/.test(password)) {
      return "A senha deve conter pelo menos um número.";
    }
    if (password !== confirmPassword) {
      return "A senha devem ser iguais ";
    }
    return "";
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");

    if (mode === "register") {
      const validationError = validateRegistration();
      if (validationError) {
        setError(validationError);
        return;
      }
    }

    if (mode === "forgot") {
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
        setError("Informe um e-mail válido.");
        return;
      }
      setMessage("Se o e-mail estiver cadastrado, um link de recuperação será enviado.");
      return;
    }

    if (!email.trim() || !password) {
      setError("Para fazer o login é necessário preencher os campos acima.");
      return;
    }

    setLoading(true);
    try {
      const endpoint = mode === "register" ? "/usuarios" : "/auth/login";
      const body = mode === "register"
        ? { name: name.trim(), email: email.trim().toLowerCase(), password }
        : { email: email.trim().toLowerCase(), password };

      const response = await fetch(`${API_URL}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });

      const data = await response.json().catch(() => null);
      if (!response.ok) {
        if (mode === "login") {
          throw new Error("e-mail ou senha incorretos");
        }
        const detail = Array.isArray(data?.detail)
          ? data.detail.map((item: { msg?: string }) => item.msg).join(" ")
          : data?.detail;
        throw new Error(detail || "Não foi possível concluir a operação.");
      }

      if (mode === "register") {
        setMessage("Conta criada com sucesso! Agora faça login.");
        setMode("login");
        setPassword("");
        setConfirmPassword("");
      } else {
        const storage = remember ? localStorage : sessionStorage;
        storage.setItem("access_token", data.access_token);
        router.push(data.user?.role === "admin" ? "/admin" : "/eventos");
      }
    } catch (requestError) {
      setError(
        requestError instanceof TypeError
          ? "Não foi possível conectar ao backend. Inicie a API na porta 8000 e tente novamente."
          : requestError instanceof Error
            ? requestError.message
            : "Não foi possível concluir a operação."
      );
    } finally {
      setLoading(false);
    }
  }

  const isRegistering = mode === "register";
  const isForgotPassword = mode === "forgot";

  return (
    <main className="login-page">
      <section className="login-brand" aria-label="Apresentação do sistema">
        <div>
          <p className="brand-logo">Certifica+</p>
          <h1>Organize seus certificados de forma simples.</h1>
          <p className="brand-description">
            Acesse sua conta para acompanhar eventos e certificados acadêmicos.
          </p>
        </div>
        <p className="brand-footer">© 2026 Certifica+</p>
      </section>

      <section className="login-content">
        <div className="login-box">
          <p className="login-eyebrow">
            {isRegistering ? "COMECE AGORA" : isForgotPassword ? "RECUPERAÇÃO" : "BEM-VINDO DE VOLTA"}
          </p>
          <h2>{isRegistering ? "Criar sua conta" : isForgotPassword ? "Esqueci minha senha" : "Entrar na sua conta"}</h2>
          <p className="login-subtitle">
            {isRegistering
              ? "Preencha seus dados para criar seu acesso."
              : isForgotPassword
                ? "Informe seu e-mail para receber as instruções."
                : "Informe seus dados para acessar a plataforma."}
          </p>

          <form className="login-form" onSubmit={handleSubmit} noValidate>
            {isRegistering && (
              <>
                <label htmlFor="name">Nome completo</label>
                <input
                  id="name"
                  name="name"
                  type="text"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="Seu nome completo"
                  autoComplete="name"
                  required
                />
              </>
            )}

            <label htmlFor="email">E-mail</label>
            <input
              id="email"
              name="email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="seu@email.com"
              autoComplete="email"
              required
            />

            {!isForgotPassword && (
              <>
                <div className="password-heading">
                  <label htmlFor="password">Senha</label>
                  {!isRegistering && (
                    <button type="button" className="link-button" onClick={() => changeMode("forgot")}>
                      Esqueci minha senha
                    </button>
                  )}
                </div>
                <input
                  id="password"
                  name="password"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Digite sua senha"
                  autoComplete={isRegistering ? "new-password" : "current-password"}
                  required
                />
              </>
            )}

            {isRegistering && (
              <>
                <label htmlFor="confirmPassword">Confirmar senha</label>
                <input
                  id="confirmPassword"
                  name="confirmPassword"
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  placeholder="Digite a senha novamente"
                  autoComplete="new-password"
                  required
                />
              </>
            )}

            {!isRegistering && !isForgotPassword && (
              <label className="remember-me">
                <input
                  type="checkbox"
                  name="remember"
                  checked={remember}
                  onChange={(event) => setRemember(event.target.checked)}
                />
                Lembrar de mim
              </label>
            )}

            {error && <p className="form-message form-error" role="alert">{error}</p>}
            {message && <p className="form-message form-success" role="status">{message}</p>}

            <button type="submit" className="login-button" disabled={loading}>
              {loading ? "Aguarde..." : isRegistering ? "Criar conta" : isForgotPassword ? "Enviar link" : "Entrar"}
            </button>
          </form>

          <p className="signup-text">
            {isRegistering ? "Já possui uma conta?" : "Ainda não possui uma conta?"}{" "}
            <button type="button" className="link-button" onClick={() => changeMode(isRegistering || isForgotPassword ? "login" : "register")}>
              {isRegistering || isForgotPassword ? "Entrar" : "Criar conta"}
            </button>
          </p>
        </div>
      </section>
    </main>
  );

}
