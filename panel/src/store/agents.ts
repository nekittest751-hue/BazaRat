import { create } from "zustand";

export type Agent = {
  id: string;
  hostname: string;
  username: string;
  os: string;
  os_version: string;
  ip: string;
  country: string;
  privileges: string;
  status: "online" | "offline" | "dead";
  last_seen: string;
  agent_version: string;
  tags: string[];
  note: string;
  pinned: boolean;
  thumb?: string;
};

type AgentState = {
  agents: Record<string, Agent>;
  order: string[];
  upsert: (agent: Agent) => void;
  patch: (id: string, data: Partial<Agent>) => void;
  remove: (id: string) => void;
  setAll: (list: Agent[]) => void;
};

export const useAgents = create<AgentState>((set) => ({
  agents: {},
  order: [],
  upsert: (agent) =>
    set((s) => ({
      agents: { ...s.agents, [agent.id]: { ...s.agents[agent.id], ...agent } },
      order: s.order.includes(agent.id) ? s.order : [...s.order, agent.id],
    })),
  patch: (id, data) =>
    set((s) => (s.agents[id] ? { agents: { ...s.agents, [id]: { ...s.agents[id], ...data } } } : s)),
  remove: (id) =>
    set((s) => {
      const { [id]: _, ...rest } = s.agents;
      return { agents: rest, order: s.order.filter((x) => x !== id) };
    }),
  setAll: (list) =>
    set({
      agents: Object.fromEntries(list.map((a) => [a.id, a])),
      order: list.map((a) => a.id),
    }),
}));
