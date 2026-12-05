// Shapes of the JSON produced by the Python engine; see views.py.

export type Direction = "up" | "left" | "right" | "down";

export interface Choice { label: string; enabled: boolean; direction: Direction }

export interface Stat { name: string; base: number; effective: number }

export interface Effect {
  name: string; icon: string; kind: "buff" | "debuff";
  duration: number | null; quantity: number; text: string;
}

export interface Equipment {
  slot: number; slot_name: string; level: number; rarity: number;
  rarity_name: string; icon: string; enchant_count: number;
  reforge_count: number; stats: { name: string; value: number }[]; text: string;
  weapon?: { damage_type: string; low: number; high: number };
}

export interface Skill {
  name: string; icon: string; level: number; sp_cost: number;
  once_per_battle: boolean; description: string;
  affordable?: boolean; used?: boolean;
}

export interface Trait { name: string; icon: string; level: number; description: string }

export interface Item { name: string; icon: string; description: string }

export interface Cost {
  gold: number; runes: number; affordable: boolean;
  materials: { rarity: number; rarity_name: string; count: number }[];
}

/** Something a shop offers; choice is the label that selects it, if any. */
export interface Offer {
  choice: string | null; title: string; description: string;
  icon: { category: string; key: string } | null;
  cost: Cost | null; equipment: Equipment | null;
}

export interface Character {
  name: string; specialization: string | null; level: number;
  exp: number; next_level_exp: number;
  hp: number; max_hp: number; sp: number; max_sp: number;
  gold: number; line_of_credit: number; runes: number;
  stats: Stat[]; equipment: (Equipment | null)[];
  materials: { rarity: number; rarity_name: string; count: number }[];
  traits: Trait[]; skills: Skill[]; effects: Effect[];
  items: Item[];
}

export interface Monster {
  name: string; level: number; elite: boolean; type: string; image: string;
  hp_percent: number; effects: Effect[];
  hp?: number; max_hp?: number; stats?: Stat[];
}

export interface Quest {
  level: number; remaining_monsters: string[]; complete: boolean;
  gold_reward: number; exp_reward: number; treasure_reward: number;
}

/** Screen-specific data; which fields are present depends on the state. */
export interface Screen {
  shop?: string; name?: string; level?: number;
  mode?: string | null; offers?: Offer[];
  shops?: { shop: string; name: string }[];
  items?: Item[];
  quest?: Quest | null;
  encounters?: number; rune_level?: number; room?: number; time?: number;
  traits?: Trait[];
  skills?: (Skill & { current?: Skill | null; next?: Skill })[];
  current?: Equipment; new?: Equipment;
  differences?: { name: string; delta: number }[];
  average_damage_delta?: number; damage_type_change?: boolean;
}

export interface TowerFloor { floor: number; locked: boolean; faction: number; quest: boolean }

export interface View {
  state: string; scene: string; choices: Choice[];
  floor: number; frontier: number; tower: TowerFloor[];
  infinity_dungeon: boolean; time: number; time_to_refresh: number;
  tower_update_ready: boolean;
  character: Character; monster: Monster | null; screen: Screen; text: string;
}

export interface GameEvent {
  type: string; text: string;
  actor?: "character" | "monster"; target?: "character" | "monster";
  amount?: number; [key: string]: unknown;
}

/** What the engine returns after every request. */
export interface Snapshot {
  seed: number; history: string[]; view: View; events: GameEvent[];
}
