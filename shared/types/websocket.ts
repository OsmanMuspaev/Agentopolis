import { z } from 'zod'
import { AgentSchema, AgentThoughtSchema, AgentGoalSchema } from './agent'
import { WorldEventSchema } from './world'
import { WorldSnapshotSchema } from './world'

export const WSMessageSchema = z.discriminatedUnion('type', [
  z.object({ type: z.literal('agent:spawn'), payload: AgentSchema }),
  z.object({ type: z.literal('agent:move'), payload: z.object({ id: z.string().uuid(), x: z.number(), y: z.number() }) }),
  z.object({ type: z.literal('agent:think'), payload: AgentThoughtSchema }),
  z.object({ type: z.literal('agent:goal'), payload: AgentGoalSchema }),
  z.object({ type: z.literal('agent:speak'), payload: z.object({ from: z.string().uuid(), to: z.string().uuid(), text: z.string() }) }),
  z.object({ type: z.literal('world:event'), payload: WorldEventSchema }),
  z.object({ type: z.literal('user:inject'), payload: z.object({ event: z.string(), params: z.record(z.unknown()).optional() }) }),
  z.object({ type: z.literal('sync:full'), payload: WorldSnapshotSchema }),
  z.object({ type: z.literal('sync:request'), payload: z.object({ clientId: z.string().uuid() }) }),
  z.object({ type: z.literal('error'), payload: z.object({ code: z.string(), message: z.string() }) }),
])

export type WSMessage = z.infer<typeof WSMessageSchema>

export const MessageIdSchema = z.string().uuid()
export type MessageId = z.infer<typeof MessageIdSchema>

export interface Envelope<T extends WSMessage> {
  id: MessageId
  timestamp: string
  message: T
}