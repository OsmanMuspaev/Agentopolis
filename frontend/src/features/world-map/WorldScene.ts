import type { Agent, Building, MapInfo, WorldEvent } from "@agentopolis/shared-types";
import Phaser from "phaser";

const TILE = 32;
const AGENT_COLORS = 8;

type BiomeCode = "p" | "f" | "m" | "w" | "d" | "c";

interface SceneData {
  map?: MapInfo | null;
  buildings?: Building[];
}

interface AgentSprite extends Phaser.GameObjects.Sprite {
  agentData: Agent;
  nameText: Phaser.GameObjects.Text;
  shadow: Phaser.GameObjects.Ellipse;
  bubble?: Phaser.GameObjects.Container | undefined;
  bubbleText?: Phaser.GameObjects.Text | undefined;
  speakBubble?: Phaser.GameObjects.Container | undefined;
  moving: boolean;
  baseY: number;
}

/** Deterministic value in [0, 1). */
function hash01(x: number, y: number, seed: number): number {
  let n = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(seed, 1442695041)) | 0;
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  n = n ^ (n >>> 16);
  return (n >>> 0) / 4294967296;
}

const PROP_FRAMES = {
  oak: 0,
  pine: 1,
  rock: 2,
  bush: 3,
  cactus: 4,
  lamp: 5,
  well: 6,
  flowers: 7,
  bench: 8,
  dryBush: 9,
} as const;

/** Props that look better with a soft ground shadow. */
const TALL_PROPS = new Set<number>([
  PROP_FRAMES.oak,
  PROP_FRAMES.pine,
  PROP_FRAMES.rock,
  PROP_FRAMES.bush,
  PROP_FRAMES.cactus,
  PROP_FRAMES.lamp,
  PROP_FRAMES.well,
  PROP_FRAMES.bench,
]);

type GroundKind =
  | "deepWater"
  | "shallowWater"
  | "shore"
  | "road"
  | "plaza"
  | "sidewalk"
  | "yard"
  | "terrain";

type CityKind = "road" | "plaza" | "sidewalk" | "yard";

export class WorldScene extends Phaser.Scene {
  private agents: Map<string, AgentSprite> = new Map();
  private mapInfo: MapInfo | null = null;
  private buildings: Building[] = [];
  private selectedIndex: string | null = null;
  private onAgentSelect: ((agent: Agent | null) => void) | null = null;
  private tileIndices: Record<string, number> = {};
  private downPoint = new Phaser.Math.Vector2();
  private panning = false;
  private lastPointer = new Phaser.Math.Vector2();
  private ready = false;
  private downOnAgent = false;
  private pendingAgents: Agent[] = [];
  private propCount = 0;
  private groundLayer: Phaser.Tilemaps.TilemapLayer | null = null;
  private waterTimer: Phaser.Time.TimerEvent | null = null;
  private waterCells: Array<{ x: number; y: number }> = [];
  private waterBaseIndex = 8;
  private waterAltIndex = 9;
  private waterFlip = false;

  constructor() {
    super({ key: "WorldScene" });
  }

  init(data: SceneData) {
    if (data.map) this.mapInfo = data.map;
    if (data.buildings) this.buildings = data.buildings;
  }

  preload() {
    this.load.json("manifest", "/assets/manifest.json");
    this.load.image("tiles", "/assets/tiles.png");
    this.load.spritesheet("props", "/assets/props.png", {
      frameWidth: TILE,
      frameHeight: TILE,
    });
    this.load.spritesheet("agents", "/assets/agents.png", {
      frameWidth: 16,
      frameHeight: 24,
    });
    this.load.spritesheet("icons", "/assets/icons.png", {
      frameWidth: 16,
      frameHeight: 16,
    });
    this.load.image("selection", "/assets/ui/selection.png");
    this.load.image("bubble", "/assets/ui/bubble.png");
    for (const name of ["house", "tavern", "workshop", "tower", "farm"]) {
      this.load.image(`building_${name}`, `/assets/buildings/${name}.png`);
    }
  }

