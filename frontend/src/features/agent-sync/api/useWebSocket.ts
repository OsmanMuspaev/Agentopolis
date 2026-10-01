import type { WSMessage } from "@agentopolis/shared-types";
import { useCallback, useEffect } from "react";
import { useAgentStore } from "../model/store";
import { wsClient } from "./websocket";

export function useWebSocket() {
  const updateAgent = useAgentStore((s) => s.updateAgent);
  const addThought = useAgentStore((s) => s.addThought);
  const addEvent = useAgentStore((s) => s.addEvent);
  const setConnected = useAgentStore((s) => s.setConnected);
  const applySnapshot = useAgentStore((s) => s.applySnapshot);

  const handleMessage = useCallback(
    (message: WSMessage) => {
      switch (message.type) {
        case "sync:full":
          applySnapshot(message.payload as Parameters<typeof applySnapshot>[0]);
          break;

        case "agent:spawn":
          updateAgent(message.payload as Parameters<typeof updateAgent>[0]);
          break;

        case "agent:move":
          break;

        case "agent:think":
          addThought(message.payload as Parameters<typeof addThought>[0]);
          break;

        case "agent:speak":
          break;

        case "world:event":
          addEvent(message.payload as Parameters<typeof addEvent>[0]);
          break;

        case "error":
          console.error("[WS] Server error:", message.payload);
          break;
      }
    },
    [updateAgent, addThought, addEvent, applySnapshot]
  );

  useEffect(() => {
    let mounted = true;

    const connect = async () => {
      try {
        await wsClient.connect();
        if (mounted) setConnected(true);
      } catch (e) {
        console.error("[WS] Connection failed:", e);
        if (mounted) setConnected(false);
      }
    };

    const unsubscribe = wsClient.onMessage(handleMessage);
    connect();

    return () => {
      mounted = false;
      unsubscribe();
      wsClient.disconnect();
      setConnected(false);
    };
  }, [handleMessage, setConnected]);

  const injectEvent = useCallback((event: string, params?: Record<string, unknown>) => {
    wsClient.injectEvent(event, params);
  }, []);

  return { injectEvent, isConnected: wsClient.isConnected };
}
