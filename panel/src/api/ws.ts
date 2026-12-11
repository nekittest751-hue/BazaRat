import { useEffect, useRef } from "react";
import { useAuth } from "../store/auth";

export type WsEvent = { type: string; payload: Record<string, unknown>; ts: string };

export function useSocket(onEvent: (e: WsEvent) => void, agentIds: string[] = []) {
  const socket = useRef<WebSocket | null>(null);
  const handler = useRef(onEvent);
  handler.current = onEvent;

  useEffect(() => {
    const token = useAuth.getState().token;
    if (!token) return;

    let closed = false;
    let retry = 0;

    const connect = () => {
      if (closed) return;
      const proto = location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(`${proto}://${location.host}/api/ws/panel?token=${encodeURIComponent(token)}`);
      socket.current = ws;

      ws.onopen = () => {
        retry = 0;
        if (agentIds.length) ws.send(JSON.stringify({ type: "subscribe", agent_ids: agentIds }));
      };
      ws.onmessage = (ev) => {
        try {
          handler.current(JSON.parse(ev.data) as WsEvent);
        } catch {
          /* ignore malformed frame */
        }
      };
      ws.onclose = () => {
        if (closed) return;
        retry = Math.min(retry + 1, 6);
        setTimeout(connect, 500 * 2 ** retry);
      };
    };

    connect();
    const ping = setInterval(() => socket.current?.readyState === 1 && socket.current.send('{"type":"ping"}'), 25000);

    return () => {
      closed = true;
      clearInterval(ping);
      socket.current?.close();
    };
  }, [agentIds.join(",")]);

  const send = (data: unknown) => {
    if (socket.current?.readyState === 1) socket.current.send(JSON.stringify(data));
  };

  return { send };
}