  create() {
    const manifest = this.cache.json.get("manifest") as
      | { tiles?: Record<string, number> }
      | undefined;
    this.tileIndices = manifest?.tiles ?? {};

    this.ready = true;
    if (this.mapInfo) this.renderWorld();
    this.setupInput();
    if (this.pendingAgents.length) this.applyAgents();
  }

  // --------------------------------------------------------------------- #
  // World rendering                                                        #
  // --------------------------------------------------------------------- #
  setWorld(map: MapInfo | null, buildings: Building[]) {
    this.mapInfo = map;
    this.buildings = buildings;
    if (this.ready && map) this.renderWorld();
  }

  private tileIndex(name: string, fallback: number): number {
    return this.tileIndices[name] ?? fallback;
  }

  /**
   * Layout of the settlement: a plaza around the tower, a cross of dirt
   * streets plus a ring road, paved sidewalks around them and garden blocks
   * in between. A little hash jitter keeps the grid organic.
   */
  private cityKindFor(x: number, y: number): CityKind {
    const dx = Math.abs(x - 50);
    const dy = Math.abs(y - 50);
    if (dx <= 2 && dy <= 2) return "plaza";
    if (x === 50 || y === 50 || x === 44 || x === 56 || y === 44 || y === 56) {
      return "road";
    }

    let kind: CityKind;
    if (Math.hypot(dx, dy) >= 11.2) {
      kind = "sidewalk"; // paved rim around the town
    } else {
      kind = "yard";
      outer: for (let ox = -1; ox <= 1; ox++) {
        for (let oy = -1; oy <= 1; oy++) {
          if (ox === 0 && oy === 0) continue;
          const nx = x + ox;
          const ny = y + oy;
          if (
            nx === 50 ||
            ny === 50 ||
            nx === 44 ||
            nx === 56 ||
            ny === 44 ||
            ny === 56 ||
            (Math.abs(nx - 50) <= 2 && Math.abs(ny - 50) <= 2)
          ) {
            kind = "sidewalk";
            break outer;
          }
        }
      }
    }

    const j = hash01(x, y, 71);
    if (kind === "yard" && j < 0.08) return "sidewalk";
    if (kind === "sidewalk" && j < 0.06 && Math.hypot(dx, dy) < 11.2) return "yard";
    return kind;
  }

  private grassTileIndex(a: number): number {
    if (a > 0.94) return this.tileIndex("grass_flowers", 2);
    if (a > 0.75) return this.tileIndex("grass_c", 10);
    if (a > 0.5) return this.tileIndex("grass_d", 11);
    return this.tileIndex("grass_a", 0);
  }

  private tileIndexFor(kind: GroundKind, code: BiomeCode, x: number, y: number): number {
    const a = hash01(x, y, 11);
    const b = hash01(x, y, 29);
    switch (kind) {
      case "deepWater":
        return this.tileIndex("water_a", 8) + (a > 0.5 ? 1 : 0);
      case "shallowWater":
        return this.tileIndex("water_shallow", 16);
      case "shore":
        return a > 0.6 ? this.tileIndex("sand_ripple", 13) : this.tileIndex("sand", 4);
      case "road":
        return this.tileIndex("dirt", 7);
      case "plaza":
        return this.tileIndex("cobble_plaza", 18);
      case "sidewalk":
        return b > 0.5 ? this.tileIndex("cobble_alt", 14) : this.tileIndex("cobble", 6);
      case "yard":
        return this.grassTileIndex(a);
      case "terrain":
        break;
    }
    switch (code) {
      case "f":
        return a > 0.72
          ? this.tileIndex("forest_floor_alt", 15)
          : a > 0.5
            ? this.tileIndex("forest_floor", 3)
            : this.tileIndex("grass_b", 1);
      case "m":
        return b > 0.84
          ? this.tileIndex("rock_snow", 12)
          : a > 0.72
            ? this.tileIndex("rock_alt", 17)
            : this.tileIndex("rock", 5);
      case "d":
        return a > 0.6 ? this.tileIndex("sand_ripple", 13) : this.tileIndex("sand", 4);
      default:
        return this.grassTileIndex(a);
    }
  }

