import { useEffect, useCallback } from 'react'
import { WSMessage } from '@shared/types'
import { wsClient } from './websocket'
import {
  useAgentStore,
  useSelectedAgent,
  useAgentThoughts,
  useAgentGoals,
} from '../model/store'

export function useWebSocket() {
  const setAgents = useAgentStore(s => s.setAgents)
  const updateAgent = useAgentStore(s => s.updateAgent)
  const removeAgent = useAgentStore(s => s.removeAgent)
  const addThought = useAgentStore(s => s.addThought)
  const updateGoal = useAgentStore(s => s.updateGoal)
  const setEvents = useAgentStore(s => s.setEvents)
  const addEvent = useAgentStore(s => s.addEvent)
  const setConnected = useAgentStore(s => s.setConnected)
  const applySnapshot = useAgentStore(s => s.applySnapshot)

  const handleMessage = useCallback((message: WSMessage) => {
    switch (message.type) {
      case 'sync:full':
        applySnapshot(message.payload)
        break

      case 'agent:spawn':
        updateAgent(message.payload)
        break

      case 'agent:move':
        // Position updates handled by Phaser directly
        break

      case 'agent:think':
        addThought(message.payload)
        break

      case 'agent:speak':
        // Chat messages could be stored separately
        break

      case 'world:event':
        addEvent(message.payload)
        break

      case 'error':
        console.error('[WS] Server error:', message.payload)
        break
    }
  }, [updateAgent, addThought, updateGoal, addEvent, applySnapshot])

  useEffect(() => {
    let mounted = true

    const connect = async () => {
      try {
        await wsClient.connect()
        if (mounted) setConnected(true)
      } catch (e) {
        console.error('[WS] Connection failed:', e)
        if (mounted) setConnected(false)
      }
    }

    const unsubscribe = wsClient.onMessage(handleMessage)
    connect()

    return () => {
      mounted = false
      unsubscribe()
      wsClient.disconnect()
      setConnected(false)
    }
  }, [handleMessage, setConnected])

  const injectEvent = useCallback((event: string, params?: Record<string, unknown>) => {
    wsClient.injectEvent(event, params)
  }, [])

  return { injectEvent, isConnected: wsClient.isConnected }
}