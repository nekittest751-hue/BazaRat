import { useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { get, post } from "../api/http";
import { useSocket, type WsEvent } from "../api/ws";
import { TerminalView } from "../components/TerminalView";
import type { Agent } from "../store/agents";

export default function TerminalPage() {
  const { id = "" } = useParams();
  const [agent, setAgent] = useState<Agent | null>(null);
  const [shell, setShell] = useState<"cmd" | "powershell">("powershell");
  const [events, setEvents] = useState<WsEvent[]>([]);
  const task = useRef<string | null>(null);

  useEffect(() => {
    get<Agent>(`/agents/${id}`).then(setAgent).catch(() => {});
  }, [id]);

  const { send } = useSocket((e) => {
    if (e.type === "task_output") setEvents((prev) => [...prev.slice(-400), e]);
    if (e.type === "task_result" && (e.payload as { task_id: string }).task_id === task.current) {
      const p = e.payload as { error?: string };
      if (p.error) setEvents((prev) => [...prev, { ...e, type: "task_output", payload: { agent_id: id, chunk: `\r\n[!] ${p.error}\r\n` } }]);
    }
  }, useMemo(() => [id], [id]));

  const run = (line: string) => {
    send({ type: "task", agent_id: id, cmd: "shell", args: { command: line, shell } });
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <h1 className="text-lg font-medium">{agent?.hostname || id.slice(0, 8)}</h1>
        <span className="font-mono text-xs text-zinc-500">{agent?.ip}</span>
        <div className="ml-auto flex gap-1">
          {(["powershell", "cmd"] as const).map((s) => (
            <button key={s} className={`tab ${shell === s ? "tab-active" : ""}`} onClick={() => setShell(s)}>{s}</button>
          ))}
        </div>
      </div>
      <div className="glass h-[70vh] overflow-hidden p-0">
        <TerminalView agentId={id} onInput={run} events={events} shell={shell} />
      </div>
    </div>
  );
}
