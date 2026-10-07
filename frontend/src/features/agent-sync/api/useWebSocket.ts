import type { WSMessage } from "@agentopolis/shared-types";
import { useCallback, useEffect } from "react";
import { useAgentStore } from "../model/store";
import { wsClient } from "./websocket";

export function useWebSocket() {
  const updateAgent = useAgentStore((s) => s.updateAgent);
  const moveAgent = useAgentStore((s) => s.moveAgent);
  const addThought = useAgentStore((s) => s.addThought);
  const upsertGoal = useAgentStore((s) => s.upsertGoal);
  const addEvent = useAgentStore((s) => s.addEvent);
  const addSpeak = useAgentStore((s) => s.addSpeak);
  const setConnected = useAgentStore((s) => s.setConnected);
  const applySnapshot = useAgentStore((s) => s.applySnapshot);

  const handleMessage = useCallback(
    (message: WSMessage) => {
      switch (message.type) {
        case "sync:full":
          applySnapshot(message.payload);
          break;

        case "agent:spawn":
          updateAgent(message.payload);
          break;

        case "agent:move":
          moveAgent(message.payload.id, message.payload.x, message.payload.y);
          break;

        case "agent:think":
          addThought(message.payload);
          break;

        case "agent:goal":
          upsertGoal(message.payload);
          break;

        case "agent:speak":
          addSpeak(message.payload);
          break;

        case "world:event":
          addEvent(message.payload);
          break;

        case "error":
          console.error("[WS] Server error:", message.payload);
          break;
      }
    },
    [updateAgent, moveAgent, addThought, upsertGoal, addEvent, addSpeak, applySnapshot]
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
