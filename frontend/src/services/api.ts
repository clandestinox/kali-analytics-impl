import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1"
});

export const analyticsApi = axios.create({ baseURL: "/api" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("eidap_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});
analyticsApi.interceptors.request.use((config) => {
  const token = localStorage.getItem("eidap_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export type UserRole = "ADMIN" | "OPERADOR" | "AUDITOR";

export type User = {
  id: string;
  username: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
};

export type Host = {
  id: string;
  ip_address: string;
  hostname: string;
  detected_os: string;
  status: string;
  est_icmp: string;
  est_ssh: string;
  est_tcp139: string;
  est_tcp445: string;
  provision_status: string;
  extra_attributes: Record<string, string>;
};

export type Repo = {
  id: string;
  name: string;
  url: string;
  branch: string;
  enabled: boolean;
  last_clone_status: string;
  last_error: string;
  created_at: string;
};

export async function uploadInventory(file: File) {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post("/inventory/upload", form);
  return data;
}

export async function fetchHosts() {
  const { data } = await api.get<Host[]>("/inventory/hosts");
  return data;
}

export function runDiscovery(
  options: {
    enableProvisioning: boolean;
    forks: number;
    sweepCidr?: string;
    hostIps?: string[];
  },
  onEvent: (event: string, data: string) => void,
  onError?: (err: Event) => void,
) {
  const params = new URLSearchParams();
  params.append("enable_provisioning", String(options.enableProvisioning));
  params.append("forks", String(options.forks));
  if (options.sweepCidr?.trim()) params.append("sweep_cidr", options.sweepCidr.trim());
  if (options.hostIps && options.hostIps.length > 0) params.append("host_ips", options.hostIps.join(","));

  const token = localStorage.getItem("eidap_token");
  const url = `${api.defaults.baseURL}/playbooks/discovery?${params.toString()}`;

  const controller = new AbortController();

  fetch(url, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    signal: controller.signal,
  }).then(async (response) => {
    if (!response.ok) {
      const text = await response.text();
      onEvent("error", `HTTP ${response.status}: ${text}`);
      return;
    }
    const reader = response.body!.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const events = buffer.split("\n\n");
      buffer = events.pop() || "";

      for (const block of events) {
        let eventType = "message";
        let eventData = "";
        for (const line of block.split("\n")) {
          if (line.startsWith("event: ")) eventType = line.slice(7);
          else if (line.startsWith("data: ")) eventData += line.slice(6);
        }
        if (eventData) onEvent(eventType, eventData);
      }
    }
  }).catch((err) => {
    if (err.name !== "AbortError") {
      onError?.(err);
    }
  });

  return { close: () => controller.abort() };
}

export async function fetchRepos() {
  const { data } = await api.get<Repo[]>("/repos");
  return data;
}

export async function createRepo(payload: { name: string; url: string; branch: string; enabled: boolean }) {
  const { data } = await api.post<Repo>("/repos", payload);
  return data;
}

export async function syncRepo(id: string) {
  const { data } = await api.post<Repo & { sync_ok: boolean; detail?: string }>(`/repos/${id}/sync`);
  return data;
}

export async function deleteRepo(id: string) {
  const { data } = await api.delete<{ deleted: boolean }>(`/repos/${id}`);
  return data;
}

export async function ingestTelemetry(payload: {
  run_id?: string;
  host_count?: number;
  duration_seconds?: number;
  source?: string;
  hosts: Record<string, string | undefined>[];
}) {
  const { data } = await api.post("/telemetry/ingest", payload);
  return data;
}

export async function login(username: string, password: string) {
  const { data } = await api.post<{ access_token: string; user: User }>("/auth/login", { username, password });
  localStorage.setItem("eidap_token", data.access_token);
  localStorage.setItem("eidap_user", JSON.stringify(data.user));
  return data.user;
}

export function getStoredUser(): User | null {
  const raw = localStorage.getItem("eidap_user");
  return raw ? JSON.parse(raw) : null;
}

export function logout() {
  localStorage.removeItem("eidap_token");
  localStorage.removeItem("eidap_user");
}

export async function fetchUsers() {
  const { data } = await api.get<User[]>("/users");
  return data;
}

export async function createUser(payload: {
  username: string;
  full_name: string;
  role: UserRole;
  password: string;
  is_active: boolean;
}) {
  const { data } = await api.post<User>("/users", payload);
  return data;
}

export async function updateUser(
  id: string,
  payload: { full_name: string; role: UserRole; password?: string; is_active: boolean }
) {
  const { data } = await api.put<User>(`/users/${id}`, payload);
  return data;
}

export async function deleteUser(id: string) {
  const { data } = await api.delete<{ deleted: boolean }>(`/users/${id}`);
  return data;
}

export async function deleteHost(ipAddress: string) {
  const { data } = await api.delete<{ deleted: boolean; ip_address: string }>(`/inventory/hosts/${ipAddress}`);
  return data;
}

export async function bulkDeleteHosts(options: {
  ip_addresses?: string[];
  status_filter?: string;
  delete_all?: boolean;
}) {
  const { data } = await api.post<{ deleted: number; detail: string }>("/inventory/hosts/bulk-delete", options);
  return data;
}
