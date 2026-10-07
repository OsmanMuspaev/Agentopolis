import { WorldScene } from "@/features/world-map/WorldScene";
import { cn } from "@/lib/utils";
import type { Agent, Building, MapInfo, WorldEvent } from "@agentopolis/shared-types";
import Phaser from "phaser";
import { useEffect, useRef, useState } from "react";

interface WorldMapProps {
  agents: Agent[];
  map: MapInfo | null;
  buildings: Building[];
  selectedAgentId: string | null;
  lastEvent: WorldEvent | null;
  lastSpeak: { id: number; from: string; text: string } | null;
  onAgentSelect: (agent: Agent | null) => void;
  className?: string;
}

export function WorldMap({
  agents,
  map,
  buildings,
  selectedAgentId,
  lastEvent,
  lastSpeak,
  onAgentSelect,
  className,
}: WorldMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const gameRef = useRef<Phaser.Game | null>(null);
  const sceneRef = useRef<WorldScene | null>(null);
  const selectRef = useRef(onAgentSelect);
  const flashedEventRef = useRef<string | null>(null);
  const flashedSpeakRef = useRef<number | null>(null);
  const [isReady, setIsReady] = useState(false);

  selectRef.current = onAgentSelect;

  // Create the game exactly once; every later change goes through the scene API.
  useEffect(() => {
    const parent = containerRef.current;
    if (!parent || gameRef.current) return;

    const config: Phaser.Types.Core.GameConfig = {
      type: Phaser.AUTO,
      parent,
      backgroundColor: "#0f0f1a",
      pixelArt: true,
      roundPixels: true,
      scene: [WorldScene],
      scale: {
        mode: Phaser.Scale.RESIZE,
        autoCenter: Phaser.Scale.CENTER_BOTH,
      },
      render: {
        pixelArt: true,
        antialias: false,
        roundPixels: true,
      },
    };

    const game = new Phaser.Game(config);
    gameRef.current = game;

    const readyHandler = () => {
      const scene = game.scene.getScene("WorldScene") as WorldScene;
      if (!scene) return;
      sceneRef.current = scene;
      scene.setOnAgentSelect((agent) => selectRef.current(agent));
      if (import.meta.env.DEV) {
        (window as unknown as Record<string, unknown>).__agentopolisScene = scene;
      }
      setIsReady(true);
    };

    game.events.once("ready", readyHandler);

    return () => {
      game.destroy(true);
      gameRef.current = null;
      sceneRef.current = null;
      if (import.meta.env.DEV) {
        (window as unknown as Record<string, unknown>).__agentopolisScene = undefined;
      }
      setIsReady(false);
    };
  }, []);

  useEffect(() => {
    if (!isReady) return;
    sceneRef.current?.setWorld(map, buildings);
  }, [isReady, map, buildings]);

  useEffect(() => {
    if (!isReady) return;
    sceneRef.current?.syncAgents(agents);
  }, [isReady, agents]);

  useEffect(() => {
    if (!isReady) return;
    sceneRef.current?.selectById(selectedAgentId);
  }, [isReady, selectedAgentId]);

  useEffect(() => {
    if (!isReady || !lastEvent) return;
    if (flashedEventRef.current === lastEvent.id) return;
    flashedEventRef.current = lastEvent.id;
    sceneRef.current?.flashEvent(lastEvent);
  }, [isReady, lastEvent]);

  useEffect(() => {
    if (!isReady || !lastSpeak) return;
    if (flashedSpeakRef.current === lastSpeak.id) return;
    flashedSpeakRef.current = lastSpeak.id;
    sceneRef.current?.showSpeakBubble(lastSpeak.from, lastSpeak.text);
  }, [isReady, lastSpeak]);

  return (
    <div
      ref={containerRef}
      className={cn("relative w-full h-full bg-pixel-darker pixelated", className)}
      style={{ width: "100%", height: "100%" }}
    >
      {!isReady && (
        <div className="absolute inset-0 flex items-center justify-center z-10">
          <div className="text-center pixel-font-body text-lg text-pixel-muted-foreground">
            <div className="animate-pulse mb-4">▓▓▓</div>
            <p>Загрузка мира...</p>
          </div>
        </div>
      )}
      <div className="scanlines pointer-events-none absolute inset-0 z-20" />
      <div className="vignette pointer-events-none absolute inset-0 z-20" />
    </div>
  );
}
