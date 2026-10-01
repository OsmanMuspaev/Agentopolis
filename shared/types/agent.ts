import { z } from 'zod'

export const AgentSchema = z.object({
  id: z.string().uuid(),
  name: z.string().min(1).max(50),
  personality: z.string().max(500),
  position: z.object({ x: z.number(), y: z.number() }),
  stats: z.object({
    health: z.number().min(0).max(100),
    energy: z.number().min(0).max(100),
    happiness: z.number().min(0).max(100),
  }),
  inventory: z.array(z.string()).default([]),
  currentGoal: z.string().optional(),
  memory: z.array(z.string()).default([]),
  createdAt: z.string().datetime(),
})

export type Agent = z.infer<typeof AgentSchema>

export const AgentThoughtSchema = z.object({
  agentId: z.string().uuid(),
  thought: z.string(),
  timestamp: z.string().datetime(),
  type: z.enum(['observation', 'plan', 'reflection', 'dialogue']),
})

export type AgentThought = z.infer<typeof AgentThoughtSchema>

export const AgentGoalSchema = z.object({
  id: z.string().uuid(),
  agentId: z.string().uuid(),
  description: z.string(),
  status: z.enum(['pending', 'active', 'completed', 'failed']),
  priority: z.number().min(1).max(10),
  createdAt: z.string().datetime(),
  completedAt: z.string().datetime().optional(),
})

export type AgentGoal = z.infer<typeof AgentGoalSchema>