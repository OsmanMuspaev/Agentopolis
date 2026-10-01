import { useEffect, useRef, useState, useCallback } from 'react'
import Phaser from 'phaser'
import { WorldScene } from '@/features/world-map/WorldScene'
import { Agent } from '@shared/types'
import { cn } from '@/lib/utils'

interface WorldMapProps {
  agents: Agent[]
  selectedAgentId: string | null
  onAgentSelect: (agent: Agent | null) => void
  onAgentMove: (id: string, x: number, y: number) => void
  className?: string
}

export function WorldMap({
  agents,
  selectedAgentId,
  onAgentSelect,
  onAgentMove,
  className,
}: WorldMapProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const gameRef = useRef<Phaser.Game | null>(null)
  const sceneRef = useRef<WorldScene | null>(null)
  const [isReady, setIsReady] = useState(false)

  useEffect(() => {
    if (!containerRef.current || gameRef.current) return

    const config: Phaser.Types.Core.GameConfig = {
      type: Phaser.CANVAS,
      parent: containerRef.current,
      width: '100%',
      height: '100%',
      backgroundColor: '#0f0f1a',
      pixelArt: true,
      antialias: false,
      roundPixels: true,
      scene: [WorldScene],
      scale: {
        mode: Phaser.Scale.RESIZE,
        autoCenter: Phaser.Scale.CENTER_BOTH,
      },
      physics: {
        default: 'arcade',
        arcade: {
          debug: false,
        },
      },
      render: {
        pixelArt: true,
        antialias: false,
        roundPixels: true,
      },
    }

    const game = new Phaser.Game(config)
    gameRef.current = game

    game.events.once('ready', () => {
      const scene = game.scene.getScene('WorldScene') as WorldScene
      sceneRef.current = scene
      scene.setOnAgentSelect(onAgentSelect)
      scene.setOnAgentMove(onAgentMove)
      scene.setAgentData(agents)
      setIsReady(true)
    })

    return () => {
      game.destroy(true)
      gameRef.current = null
      sceneRef.current = null
      setIsReady(false)
    }
  }, [])

  useEffect(() => {
    if (!sceneRef.current || !isReady) return
    sceneRef.current.setAgentData(agents)
  }, [agents, isReady])

  useEffect(() => {
    if (!sceneRef.current || !isReady) return
    if (selectedAgentId) {
      sceneRef.current.centerOnAgent(selectedAgentId)
    }
  }, [selectedAgentId, isReady])

  return (
    <div
      ref={containerRef}
      className={cn(
        'relative w-full h-full bg-pixel-darker pixelated',
        className
      )}
      style={{ width: '100%', height: '100%' }}
    >
      {!isReady && (
        <div className="absolute inset-0 flex items-center justify-center z-10">
          <div className="text-center pixel-font-body text-lg text-pixel-muted-foreground">
            <div className="animate-pulse mb-4">▓▓▓</div>
            <p>Загрузка мира...</p>
          </div>
        </div>
      )}
    </div>
  )
}