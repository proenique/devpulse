import { getToken } from "./api.js";

let socket: WebSocket | null = null;

export function connectWebSocket(onUpdate: () => Promise<void>): void {
  const token = getToken();
  if (!token) return;

  if (socket) {
    socket.close();
  }

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const url = `${protocol}//${window.location.host}/ws/pulse/?token=${encodeURIComponent(token)}`;
  socket = new WebSocket(url);

  socket.onmessage = async () => {
    await onUpdate();
  };

  socket.onclose = () => {
    socket = null;
  };
}

export function disconnectWebSocket(): void {
  if (socket) {
    socket.close();
    socket = null;
  }
}
