import type { Agent, WorldEvent } from "@agentopolis/shared-types";
import Phaser from "phaser";

interface AgentSprite extends Phaser.GameObjects.Sprite {
  agentData: Agent;
  nameText: Phaser.GameObjects.Text;
  thoughtBubble?: Phaser.GameObjects.Container | undefined;
}

interface WorldSceneData {
  agents: Agent[];
  events: WorldEvent[];
  tileSize: number;
  mapWidth: number;
  mapHeight: number;
}

export class WorldScene extends Phaser.Scene {
  private agents: Map<string, AgentSprite> = new Map();
  private tileSize = 32;
  private mapWidth = 100;
  private mapHeight = 100;
  private selectedAgent: AgentSprite | null = null;
  private onAgentSelect: ((agent: Agent | null) => void) | null = null;

  constructor() {
    super({ key: "WorldScene" });
  }

  init(data: WorldSceneData) {
    this.tileSize = data.tileSize;
    this.mapWidth = data.mapWidth;
    this.mapHeight = data.mapHeight;
  }

  preload() {
    this.load.image("tiles", "/tilesets/basic.png");
    this.load.atlas("agents", "/sprites/agents.png", "/sprites/agents.json");
    this.load.image("selection", "/ui/selection.png");
    this.load.image("thought-bubble", "/ui/thought-bubble.png");
  }

  create() {
    this.createMap();
    this.createAgents();
    this.setupInput();
    this.setupCamera();
  }

  private createMap() {
    const graphics = this.add.graphics();
    graphics.fillStyle(0x1a1a2e);
    graphics.fillRect(0, 0, this.mapWidth * this.tileSize, this.mapHeight * this.tileSize);

    for (let x = 0; x < this.mapWidth; x++) {
      for (let y = 0; y < this.mapHeight; y++) {
        if ((x + y) % 2 === 0) {
          graphics.fillStyle(0x1f1f3a);
          graphics.fillRect(x * this.tileSize, y * this.tileSize, this.tileSize, this.tileSize);
        }
      }
    }

    this.add.existing(graphics);
  }

  private createAgents() {
    const agentColors = [
      0xff4444, 0x4488ff, 0x44ff44, 0xffcc00, 0xff44ff, 0x44ffff, 0xff8844, 0x88ff44,
    ] as const;

    for (const sprite of this.agents.values()) {
      sprite.destroy();
    }
    this.agents.clear();

    const agentData = (this.registry.get("agentData") as Agent[]) || [];

    for (const [index, agent] of agentData.entries()) {
      const color = agentColors[index % agentColors.length] as number;
      const sprite = this.createAgentSprite(agent, color);
      this.agents.set(agent.id, sprite);
    }
  }

  private createAgentSprite(agent: Agent, color: number): AgentSprite {
    const px = agent.position?.x ?? 0;
    const py = agent.position?.y ?? 0;
    const x = px * this.tileSize + this.tileSize / 2;
    const y = py * this.tileSize + this.tileSize / 2;

    const graphics = this.make.graphics({ x: 0, y: 0 });
    graphics.fillStyle(color);
    graphics.fillCircle(8, 8, 8);
    graphics.fillStyle(0x000000);
    graphics.fillCircle(8, 8, 4);
    graphics.generateTexture(`agent-${agent.id}`, 16, 16);
    graphics.destroy();

    const sprite = this.add.sprite(x, y, `agent-${agent.id}`) as AgentSprite;
    sprite.agentData = agent;
    sprite.setDepth(10);

    const nameText = this.add
      .text(x, y - 20, agent.name, {
        fontFamily: "VT323",
        fontSize: "10px",
        color: "#ffffff",
        stroke: "#000000",
        strokeThickness: 2,
      })
      .setOrigin(0.5)
      .setDepth(11);
    sprite.nameText = nameText;

    sprite.setInteractive({ useHandCursor: true });
    sprite.on("pointerdown", () => this.selectAgent(sprite));
    sprite.on("pointerover", () => this.showAgentTooltip());
    sprite.on("pointerout", () => this.hideAgentTooltip());

    this.tweens.add({
      targets: sprite,
      y: y - 3,
      duration: 1000 + Math.random() * 500,
      yoyo: true,
      repeat: -1,
      ease: "Sine.easeInOut",
    });

    return sprite;
  }

  private setupInput() {
    this.input.on("pointerdown", (_pointer: Phaser.Input.Pointer) => {
      const gameObjects = this.children.list;
      const hasAgent = gameObjects.some((go) => go.getData?.("isAgent"));
      if (!hasAgent) {
        this.selectAgent(null);
      }
    });

    this.input.keyboard?.on("keydown-ESC", () => {
      this.selectAgent(null);
    });
  }

