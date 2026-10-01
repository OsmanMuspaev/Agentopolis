import { type Envelope, type WSMessage, WSMessageSchema } from "@agentopolis/shared-types";

type MessageHandler = (message: WSMessage) => void;

export class WebSocketClient {
  private ws: WebSocket | null = null;
  private url: string;
  private handlers: Set<MessageHandler> = new Set();
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;

  constructor(url = "ws://localhost:8000/ws") {
    this.url = url;
  }

  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(this.url);

        this.ws.onopen = () => {
          console.log("[WS] Connected");
          this.reconnectAttempts = 0;
          this.requestSync();
          resolve();
        };

        this.ws.onmessage = (event) => {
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

        this.ws.onclose = () => {
          console.log("[WS] Disconnected");
          this.attemptReconnect();
        };

        this.ws.onerror = (error) => {
          console.error("[WS] Error:", error);
          reject(error);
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

    setTimeout(() => this.connect(), delay);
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
    this.ws?.close();
    this.ws = null;
  }

  get isConnected() {
    return this.ws?.readyState === WebSocket.OPEN;
  }
}

export const wsClient = new WebSocketClient();
