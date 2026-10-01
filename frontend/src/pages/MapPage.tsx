import { useEffect } from 'react'
import { WorldMap } from '@/widgets/WorldMap/WorldMap'
import { AgentPanel } from '@/widgets/AgentPanel/AgentPanel'
import { ChatInput } from '@/widgets/ChatInput/ChatInput'
import { useWebSocket } from '@/features/agent-sync/api/useWebSocket'
import {
  useAgentStore,
  useSelectedAgent,
  useAgentThoughts,
  useAgentGoals,
  useWorldEvents,
  useConnectionStatus,
} from '@/features/agent-sync/model/store'
import { cn } from '@/lib/utils'

export function MapPage() {
  const { injectEvent } = useWebSocket()
  const agents = useAgentStore(s => Array.from(s.agents.values()))
  const selectedAgent = useSelectedAgent()
  const thoughts = useAgentThoughts(selectedAgent?.id)
  const goals = useAgentGoals(selectedAgent?.id)
  const events = useWorldEvents()
  const isConnected = useConnectionStatus()
  const setSelectedAgent = useAgentStore(s => s.setSelectedAgent)

  const handleAgentSelect = (agent: typeof selectedAgent) => {
    setSelectedAgent(agent?.id || null)
  }

  const handleAgentMove = (id: string, x: number, y: number) => {
    // Position sync handled by Phaser
  }

  const handleInjectEvent = (event: string, params?: Record<string, unknown>) => {
    injectEvent(event, params)
  }

  return (
    <div className="min-h-screen bg-pixel-darker pixel-font-body flex flex-col">
      <header className="header pixel-border-b px-4 py-3 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <h1 className="pixel-font-display text-lg text-pixel-red-400">
            AGENTOPOLIS
          </h1>
          <div className="hidden md:flex items-center gap-2 pixel-border px-3 py-1">
            <span className={cn(
              'w-2 h-2 rounded-full',
              isConnected ? 'bg-pixel-green-400' : 'bg-pixel-red-400'
            )} />
            <span className="pixel-font-body text-[8px] text-pixel-muted-foreground">
              {isConnected ? 'ONLINE' : 'OFFLINE'}
            </span>
          </div>
          <div className="flex items-center gap-2 pixel-border px-3 py-1">
            <span className="pixel-font-body text-[8px] text-pixel-secondary">
              АГЕНТОВ: {agents.length}
            </span>
            <span className="pixel-font-body text-[8px] text-pixel-secondary">
              СОБЫТИЙ: {events.length}
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button className="pixel-border px-3 py-1 pixel-font-body text-[8px] hover:bg-pixel-muted">
            СОХРАНИТЬ
          </button>
          <button className="pixel-border px-3 py-1 pixel-font-body text-[8px] hover:bg-pixel-muted">
            НАСТРОЙКИ
          </button>
        </div>
      </header>

      <main className="flex-1 flex overflow-hidden">
        <div className="world-map-container flex-1 min-w-0">
          <WorldMap
            agents={agents}
            selectedAgentId={selectedAgent?.id || null}
            onAgentSelect={handleAgentSelect}
            onAgentMove={handleAgentMove}
          />
        </div>

        <aside className={cn(
          'panel w-80 md:w-96 pixel-border-l flex flex-col',
          selectedAgent ? '' : 'border-l-2 border-pixel-border'
        )}>
          <AgentPanel
            agent={selectedAgent}
            thoughts={thoughts}
            goals={goals}
          />
          <div className="pixel-border-t p-3">
            <ChatInput onInjectEvent={handleInjectEvent} />
          </div>
        </aside>
      </main>
    </div>
  )
}