  private setupCamera() {
    this.cameras.main.setBounds(
      0,
      0,
      this.mapWidth * this.tileSize,
      this.mapHeight * this.tileSize
    );
    this.cameras.main.zoom = 1;

    this.input.on(
      "wheel",
      (_pointer: Phaser.Input.Pointer, _: unknown, __: unknown, deltaY: number) => {
        const zoom = Phaser.Math.Clamp(this.cameras.main.zoom - deltaY * 0.001, 0.5, 3);
        this.cameras.main.zoom = zoom;
      }
    );

    this.input.on("pointermove", (pointer: Phaser.Input.Pointer) => {
      if (pointer.middleButtonDown()) {
        this.cameras.main.scrollX -= pointer.velocity.x / this.cameras.main.zoom;
        this.cameras.main.scrollY -= pointer.velocity.y / this.cameras.main.zoom;
      }
    });
  }

  private selectAgent(sprite: AgentSprite | null) {
    if (this.selectedAgent) {
      this.selectedAgent.clearTint();
      this.hideThoughtBubble(this.selectedAgent);
    }

    this.selectedAgent = sprite;

    if (sprite) {
      sprite.setTint(0xffff00);
      this.showThoughtBubble(sprite);
      this.onAgentSelect?.(sprite.agentData);
    } else {
      this.onAgentSelect?.(null);
    }
  }

  private showThoughtBubble(sprite: AgentSprite) {
    if (sprite.thoughtBubble) return;

    const bubble = this.add.container(sprite.x, sprite.y - 40);
    const bg = this.add.graphics();
    bg.fillStyle(0x0f0f1a, 0.9);
    bg.lineStyle(2, 0x4488ff);
    bg.fillRoundedRect(-60, -30, 120, 40, 4);
    bg.strokeRoundedRect(-60, -30, 120, 40, 4);

    const text = this.add
      .text(0, -10, sprite.agentData.currentGoal || "Ищу цель...", {
        fontFamily: "VT323",
        fontSize: "10px",
        color: "#4488ff",
        wordWrap: { width: 110 },
        align: "center",
      })
      .setOrigin(0.5);

    bubble.add([bg, text]);
    bubble.setDepth(20);
    sprite.thoughtBubble = bubble;

    this.tweens.add({
      targets: bubble,
      alpha: { from: 0, to: 1 },
      y: bubble.y - 10,
      duration: 200,
      ease: "Back.easeOut",
    });
  }

  private hideThoughtBubble(sprite: AgentSprite) {
    if (!sprite.thoughtBubble) return;

    this.tweens.add({
      targets: sprite.thoughtBubble,
      alpha: 0,
      y: sprite.thoughtBubble.y - 10,
      duration: 150,
      ease: "Back.easeIn",
      onComplete: () => {
        sprite.thoughtBubble?.destroy();
        sprite.thoughtBubble = undefined;
      },
    });
  }

  private showAgentTooltip() {
    // Tooltip handled by React overlay
  }

  private hideAgentTooltip() {
    // Tooltip handled by React overlay
  }

  updateAgentPosition(agentId: string, x: number, y: number) {
    const sprite = this.agents.get(agentId);
    if (!sprite) return;

    const targetX = x * this.tileSize + this.tileSize / 2;
    const targetY = y * this.tileSize + this.tileSize / 2;

    this.tweens.add({
      targets: sprite,
      x: targetX,
      y: targetY,
      duration: 500,
      ease: "Power2.easeOut",
      onUpdate: () => {
        sprite.nameText.setPosition(sprite.x, sprite.y - 20);
        if (sprite.thoughtBubble) {
          sprite.thoughtBubble.setPosition(sprite.x, sprite.y - 40);
        }
      },
    });

    sprite.agentData.position = { x, y };
  }

  updateAgentThought(agentId: string, thought: string) {
    const sprite = this.agents.get(agentId);
    if (!sprite || !sprite.thoughtBubble) return;

    const text = sprite.thoughtBubble.getAt(1) as Phaser.GameObjects.Text;
    if (text) {
      text.setText(thought);
    }
  }

  addAgent(agent: Agent) {
    const agentColors = [0xff4444, 0x4488ff, 0x44ff44, 0xffcc00] as const;
    const color = agentColors[this.agents.size % agentColors.length] as number;
    const sprite = this.createAgentSprite(agent, color);
    this.agents.set(agent.id, sprite);
  }

  removeAgent(agentId: string) {
    const sprite = this.agents.get(agentId);
    if (sprite) {
      sprite.nameText.destroy();
      sprite.thoughtBubble?.destroy();
      sprite.destroy();
      this.agents.delete(agentId);
    }
  }

  setAgentData(agents: Agent[]) {
    this.registry.set("agentData", agents);
    this.createAgents();
  }

  setOnAgentSelect(callback: (agent: Agent | null) => void) {
    this.onAgentSelect = callback;
  }

  getSelectedAgent(): Agent | null {
    return this.selectedAgent?.agentData || null;
  }

  centerOnAgent(agentId: string) {
    const sprite = this.agents.get(agentId);
    if (sprite) {
      this.cameras.main.centerOn(sprite.x, sprite.y);
    }
  }

  getWorldBounds() {
    return {
      width: this.mapWidth * this.tileSize,
      height: this.mapHeight * this.tileSize,
    };
  }
}
