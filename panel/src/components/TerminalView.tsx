import { FitAddon } from "@xterm/addon-fit";
import { Terminal } from "@xterm/xterm";
import "@xterm/xterm/css/xterm.css";
import { useEffect, useRef } from "react";
import type { WsEvent } from "../api/ws";

type Props = {
  agentId: string;
  onInput: (line: string) => void;
  events: WsEvent[];
  shell: "cmd" | "powershell";
};

export function TerminalView({ agentId, onInput, events, shell }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const term = useRef<Terminal | null>(null);
  const buffer = useRef("");
  const prompt = useRef("");

  useEffect(() => {
    if (!host.current) return;
    const t = new Terminal({
      cursorBlink: true,
      fontFamily: "JetBrains Mono, Consolas, monospace",
      fontSize: 13,
      theme: { background: "#08090d", foreground: "#d4d4d8", cursor: "#a78bfa", selectionBackground: "#7c5cff55" },
      convertEol: true,
    });
    const fit = new FitAddon();
    t.loadAddon(fit);
    t.open(host.current);
    fit.fit();
    term.current = t;
    prompt.current = shell === "powershell" ? "PS> " : "C:\\> ";
    t.writeln("\x1b[38;5;141mBazaRat NG\x1b[0m — канал открыт\r\n");
    t.write(prompt.current);

    const onResize = () => fit.fit();
    window.addEventListener("resize", onResize);

    const sub = t.onData((data) => {
      if (data === "\r") {
        const line = buffer.current.trim();
        t.write("\r\n");
        buffer.current = "";
        if (line) onInput(line);
        t.write(prompt.current);
      } else if (data === "\x7f") {
        if (buffer.current.length) {
          buffer.current = buffer.current.slice(0, -1);
          t.write("\b \b");
        }
      } else if (data >= " ") {
        buffer.current += data;
        t.write(data);
      }
    });

    return () => {
      window.removeEventListener("resize", onResize);
      sub.dispose();
      t.dispose();
      term.current = null;
    };
  }, [agentId, shell]);

  useEffect(() => {
    for (const e of events) {
      if (e.type !== "task_output" || (e.payload as { agent_id?: string }).agent_id !== agentId) continue;
      const chunk = String((e.payload as { chunk?: string }).chunk ?? "");
      term.current?.write(chunk.replace(/\n/g, "\r\n"));
    }
  }, [events, agentId]);

  return <div ref={host} className="h-full w-full p-3" />;
}
