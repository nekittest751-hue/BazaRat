import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../store/auth";

const links = [
  { to: "/", label: "Дашборд" },
  { to: "/stealer", label: "Stealer" },
  { to: "/files", label: "Файлы" },
  { to: "/build", label: "Build" },
];

export default function Shell() {
  const { username, logout } = useAuth();
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-white/10 bg-black/40 backdrop-blur-2xl">
        <div className="mx-auto flex h-16 max-w-[1600px] items-center gap-6 px-6">
          <span className="text-lg font-semibold tracking-tight neon-text">BazaRat NG</span>
          <nav className="flex gap-1">
            {links.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                end={l.to === "/"}
                className={({ isActive }) => `tab ${isActive ? "tab-active" : ""}`}
              >
                {l.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-3 text-xs text-zinc-400">
            <span>{username}</span>
            <button className="btn py-1 text-xs" onClick={logout}>Выйти</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-[1600px] px-6 py-6">
        <Outlet />
      </main>
    </div>
  );
}
