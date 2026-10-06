import { z } from 'zod'
import { AgentSchema } from './agent'

export const WorldEventSchema = z.object({
  id: z.string().uuid(),
  type: z.enum(['weather', 'disaster', 'festival', 'resource', 'custom']),
  title: z.string(),
  description: z.string(),
  affectedArea: z.object({
    x: z.number(),
    y: z.number(),
    radius: z.number(),
  }).optional(),
  severity: z.number().min(1).max(10).default(5),
  startedAt: z.string().datetime(),
  endsAt: z.string().datetime().optional(),
  metadata: z.record(z.unknown()).default({}),
})

export type WorldEvent = z.infer<typeof WorldEventSchema>

export const MapChunkSchema = z.object({
  x: z.number(),
  y: z.number(),
  biome: z.enum(['plains', 'forest', 'mountain', 'water', 'desert', 'city']),
  buildings: z.array(z.string().uuid()).default([]),
  resources: z.record(z.number()).default({}),
  agents: z.array(z.string().uuid()).default([]),
})

export type MapChunk = z.infer<typeof MapChunkSchema>

export const BuildingSchema = z.object({
  id: z.string().uuid(),
  type: z.enum(['house', 'workshop', 'farm', 'tavern', 'tower', 'custom']),
  position: z.object({ x: z.number(), y: z.number() }),
  ownerId: z.string().uuid().optional(),
  level: z.number().min(1).max(10).default(1),
  health: z.number().min(0).max(100).default(100),
  createdAt: z.string().datetime(),
})

export type Building = z.infer<typeof BuildingSchema>

export const MapInfoSchema = z.object({
  width: z.number().int().positive(),
  height: z.number().int().positive(),
  // Row-major biome codes, indexed as tiles[x * height + y].
  // Codes: p=plains f=forest m=mountain w=water d=desert c=city
  tiles: z.string(),
})

export type MapInfo = z.infer<typeof MapInfoSchema>

export const WorldSnapshotSchema = z.object({
  timestamp: z.string().datetime(),
  agents: z.array(z.lazy(() => AgentSchema)),
  events: z.array(WorldEventSchema),
  chunks: z.array(MapChunkSchema),
  buildings: z.array(BuildingSchema),
  map: MapInfoSchema,
})

export type WorldSnapshot = z.infer<typeof WorldSnapshotSchema>