  private renderWorld() {
    const map = this.mapInfo;
    if (!map) return;

    this.tweens.killAll();
    this.children.removeAll();
    this.agents.clear();
    this.waterTimer?.remove();
    this.waterTimer = null;

    const { width, height, tiles } = map;
    const occupiedCells = new Set(this.buildings.map((b) => `${b.position.x},${b.position.y}`));
    const codes: BiomeCode[][] = [];
    const kinds: GroundKind[][] = [];

    // Pass 1: biome codes + settlement layout.
    for (let y = 0; y < height; y++) {
      const codeRow: BiomeCode[] = [];
      const kindRow: GroundKind[] = [];
      for (let x = 0; x < width; x++) {
        const code = (tiles[x * height + y] ?? "p") as BiomeCode;
        codeRow.push(code);
        let kind: GroundKind;
        if (code === "w") {
          kind = "deepWater";
        } else if (code === "c") {
          kind = this.cityKindFor(x, y);
          if (kind !== "plaza" && occupiedCells.has(`${x},${y}`)) kind = "yard";
        } else {
          kind = "terrain";
        }
        kindRow.push(kind);
      }
      codes.push(codeRow);
      kinds.push(kindRow);
    }

    // Pass 2: shorelines (land next to water) and shallow water.
    const inBounds = (x: number, y: number) => x >= 0 && y >= 0 && x < width && y < height;
    const dirs = [
      [-1, 0],
      [1, 0],
      [0, -1],
      [0, 1],
    ] as const;
    for (let y = 0; y < height; y++) {
      const kindRow = kinds[y];
      const codeRow = codes[y];
      if (!kindRow || !codeRow) continue;
      for (let x = 0; x < width; x++) {
        const kind = kindRow[x];
        if (kind === "deepWater") {
          const landNear = dirs.some(([ox, oy]) => {
            const nx = x + ox;
            const ny = y + oy;
            return inBounds(nx, ny) && (codes[ny]?.[nx] ?? "w") !== "w";
          });
          if (landNear) kindRow[x] = "shallowWater";
        } else if (kind === "terrain" || kind === "yard") {
          const waterNear = dirs.some(([ox, oy]) => {
            const nx = x + ox;
            const ny = y + oy;
            return inBounds(nx, ny) && codes[ny]?.[nx] === "w";
          });
          if (waterNear && codeRow[x] !== "m") kindRow[x] = "shore";
        }
      }
    }

    const grid: number[][] = [];
    const waterCells: Array<{ x: number; y: number }> = [];
    for (let y = 0; y < height; y++) {
      const kindRow = kinds[y];
      const codeRow = codes[y];
      const row: number[] = [];
      for (let x = 0; x < width; x++) {
        const kind = kindRow?.[x] ?? "terrain";
        const code = codeRow?.[x] ?? "p";
        row.push(this.tileIndexFor(kind, code, x, y));
        if (kind === "deepWater") waterCells.push({ x, y });
      }
      grid.push(row);
    }

    const tilemap = this.make.tilemap({
      tileWidth: TILE,
      tileHeight: TILE,
      width,
      height,
    });
    const tileset = tilemap.addTilesetImage("ground", "tiles", TILE, TILE, 0, 0);
    if (!tileset) return;
    const layer = tilemap.createBlankLayer("ground", tileset);
    if (!layer) return;
    layer.putTilesAt(grid, 0, 0);
    layer.setDepth(0);
    this.groundLayer = layer;
    this.waterCells = waterCells;
    this.waterBaseIndex = this.tileIndex("water_a", 8);
    this.waterAltIndex = this.tileIndex("water_b", 9);
    this.startWaterAnimation();

    this.addProps(kinds, codes, width, height, occupiedCells);
    this.addBuildings();
    this.addWaterSparkle(codes, width, height);
    this.setupCameraBounds(width, height);
    this.applyAgents();
  }

