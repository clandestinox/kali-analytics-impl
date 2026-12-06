import { useEffect, useState } from "react";
import KeyManager from "./components/KeyManager";
import RepoManager from "./components/RepoManager";
import Scheduler from "./components/Scheduler";
import Sidebar, { type Section } from "./components/Sidebar";
import Dashboard from "./pages/Dashboard";
import Execution from "./pages/Execution";
import Inventory from "./pages/Inventory";
import Login from "./pages/Login";
import Notifications from "./pages/Notifications";
import Config from "./pages/Config";
import Results from "./pages/Results";
import UsersPage from "./pages/Users";
import Analytics from "./pages/Analytics";
import { fetchHosts, getStoredUser, logout, type Host, type User } from "./services/api";

const titles: Record<Section, string> = {
  dashboard: "Resumen de infraestructura",
  analytics: "Analítica",
  inventory: "Inventario dinamico",
  execution: "Ejecucion de descubrimiento",
  results: "Resultados de escaneo",
  keys: "Boveda de credenciales",
  repos: "Repositorios de playbooks",
  schedules: "Trabajos programados",
  users: "Usuarios y roles",
  notifications: "Despachador de notificaciones",
  config: "Configuracion del sistema"
};

export default function App() {
  const [active, setActive] = useState<Section>("dashboard");
  const [hosts, setHosts] = useState<Host[]>([]);
  const [user, setUser] = useState<User | null>(getStoredUser());

  async function refresh() {
    try {
      setHosts(await fetchHosts());
    } catch {
      setHosts([]);
    }
  }

  useEffect(() => {
    if (user) refresh();
  }, [user]);

  if (!user) {
    return <Login onLogin={setUser} />;
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar active={active} onChange={setActive} />
      <main className="min-w-0 flex-1">
        <header className="flex h-16 items-center justify-between border-b border-line bg-white px-6">
          <div>
            <h1 className="text-lg font-semibold">{titles[active]}</h1>
            <p className="text-xs text-slate-500">Ruta base: /u01/eidap_platform · Usuario: {user.username} · Rol: {user.role}</p>
          </div>
          <div className="flex gap-2">
            <button onClick={refresh} className="h-9 rounded-md border border-line px-3 text-sm hover:bg-slate-100">
              Actualizar
            </button>
            <button
              onClick={() => {
                logout();
                setUser(null);
              }}
              className="h-9 rounded-md border border-line px-3 text-sm hover:bg-slate-100"
            >
              Salir
            </button>
          </div>
        </header>
        <div className="p-5">
          {active === "dashboard" && <Dashboard hosts={hosts} />}
          {active === "analytics" && <Analytics />}
          {active === "inventory" && <Inventory hosts={hosts} refresh={refresh} />}
          {active === "execution" && <Execution />}
          {active === "results" && <Results hosts={hosts} />}
          {active === "keys" && <div className="border border-line bg-white p-4"><KeyManager /></div>}
          {active === "repos" && <div className="border border-line bg-white p-4"><RepoManager /></div>}
          {active === "schedules" && <div className="border border-line bg-white p-4"><Scheduler /></div>}
          {active === "users" && <UsersPage currentUser={user} />}
          {active === "notifications" && <Notifications />}
          {active === "config" && <Config />}
        </div>
      </main>
    </div>
  );
}
