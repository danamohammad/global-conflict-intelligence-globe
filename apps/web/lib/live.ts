"use client";

import { useEffect, useRef, useState } from "react";

import { API_BASE_URL } from "./api";

export interface LiveMessage {
  type: string;
  event_id?: string;
  status?: string;
  is_published?: boolean;
  [key: string]: unknown;
}

export type LiveConnectionState = "connecting" | "open" | "closed" | "unsupported";

const WS_URL =
  process.env.NEXT_PUBLIC_WS_URL ??
  `${API_BASE_URL.replace(/^http/, "ws")}/api/v1/live`;

const MAX_BACKOFF_MS = 30_000;

/**
 * Live update subscription with automatic reconnection.
 *
 * Tries WebSocket first and falls back to Server-Sent Events. On reconnect the
 * caller is told to refetch rather than being handed a replayed backlog: after
 * a gap the authoritative state is whatever the API says now, and silently
 * replaying missed messages would leave the globe subtly out of date.
 */
export function useLiveUpdates(enabled: boolean, onMessage: (message: LiveMessage) => void) {
  const [state, setState] = useState<LiveConnectionState>("connecting");
  const [lastMessageAt, setLastMessageAt] = useState<Date | null>(null);
  const handlerRef = useRef(onMessage);
  handlerRef.current = onMessage;

  useEffect(() => {
    if (!enabled) {
      setState("closed");
      return;
    }

    let disposed = false;
    let socket: WebSocket | null = null;
    let eventSource: EventSource | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let pingTimer: ReturnType<typeof setInterval> | null = null;
    let attempt = 0;

    const deliver = (raw: string) => {
      try {
        const message = JSON.parse(raw) as LiveMessage;
        setLastMessageAt(new Date());
        handlerRef.current(message);
      } catch {
        // Ignore unparseable frames rather than tearing down the connection.
      }
    };

    const scheduleReconnect = () => {
      if (disposed) return;
      attempt += 1;
      // Exponential backoff with jitter, so many tabs do not reconnect in lockstep.
      const backoff = Math.min(1000 * 2 ** attempt, MAX_BACKOFF_MS);
      const delay = backoff / 2 + Math.random() * (backoff / 2);
      reconnectTimer = setTimeout(connect, delay);
    };

    const connectSse = () => {
      if (disposed) return;
      try {
        eventSource = new EventSource(`${API_BASE_URL}/api/v1/live/sse`);
      } catch {
        setState("unsupported");
        return;
      }
      eventSource.onopen = () => {
        attempt = 0;
        setState("open");
        // Recovered from a gap: tell the caller to refetch current state.
        handlerRef.current({ type: "connection.resynchronise" });
      };
      eventSource.onmessage = (event) => deliver(event.data);
      eventSource.onerror = () => {
        eventSource?.close();
        eventSource = null;
        setState("closed");
        scheduleReconnect();
      };
    };

    const connect = () => {
      if (disposed) return;
      setState("connecting");

      if (typeof WebSocket === "undefined") {
        connectSse();
        return;
      }

      try {
        socket = new WebSocket(WS_URL);
      } catch {
        connectSse();
        return;
      }

      socket.onopen = () => {
        attempt = 0;
        setState("open");
        handlerRef.current({ type: "connection.resynchronise" });
        // The server drains inbound frames; this keeps intermediaries awake.
        pingTimer = setInterval(() => {
          if (socket?.readyState === WebSocket.OPEN) socket.send("ping");
        }, 25_000);
      };
      socket.onmessage = (event) => deliver(event.data as string);
      socket.onclose = () => {
        if (pingTimer) clearInterval(pingTimer);
        pingTimer = null;
        socket = null;
        setState("closed");
        scheduleReconnect();
      };
      socket.onerror = () => socket?.close();
    };

    connect();

    return () => {
      disposed = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (pingTimer) clearInterval(pingTimer);
      socket?.close();
      eventSource?.close();
    };
  }, [enabled]);

  return { state, lastMessageAt };
}