  /** Slowly alternates the deep-water frames so the sea feels alive. */
  private startWaterAnimation() {
    if (!this.waterCells.length) return;
    this.waterTimer = this.time.addEvent({
      delay: 700,
      loop: true,
      callback: () => {
        const layer = this.groundLayer;
        if (!layer) return;
        this.waterFlip = !this.waterFlip;
        const index = this.waterFlip ? this.waterAltIndex : this.waterBaseIndex;
        for (const cell of this.waterCells) {
          layer.putTileAt(index, cell.x, cell.y, false);
        }
      },
    });
  }

  private addProps(
    kinds: GroundKind[][],
    codes: BiomeCode[][],
    width: number,
    height: number,
    occupiedCells: Set<string>
  ) {
    this.propCount = 0;

    for (let x = 0; x < width; x++) {
      for (let y = 0; y < height; y++) {
        if (occupiedCells.has(`${x},${y}`)) continue;
        const kind = kinds[y]?.[x];
        if (!kind || kind === "deepWater" || kind === "shallowWater") continue;
        if (kind === "road") continue;
        const code = codes[y]?.[x] ?? "p";

        const roll = hash01(x, y, 7);
        const px = x * TILE + TILE / 2;
        const py = y * TILE + TILE;
        let frame: number | null = null;

        if (kind === "plaza") {
          if (roll < 0.06) frame = PROP_FRAMES.well;
          else if (roll < 0.16) frame = PROP_FRAMES.bench;
        } else if (kind === "yard") {
          // City garden blocks.
          if (roll < 0.1) frame = PROP_FRAMES.flowers;
          else if (roll < 0.15) frame = PROP_FRAMES.bush;
          else if (roll < 0.18) frame = PROP_FRAMES.oak;
          else if (roll < 0.21) frame = PROP_FRAMES.bench;
        } else if (kind === "sidewalk") {
          if ((x + y) % 4 === 0 && roll < 0.55) frame = PROP_FRAMES.lamp;
          else if (roll > 0.95) frame = PROP_FRAMES.bench;
        } else if (kind === "shore") {
          if (roll < 0.03) frame = PROP_FRAMES.rock;
        } else if (code === "f") {
          if (roll < 0.16) frame = PROP_FRAMES.oak;
          else if (roll < 0.24) frame = PROP_FRAMES.pine;
          else if (roll < 0.28) frame = PROP_FRAMES.bush;
        } else if (code === "p") {
          if (roll < 0.024) frame = PROP_FRAMES.oak;
          else if (roll < 0.04) frame = PROP_FRAMES.bush;
          else if (roll < 0.08) frame = PROP_FRAMES.flowers;
          else if (roll < 0.09) frame = PROP_FRAMES.rock;
        } else if (code === "m") {
          if (roll < 0.05) frame = PROP_FRAMES.rock;
        } else if (code === "d") {
          if (roll < 0.035) frame = PROP_FRAMES.cactus;
          else if (roll < 0.09) frame = PROP_FRAMES.dryBush;
        }

        if (frame === null) continue;
        const sprite = this.add.image(px, py, "props", frame);
        sprite.setOrigin(0.5, 1);
        sprite.setDepth(py);
        if (TALL_PROPS.has(frame)) {
          const w = Math.min(sprite.width * 0.6, 26);
          const shadow = this.add.ellipse(px, py - 1, w, 7, 0x000000, 0.25);
          shadow.setDepth(py - 0.1);
        }
        this.propCount += 1;
      }
    }
  }

