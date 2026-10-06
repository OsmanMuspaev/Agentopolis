import { type Envelope, type WSMessage, WSMessageSchema } from "@agentopolis/shared-types";

type MessageHandler = (message: WSMessage) => void;

function defaultWsUrl(): string {
  const explicit = import.meta.env.VITE_WS_URL as string | undefined;
  if (explicit) return explicit;
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${protocol}//${window.location.host}/ws/connect`;
}

export class WebSocketClient {
  private ws: WebSocket | null = null;
  private url: string;
  private handlers: Set<MessageHandler> = new Set();
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;

  constructor(url = defaultWsUrl()) {
    this.url = url;
  }

  connect(): Promise<void> {
    if (
      this.ws &&
      (this.ws.readyState === WebSocket.CONNECTING || this.ws.readyState === WebSocket.OPEN)
    ) {
      return Promise.resolve();
    }
    return new Promise((resolve, reject) => {
      try {
        const socket = new WebSocket(this.url);
        this.ws = socket;
        const isCurrent = () => this.ws === socket;

        socket.onopen = () => {
          console.log("[WS] Connected");
          this.reconnectAttempts = 0;
          this.requestSync();
          resolve();
        };

        socket.onmessage = (event) => {
          if (!isCurrent()) return;
          try {
            const envelope: Envelope<WSMessage> = JSON.parse(event.data);
            const result = WSMessageSchema.safeParse(envelope.message);
            if (result.success) {
              for (const handler of this.handlers) {
                handler(result.data);
              }
            } else {
              console.warn("[WS] Invalid message:", result.error);
            }
          } catch (e) {
            console.error("[WS] Parse error:", e);
          }
        };

        socket.onclose = () => {
          if (!isCurrent()) return;
          console.log("[WS] Disconnected");
          this.attemptReconnect();
        };

        socket.onerror = () => {
          if (!isCurrent()) return;
          console.error("[WS] Connection error");
          reject(new Error("websocket error"));
        };
      } catch (e) {
        reject(e);
      }
    });
  }

  private attemptReconnect() {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      console.error("[WS] Max reconnect attempts reached");
      return;
    }

    this.reconnectAttempts++;
    const delay = this.reconnectDelay * 2 ** (this.reconnectAttempts - 1);
    console.log(`[WS] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`);

    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      this.connect().catch(() => {});
    }, delay);
  }

  private requestSync() {
    this.send({
      type: "sync:request",
      payload: { clientId: crypto.randomUUID() },
    });
  }

  send(message: WSMessage) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      const envelope: Envelope<WSMessage> = {
        id: crypto.randomUUID(),
        timestamp: new Date().toISOString(),
        message,
      };
      this.ws.send(JSON.stringify(envelope));
    }
  }

  injectEvent(event: string, params?: Record<string, unknown>) {
    this.send({
      type: "user:inject",
      payload: { event, params },
    });
  }

  onMessage(handler: MessageHandler) {
    this.handlers.add(handler);
    return () => this.handlers.delete(handler);
  }

  disconnect() {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    const socket = this.ws;
    this.ws = null;
    socket?.close();
  }

  get isConnected() {
    return this.ws?.readyState === WebSocket.OPEN;
  }
}

export const wsClient = new WebSocketClient();
