import { useEffect, useState } from "react";
import Editor from "@monaco-editor/react";
import { get, post } from "../api/http";
import { Glass } from "../components/Glass";
import { useAgents } from "../store/agents";

type Entry = { name: string; path: string; dir: boolean; size: number; mtime: number };
type Listing = { path: string; entries: Entry[]; error?: string };

export default function FileManager() {
  const [agentId, setAgentId] = useState("");
  const [listing, setListing] = useState<Listing | null>(null);
  const [history, setHistory] = useState<string[]>([]);
  const [content, setContent] = useState("// выберите файл");
  const [busy, setBusy] = useState(false);
  const agents = useAgents((s) => s.agents);
  const order = useAgents((s) => s.order);

  const browse = async (path: string) => {
    if (!agentId) return;
    setBusy(true);
    try {
      const res = await post<{ task_id: string }>("/tasks", { agent_id: agentId, command: { cmd: "files_list", args: { path } } });
      for (let i = 0; i < 40; i++) {
        await new Promise((r) => setTimeout(r, 400));
        const t = await get<{ status: string; result?: { entries?: Entry[]; path?: string; error?: string } }>(`/tasks?limit=1&agent_id=${agentId}`);
        const last = t[0];
        if (last && (last.status === "done" || last.status === "error")) {
          if (last.result?.entries) {
            setListing({ path: last.result.path ?? path, entries: last.result.entries, error: last.result.error });
            setHistory((h) => [...h.slice(-20), last.result?.path ?? path]);
          }
          break;
        }
      }
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (agentId && !listing) browse("C:\\");
  }, [agentId]);

  const open = async (entry: Entry) => {
    if (entry.dir) return browse(entry.path);
    if (entry.size > 1024 * 1024) return setContent("// файл больше 1 МБ — используйте скачивание");
    await post("/tasks", { agent_id: agentId, command: { cmd: "files_download", args: { file_id: entry.path } } });
    setContent(`// ${entry.path}\n// скачивание запущено, файл появится в /files на сервере`);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <select className="field max-w-xs" value={agentId} onChange={(e) => { setAgentId(e.target.value); setListing(null); }}>
          <option value="">— агент —</option>
          {order.map((id) => <option key={id} value={id}>{agents[id]?.hostname || id.slice(0, 8)}</option>)}
        </select>
        <button className="btn" disabled={!agentId || busy} onClick={() => browse(listing?.path ?? "C:\\")}>Обновить</button>
        <span className="truncate font-mono text-xs text-zinc-500">{listing?.path}</span>
      </div>

      <div className="grid gap-4 lg:grid-cols-[340px_1fr]">
        <Glass className="max-h-[70vh] overflow-auto p-2">
          {listing?.error && <p className="p-2 text-xs text-rose-400">{listing.error}</p>}
          {listing?.entries.map((e) => (
            <button key={e.path} onClick={() => open(e)} className="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-xs hover:bg-white/5">
              <span className="text-zinc-500">{e.dir ? "▸" : "·"}</span>
              <span className="truncate">{e.name}</span>
              {!e.dir && <span className="ml-auto text-[10px] text-zinc-600">{Math.ceil(e.size / 1024)}K</span>}
            </button>
          ))}
          {!listing && <p className="p-2 text-xs text-zinc-500">Выберите агента</p>}
        </Glass>

        <Glass className="overflow-hidden p-0">
          <Editor
            height="70vh"
            theme="vs-dark"
            value={content}
            onChange={(v) => setContent(v ?? "")}
            options={{ minimap: { enabled: false }, fontSize: 13, fontFamily: "JetBrains Mono, monospace" }}
          />
        </Glass>
      </div>
    </div>
  );
}