  private addBuildings() {
    for (const building of this.buildings) {
      const key = `building_${building.type}`;
      if (!this.textures.exists(key)) continue;
      const px = building.position.x * TILE + TILE / 2;
      const py = building.position.y * TILE + TILE;
      const sprite = this.add.image(px, py, key);
      sprite.setOrigin(0.5, 1);
      sprite.setDepth(py);

      // Soft contact shadow keeps buildings glued to the ground.
      const w = sprite.width * 0.8;
      const shadow = this.add.ellipse(px, py - 1, w, 8, 0x000000, 0.3);
      shadow.setDepth(py - 0.1);
    }
  }

  private addWaterSparkle(codes: BiomeCode[][], width: number, height: number) {
    for (let x = 0; x < width; x++) {
      for (let y = 0; y < height; y++) {
        if (codes[y]?.[x] !== "w") continue;
        if (hash01(x, y, 101) > 0.06) continue;
        const sparkle = this.add.circle(x * TILE + TILE / 2, y * TILE + TILE / 2, 2, 0xa8d8f0, 0.7);
        sparkle.setAlpha(0);
        sparkle.setDepth(1);
        this.tweens.add({
          targets: sparkle,
          alpha: { from: 0, to: 0.55 },
          duration: 1400 + hash01(x, y, 5) * 1800,
          yoyo: true,
          repeat: -1,
          delay: hash01(x, y, 9) * 2000,
        });
      }
    }
  }

  private setupCameraBounds(width: number, height: number) {
    const cam = this.cameras.main;
    cam.setBounds(0, 0, width * TILE, height * TILE);
    if (!cam.scrollX && !cam.scrollY) {
      cam.centerOn(50 * TILE, 50 * TILE);
      cam.setZoom(1.25);
    }
  }

  // --------------------------------------------------------------------- #
  // Agents                                                                 #
  // --------------------------------------------------------------------- #
  private agentFrameIndex(agent: Agent): number {
    let hash = 0;
    for (let i = 0; i < agent.id.length; i++) {
      hash = (hash * 31 + agent.id.charCodeAt(i)) | 0;
    }
    return Math.abs(hash) % AGENT_COLORS;
  }

  private targetOf(agent: Agent): { x: number; y: number } {
    return {
      x: agent.position.x * TILE + TILE / 2,
      y: agent.position.y * TILE + TILE,
    };
  }

  syncAgents(agents: Agent[]) {
    this.pendingAgents = agents;
    if (!this.ready) return;
    this.applyAgents();
  }

  private applyAgents() {
    if (!this.ready) return;
    const agents = this.pendingAgents;
    const seen = new Set<string>();

    for (const agent of agents) {
      seen.add(agent.id);
      const existing = this.agents.get(agent.id);
      if (!existing) {
        this.createAgentSprite(agent);
        continue;
      }
      existing.agentData = agent;
      const target = this.targetOf(agent);
      const moved =
        Math.abs(existing.x - target.x) > 0.5 || Math.abs(existing.baseY - target.y) > 0.5;
      if (moved) this.tweenTo(existing, target, agent);
      this.refreshBubble(existing);
    }

    for (const [id, sprite] of this.agents) {
      if (seen.has(id)) continue;
      sprite.shadow.destroy();
      sprite.nameText.destroy();
      if (sprite.bubble) sprite.bubble.destroy();
      if (sprite.speakBubble) sprite.speakBubble.destroy();
      sprite.destroy();
      this.agents.delete(id);
    }
  }

  private tweenTo(sprite: AgentSprite, target: { x: number; y: number }, agent: Agent) {
    const from = { x: sprite.x, y: sprite.baseY };
    const duration = Phaser.Math.Clamp(
      Phaser.Math.Distance.Between(from.x, from.y, target.x, target.y) * 90,
      220,
      900
    );

    this.tweens.killTweensOf(sprite);
    sprite.moving = true;
    sprite.setFrame(this.agentFrameIndex(agent) * 2 + 1);

    this.tweens.add({
      targets: sprite,
      x: target.x,
      baseY: target.y,
      duration,
      ease: "Linear",
      onComplete: () => {
        sprite.moving = false;
        sprite.setFrame(this.agentFrameIndex(agent) * 2);
        this.refreshBubble(sprite);
      },
    });
  }

