import { Bell, CalendarClock, GitBranch, KeyRound, LayoutDashboard, Play, ServerCog, Settings, Shield, Users, BarChart3 } from "lucide-react";

type Section = "dashboard" | "analytics" | "inventory" | "execution" | "results" | "keys" | "repos" | "schedules" | "users" | "notifications" | "config";

const items = [
  { id: "dashboard", label: "Panel", icon: LayoutDashboard },
  { id: "analytics", label: "Analítica", icon: BarChart3 },
  { id: "inventory", label: "Inventario", icon: ServerCog },
  { id: "execution", label: "Ejecucion", icon: Play },
  { id: "results", label: "Resultados", icon: Shield },
  { id: "keys", label: "Boveda SSH", icon: KeyRound },
  { id: "repos", label: "Repositorios", icon: GitBranch },
  { id: "schedules", label: "Programacion", icon: CalendarClock },
  { id: "users", label: "Usuarios y roles", icon: Users },
  { id: "notifications", label: "Notificaciones", icon: Bell },
  { id: "config", label: "Configuracion", icon: Settings }
] as const;

export type { Section };

export default function Sidebar({ active, onChange }: { active: Section; onChange: (section: Section) => void }) {
  return (
    <aside className="flex h-screen w-64 shrink-0 flex-col border-r border-line bg-white">
      <div className="border-b border-line px-5 py-4">
        <div className="text-lg font-semibold tracking-normal">EIDAP</div>
        <div className="text-xs text-slate-500">Automatizacion de descubrimiento</div>
      </div>
      <nav className="flex flex-1 flex-col gap-1 px-3 py-4">
        {items.map((item) => {
          const Icon = item.icon;
          const selected = active === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onChange(item.id)}
              className={`flex h-10 items-center gap-3 rounded-md px-3 text-left text-sm transition ${
                selected ? "bg-teal-50 text-accent" : "text-slate-600 hover:bg-slate-100"
              }`}
              title={item.label}
            >
              <Icon size={18} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </aside>
  );
}
