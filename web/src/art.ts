// Maps the engine's art keys to image files; see bin/import-art.

export const STYLES = { dcss: "Dungeon Crawl", isaiah658: "Pocket Monsters" } as const;
export type Style = keyof typeof STYLES;

const ASSETS = new URL("../../assets/", import.meta.url).href;
const DEFAULT: Style = "dcss";

// Styles that have their own art in a category; others use the default.
const STYLED: Record<string, Style[]> = {
  scenes: ["dcss", "isaiah658"],
  shopkeepers: ["dcss"],
  heroes: ["dcss"],
};

function styled(category: string, style: Style, key: string) {
  const chosen = STYLED[category].includes(style) ? style : DEFAULT;
  return `${ASSETS}${category}/${chosen}/${key}.png`;
}

export const art = {
  monster: (key: string, style: Style) => key.startsWith("boss")
    ? `${ASSETS}bosses/${key}.png` : `${ASSETS}monsters/${style}/${key}.png`,
  scene: (key: string, style: Style) => styled("scenes", style, key),
  shopkeeper: (key: string, style: Style) => styled("shopkeepers", style, key),
  hero: (specialization: string | null, style: Style) =>
    styled("heroes", style, (specialization ?? "strength").toLowerCase()),
  shopfront: (key: string) => `${ASSETS}shopfronts/${key}.png`,
  icon: (category: string, key: string) => `${ASSETS}icons/${category}/${key}.png`,
};