  private createAgentSprite(agent: Agent): AgentSprite {
    const target = this.targetOf(agent);
    const frame = this.agentFrameIndex(agent) * 2;

    const shadow = this.add.ellipse(target.x, target.y - 2, 18, 7, 0x000000, 0.32);
    shadow.setDepth(target.y - 0.05);

    const sprite = this.add.sprite(target.x, target.y, "agents", frame) as AgentSprite;
    sprite.setOrigin(0.5, 1);
    sprite.agentData = agent;
    sprite.moving = false;
    sprite.baseY = target.y;
    sprite.shadow = shadow;
    sprite.setDepth(target.y + 0.5);

    const nameText = this.add
      .text(target.x, target.y - 30, agent.name, {
        fontFamily: "VT323, monospace",
        fontSize: "14px",
        color: "#ffffff",
        stroke: "#141026",
        strokeThickness: 4,
      })
      .setOrigin(0.5, 1)
      .setDepth(1e5);
    sprite.nameText = nameText;

    sprite.setInteractive({ useHandCursor: true });
    sprite.on(
      "pointerdown",
      (
        _pointer: Phaser.Input.Pointer,
        _lx: number,
        _ly: number,
        event: Phaser.Types.Input.EventData
      ) => {
        event.stopPropagation();
        this.downOnAgent = true;
        this.selectAgent(sprite);
      }
    );

    this.tweens.add({
      targets: sprite,
      y: target.y - 2,
      duration: 900 + Math.random() * 600,
      yoyo: true,
      repeat: -1,
      ease: "Sine.easeInOut",
    });

    this.agents.set(agent.id, sprite);
    return sprite;
  }

  update(_time: number, delta: number) {
    if (!this.agents.size) return;
    for (const sprite of this.agents.values()) {
      if (!sprite.scene) continue;
      sprite.shadow.setPosition(sprite.x, sprite.baseY - 2);
      sprite.nameText.setPosition(sprite.x, sprite.baseY - 30);
      if (sprite.bubble) sprite.bubble.setPosition(sprite.x, sprite.baseY - 46);
      if (sprite.speakBubble) sprite.speakBubble.setPosition(sprite.x, sprite.baseY - 68);
      if (sprite.moving) {
        const frame = Math.floor(this.time.now / 150) % 2;
        sprite.setFrame(this.agentFrameIndex(sprite.agentData) * 2 + frame);
      } else if (sprite.frame.name !== String(this.agentFrameIndex(sprite.agentData) * 2)) {
        sprite.setFrame(this.agentFrameIndex(sprite.agentData) * 2);
      }
    }
    void delta;
  }

  private refreshBubble(sprite: AgentSprite) {
    if (this.selectedIndex !== sprite.agentData.id) return;
    if (!sprite.bubble) {
      this.showThoughtBubble(sprite);
      return;
    }
    const goal = sprite.agentData.currentGoal?.trim();
    sprite.bubbleText?.setText(goal ? `“${goal}”` : "ищу цель…");
  }

  private showThoughtBubble(sprite: AgentSprite) {
    if (sprite.bubble) return;
    const goal = sprite.agentData.currentGoal?.trim();

    const container = this.add.container(sprite.x, sprite.baseY - 46);
    const bg = this.add.image(0, 0, "bubble");
    const text = this.add
      .text(0, -4, goal ? `“${goal}”` : "ищу цель…", {
        fontFamily: "VT323, monospace",
        fontSize: "15px",
        color: "#8fc3e8",
        align: "center",
        wordWrap: { width: 104 },
      })
      .setOrigin(0.5);
    container.add([bg, text]);
    container.setDepth(1e6);
    container.setAlpha(0);

    sprite.bubble = container;
    sprite.bubbleText = text;

    this.tweens.add({
      targets: container,
      alpha: 1,
      duration: 160,
      ease: "Back.easeOut",
    });
  }

