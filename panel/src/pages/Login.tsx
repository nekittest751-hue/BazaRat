import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { post } from "../api/http";
import { Glass } from "../components/Glass";
import { useAuth } from "../store/auth";

export default function Login() {
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const login = useAuth((s) => s.login);
  const nav = useNavigate();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await post<{ access_token: string }>("/login", { username, password });
      login(res.access_token, username);
      nav("/");
    } catch {
      setError("Неверный логин или пароль");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <Glass className="w-full max-w-sm p-8">
        <h1 className="mb-1 text-2xl font-semibold neon-text">BazaRat Next Gen</h1>
        <p className="mb-6 text-xs text-zinc-500">Control plane</p>
        <form onSubmit={submit} className="space-y-3">
          <input className="field" value={username} onChange={(e) => setUsername(e.target.value)} placeholder="login" />
          <input className="field" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="password" />
          {error && <p className="text-xs text-rose-400">{error}</p>}
          <button className="btn-neon w-full" disabled={busy}>{busy ? "..." : "Войти"}</button>
        </form>
      </Glass>
    </div>
  );
}