  private hideThoughtBubble(sprite: AgentSprite) {
    if (!sprite.bubble) return;
    const bubble = sprite.bubble;
    sprite.bubble = undefined;
    sprite.bubbleText = undefined;
    this.tweens.add({
      targets: bubble,
      alpha: 0,
      duration: 120,
      onComplete: () => bubble.destroy(),
    });
  }

  private selectAgent(sprite: AgentSprite | null) {
    if (this.selectedIndex) {
      const prev = this.agents.get(this.selectedIndex);
      prev?.clearTint();
      prev?.setScale(1);
      if (prev) this.hideThoughtBubble(prev);
    }

    this.selectedIndex = sprite?.agentData.id ?? null;

    if (sprite) {
      sprite.setTint(0xffffaa);
      this.showThoughtBubble(sprite);
      this.onAgentSelect?.(sprite.agentData);
    } else {
      this.cameras.main.stopFollow();
      this.onAgentSelect?.(null);
    }
  }

  // --------------------------------------------------------------------- #
  // Input                                                                  #
  // --------------------------------------------------------------------- #
  private setupInput() {
    this.input.on("pointerdown", (pointer: Phaser.Input.Pointer) => {
      this.downPoint.set(pointer.x, pointer.y);
      this.lastPointer.set(pointer.x, pointer.y);
      this.panning = false;
    });

    this.input.on("pointermove", (pointer: Phaser.Input.Pointer) => {
      if (!pointer.isDown) return;
      const total = Phaser.Math.Distance.Between(
        this.downPoint.x,
        this.downPoint.y,
        pointer.x,
        pointer.y
      );
      if (total > 8) this.panning = true;
      if (!this.panning) return;

      const cam = this.cameras.main;
      cam.scrollX -= (pointer.x - this.lastPointer.x) / cam.zoom;
      cam.scrollY -= (pointer.y - this.lastPointer.y) / cam.zoom;
      this.lastPointer.set(pointer.x, pointer.y);
    });

    this.input.on("pointerup", (pointer: Phaser.Input.Pointer) => {
      const startedOnAgent = this.downOnAgent;
      this.downOnAgent = false;
      if (this.panning) return;
      const hits = this.input.hitTestPointer(pointer) as Phaser.GameObjects.GameObject[];
      const onAgent = hits.some((obj) => this.agents.has((obj as AgentSprite).agentData?.id ?? ""));
      if (!onAgent && !startedOnAgent) this.selectAgent(null);
    });

    this.input.on(
      "wheel",
      (_pointer: Phaser.Input.Pointer, _objs: unknown, _dx: number, dy: number) => {
        const cam = this.cameras.main;
        const pointer = this.input.activePointer;
        const before = {
          x: cam.scrollX + pointer.x / cam.zoom,
          y: cam.scrollY + pointer.y / cam.zoom,
        };
        const zoom = Phaser.Math.Clamp(cam.zoom - dy * 0.0012, 0.5, 3);
        cam.setZoom(zoom);
        cam.scrollX = before.x - pointer.x / zoom;
        cam.scrollY = before.y - pointer.y / zoom;
      }
    );

    const keyboard = this.input.keyboard;
    keyboard?.on("keydown-ESC", () => this.selectAgent(null));

    const pan = { up: false, down: false, left: false, right: false };
    const bind = (code: string, key: keyof typeof pan) => {
      keyboard?.on(`keydown-${code}`, () => {
        pan[key] = true;
      });
      keyboard?.on(`keyup-${code}`, () => {
        pan[key] = false;
      });
    };
    bind("W", "up");
    bind("S", "down");
    bind("A", "left");
    bind("D", "right");
    bind("UP", "up");
    bind("DOWN", "down");
    bind("LEFT", "left");
    bind("RIGHT", "right");

    this.events.on(Phaser.Scenes.Events.UPDATE, (_t: number, delta: number) => {
      const dx = (pan.right ? 1 : 0) - (pan.left ? 1 : 0);
      const dy = (pan.down ? 1 : 0) - (pan.up ? 1 : 0);
      if (!dx && !dy) return;
      const cam = this.cameras.main;
      const speed = ((delta / 16) * 6) / cam.zoom;
      cam.scrollX += dx * speed;
      cam.scrollY += dy * speed;
    });
  }

  // --------------------------------------------------------------------- #
  // Public API                                                             #
  // --------------------------------------------------------------------- #
  setOnAgentSelect(callback: (agent: Agent | null) => void) {
    this.onAgentSelect = callback;
  }

  focusAgent(agentId: string) {
    const sprite = this.agents.get(agentId);
    if (sprite) {
      this.cameras.main.centerOn(sprite.x, sprite.baseY - 16);
    }
  }

  agentScreenPositions(): { id: string; x: number; y: number }[] {
    const cam = this.cameras.main;
    const view = cam.worldView;
    return Array.from(this.agents.entries()).map(([id, sprite]) => ({
      id,
      x: (sprite.x - view.x) * cam.zoom,
      y: (sprite.y - view.y) * cam.zoom,
    }));
  }

  selectById(agentId: string | null) {
    if (!agentId) {
      this.selectAgent(null);
      return;
    }
    const sprite = this.agents.get(agentId);
    if (sprite && this.selectedIndex !== agentId) this.selectAgent(sprite);
  }

  flashEvent(event: WorldEvent) {
    const area = event.affectedArea;
    const cx = ((area?.x ?? 50) + 0.5) * TILE;
    const cy = ((area?.y ?? 50) + 0.5) * TILE;
    const radius = (area?.radius ?? 8) * TILE;

    const ring = this.add.circle(cx, cy, radius, 0x000000, 0);
    ring.setStrokeStyle(3, 0xff4444, 0.9);
    ring.setDepth(1e7);
    ring.setScale(0.04);
    this.tweens.add({
      targets: ring,
      scale: 1,
      alpha: 0,
      duration: 950,
      ease: "Cubic.easeOut",
      onComplete: () => ring.destroy(),
    });
  }

  /** Transient amber bubble above an agent for one spoken dialogue line. */
  showSpeakBubble(agentId: string, text: string) {
    const sprite = this.agents.get(agentId);
    if (!sprite) return;

    if (sprite.speakBubble) {
      sprite.speakBubble.destroy();
      sprite.speakBubble = undefined;
    }

    const short = text.length > 80 ? `${text.slice(0, 77)}…` : text;
    const container = this.add.container(sprite.x, sprite.baseY - 68);
    const bg = this.add.image(0, 0, "bubble");
    const label = this.add
      .text(0, -4, short, {
        fontFamily: "VT323, monospace",
        fontSize: "14px",
        color: "#ffd27a",
        align: "center",
        wordWrap: { width: 104 },
      })
      .setOrigin(0.5);
    container.add([bg, label]);
    container.setDepth(1e6 + 1);
    container.setAlpha(0);

    sprite.speakBubble = container;

    this.tweens.add({
      targets: container,
      alpha: 1,
      duration: 180,
      ease: "Back.easeOut",
    });

    this.time.delayedCall(3800, () => {
      if (!container.scene) return;
      this.tweens.add({
        targets: container,
        alpha: 0,
        duration: 300,
        onComplete: () => {
          container.destroy();
          if (sprite.speakBubble === container) sprite.speakBubble = undefined;
        },
      });
    });
  }
}
