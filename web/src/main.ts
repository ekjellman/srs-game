// The browser UI: draws the engine's views and sends the player's choices.
import { Engine } from "./engine";
import { art, STYLES, type Style } from "./art";
import type {
  Character, Choice, Cost, Direction, Equipment, GameEvent, Offer, Skill, Snapshot, Trait, View,
} from "./types";

const SAVE_KEY = "srs-save";
const STYLE_KEY = "srs-style";
const LOG_LIMIT = 300;
const ARROWS: Record<Direction, string> = { up: "▲", left: "◀", right: "▶", down: "▼" };
const KEYS: Record<string, Direction> = {
  ArrowUp: "up", ArrowLeft: "left", ArrowRight: "right", ArrowDown: "down",
  w: "up", a: "left", d: "right", s: "down",
};
// States in which a monster faces the hero.
const BATTLE_STATES = new Set(["COMBAT", "USE_SKILL", "USE_ITEM", "LEVEL_UP", "LEVEL_UP_SKILL"]);

const $ = <T extends HTMLElement = HTMLElement>(selector: string) =>
  document.querySelector(selector) as T;

/** Builds an element from an HTML string, escaping interpolated values. */
function html(strings: TemplateStringsArray, ...values: unknown[]): string {
  return strings.reduce((out, s, i) => out + s + (i < values.length ? escape(values[i]) : ""), "");
}
/** Marks a string as already-safe HTML for the html tag. */
class Raw { constructor(readonly value: string) {} }
const raw = (value: string) => new Raw(value);
function escape(value: unknown): string {
  if (value instanceof Raw) return value.value;
  if (Array.isArray(value)) return value.map(escape).join("");
  return String(value ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

let style: Style = (localStorage.getItem(STYLE_KEY) as Style) in STYLES
  ? localStorage.getItem(STYLE_KEY) as Style : "dcss";
let snapshot: Snapshot | null = null;
let busy = false;
let tab = "gear";

const engine = new Engine((message) => { $("#loading").textContent = message; });

///
// Playing
///

async function run(request: Promise<Snapshot>) {
  busy = true;
  $("#dpad").classList.add("busy");
  try {
    snapshot = await request;
    localStorage.setItem(SAVE_KEY, JSON.stringify({ seed: snapshot.seed, history: snapshot.history }));
    render(snapshot.view);
    log(snapshot.events);
    animate(snapshot.events);
  } catch (error) {
    $("#dialog").innerHTML = html`<p class="error">The engine failed: ${String(error)}</p>`;
    console.error(error);
  } finally {
    busy = false;
    $("#dpad").classList.remove("busy");
  }
}

function choose(direction: Direction) {
  if (busy || !snapshot || !$("#overlay").hidden) return;
  const index = snapshot.view.choices.findIndex((c) => c.direction === direction);
  if (index < 0 || !snapshot.view.choices[index].enabled) return;
  const button = $(`.choice[data-direction="${direction}"]`);
  button.classList.add("pressed");
  setTimeout(() => button.classList.remove("pressed"), 120);
  run(engine.choose(index));
}

function chooseLabel(label: string) {
  const choice = snapshot?.view.choices.find((c) => c.label === label);
  if (choice) choose(choice.direction);
}

function startGame(seed: number) {
  $("#log").innerHTML = "";
  closeMenu();
  run(engine.newGame(seed));
}

function randomSeed() {
  return 1 + Math.floor(Math.random() * 2 ** 31);
}

function dailySeed() {
  const today = new Date();
  return today.getFullYear() * 10000 + (today.getMonth() + 1) * 100 + today.getDate();
}

///
// Rendering
///

function render(view: View) {
  renderStatus(view);
  renderStage(view);
  renderDialog(view);
  renderChoices(view);
  renderHero(view.character);
  renderTower(view);
  renderTab(view.character);
}

function renderStatus(view: View) {
  const refresh = view.tower_update_ready
    ? html`<span class="ready">Tower update ready</span>`
    : html`<span>Tower update in <b>${view.time_to_refresh}</b></span>`;
  $("#status").innerHTML = html`
    <span>Floor <b>${view.floor}</b>${view.frontier > view.floor ? ` (best ${view.frontier})` : ""}</span>
    <span>Time <b>${view.time}</b></span>
    ${raw(refresh)}
    <span>Seed <b>${snapshot?.seed}</b></span>`;
}

function setImage(img: HTMLImageElement, src: string, targetHeight: number) {
  // Scale pixel art by a whole number, as close to the target height as fits.
  img.onload = () => {
    const scale = Math.max(1, Math.round(targetHeight / img.naturalHeight));
    img.style.width = `${img.naturalWidth * scale}px`;
    img.style.height = `${img.naturalHeight * scale}px`;
  };
  if (img.getAttribute("src") !== src) img.src = src;
  else img.onload(new Event("load"));
}

function stageHeight() {
  return $("#stage").clientHeight;
}

function renderStage(view: View) {
  const height = stageHeight();
  $<HTMLImageElement>("#backdrop").src = art.scene(view.scene, style);
  setImage($<HTMLImageElement>("#hero-actor img"),
           art.hero(view.character.specialization, style), height * 0.42);
  $("#hero-actor").classList.toggle("hidden", view.state === "CHAR_CREATE");

  const foe = $("#foe-actor");
  const foeImage = $<HTMLImageElement>("#foe-actor img");
  const shop = view.screen.shop;
  if (view.monster && BATTLE_STATES.has(view.state)) {
    setImage(foeImage, art.monster(view.monster.image, style),
             height * (view.monster.image.startsWith("boss") ? 0.6 : 0.45));
    foeImage.alt = view.monster.name;
    foe.classList.remove("hidden");
    renderNameplate(view);
  } else if (shop && view.state === "SHOP") {
    setImage(foeImage, art.shopkeeper(shop, style), height * 0.42);
    foeImage.alt = view.screen.name ?? "";
    foe.classList.remove("hidden");
    $("#nameplate").innerHTML = html`<b>${view.screen.name}</b>
      <span class="muted">· level ${view.screen.level}</span>`;
  } else {
    foe.classList.add("hidden");
    $("#nameplate").innerHTML = view.state === "SHOP_WARNING" && shop
      ? html`<b>A hidden ${view.screen.name}</b>` : "";
  }

  const shops = view.state === "TOWN" ? view.screen.shops ?? [] : [];
  $("#shopfronts").innerHTML = shops.map((s) => html`
    <div class="shopfront" data-label="${s.name}" style="cursor: pointer">
      <img src="${art.shopfront(s.shop)}" style="width: ${height * 0.2}px">${s.name}
    </div>`).join("");
  $("#shopfronts").querySelectorAll<HTMLElement>(".shopfront").forEach((element) => {
    element.onclick = () => chooseLabel(element.dataset.label!);
  });
}

function hpClass(current: number, maximum: number) {
  const percent = (100 * current) / maximum;
  return percent > 75 ? "" : percent > 50 ? "mid" : percent > 25 ? "low" : "crit";
}

function bar(kind: string, current: number, maximum: number, label: string) {
  const width = Math.max(0, Math.min(100, (100 * current) / Math.max(1, maximum)));
  const extra = kind === "hp" ? hpClass(current, maximum) : "";
  return html`<div class="bar ${kind} ${extra}"><i style="width: ${width}%"></i><span>${label}</span></div>`;
}

function effectIcons(effects: { name: string; icon: string; kind: string; duration: number | null; text: string }[]) {
  return effects.map((e) => html`
    <span class="effect ${e.kind}" title="${e.text}">
      <img src="${art.icon("effects", e.icon)}" alt="${e.name}">
      ${e.duration !== null ? raw(html`<small>${e.duration}</small>`) : ""}
    </span>`).join("");
}

function renderNameplate(view: View) {
  const m = view.monster!;
  const hp = m.hp !== undefined && m.max_hp !== undefined
    ? `${Math.ceil(m.hp)} / ${m.max_hp}` : `${m.hp_percent}%`;
  $("#nameplate").innerHTML = html`
    <div>${m.elite ? raw(`<span class="elite">★ Elite</span> `) : ""}<b>${m.name}</b>
      <span class="muted">· ${m.type}</span></div>
    ${raw(bar("hp", m.hp_percent, 100, hp))}
    <div class="effects">${raw(effectIcons(m.effects))}</div>`;
}

function itemBody(item: Equipment, title: string) {
  const weapon = item.weapon
    ? html`<p>${item.weapon.damage_type} ${item.weapon.low}–${item.weapon.high} damage</p>` : "";
  return html`
      <h3><img class="framed r${item.rarity}" src="${art.icon("equipment", item.icon)}">
        <span>${title}<br><span class="r${item.rarity}">${item.rarity_name} ${item.slot_name}</span></span>
        <span class="key">Lv ${item.level}${"★".repeat(item.enchant_count)}</span></h3>
      ${raw(weapon)}
      <p>${item.stats.map((s) => `${s.name} ${s.value}`).join(" · ")}</p>`;
}

/** A clickable card for a choice, marked with its direction. */
function choiceCard(view: View, label: string, body: string, enabled = true) {
  const choice = view.choices.find((c) => c.label === label);
  const key = choice ? ARROWS[choice.direction] : "";
  return html`<div class="card${enabled && choice ? "" : " static"}" data-label="${label}">
    ${raw(body.replace("</h3>", html`<span class="key">${key}</span></h3>`))}</div>`;
}

function skillBody(skill: Skill, extra = "") {
  return html`<h3><img src="${art.icon("skills", skill.icon)}">${skill.name}
      <span class="muted">Lv ${skill.level}</span></h3>
    <p>${skill.description}</p>
    <p>${skill.sp_cost} SP${skill.once_per_battle ? " · once per battle" : ""}${extra}</p>`;
}

function traitBody(trait: Trait) {
  return html`<h3><img src="${art.icon("traits", trait.icon)}">${trait.name}
      <span class="muted">${trait.level ? `Lv ${trait.level} → ${trait.level + 1}` : "New"}</span></h3>
    <p>${trait.description}</p>`;
}

const SHOP_PROMPTS: Record<string, string> = {
  trading: "The mysterious trader wants materials, not gold.",
  "enchant-armor": "Which armor should be enchanted?",
  "reforge-armor": "Which armor should be reforged?",
  "forget-skill": "Which skill should you forget?",
  buying: "Buy this?",
  crafting: "Fresh from the crafthall. Keep it?",
};

function offerIcon(offer: Offer): string | null {
  if (offer.choice === "Mysterious Trader") return art.shopkeeper("mysterious-trader", style);
  return offer.icon ? art.icon(offer.icon.category, offer.icon.key) : null;
}

function costHtml(cost: Cost | null) {
  if (!cost) return "";
  const parts: string[] = [];
  if (cost.gold) parts.push(html`<span><img class="tiny" src="${art.icon("items", "gold-sack")}">${cost.gold}</span>`);
  for (const m of cost.materials) {
    if (m.count) parts.push(html`<span class="r${m.rarity}" title="${m.rarity_name} materials">
      <img class="tiny framed r${m.rarity}" src="${art.icon("misc", "material")}">${m.count}</span>`);
  }
  if (cost.runes) parts.push(html`<span><img class="tiny" src="${art.icon("items", "corrupted-rune")}">${cost.runes}</span>`);
  if (!parts.length) parts.push(html`<span>Free</span>`);
  return html`<div class="cost ${cost.affordable ? "" : "pricey"}">${raw(parts.join(""))}
    ${cost.affordable ? "" : raw(html`<span class="error">can't afford</span>`)}</div>`;
}

function offerBody(offer: Offer) {
  const item = offer.equipment;
  const icon = offerIcon(offer);
  const image = !icon ? "" : item
    ? html`<img class="framed r${item.rarity}" src="${icon}">` : html`<img src="${icon}">`;
  const title = item && offer.choice && /#\d$/.test(offer.choice)
    ? html`<span class="r${item.rarity}">${offer.title}</span> <span class="muted">Lv ${item.level}</span>`
    : html`${offer.title}`;
  const stats = item ? html`<p>${item.weapon ? `${item.weapon.damage_type} ${item.weapon.low}–${item.weapon.high} · ` : ""}${item.stats.map((s) => `${s.name} ${s.value}`).join(" · ")}</p>` : "";
  return html`<h3>${raw(image)}<span>${raw(title)}</span></h3>
    ${offer.description ? raw(html`<p>${offer.description}</p>`) : ""}${raw(stats)}${raw(costHtml(offer.cost))}`;
}

function comparisonHtml(view: View, keepLabel: string, keepTitle: string, extra = "") {
  const s = view.screen;
  const deltas = (s.differences ?? []).map((d) => html`
    <span class="delta ${d.delta > 0 ? "up" : "down"}">${d.delta > 0 ? "+" : ""}${d.delta} ${d.name}</span>`);
  if (s.average_damage_delta) {
    const d = s.average_damage_delta;
    deltas.push(html`<span class="delta ${d > 0 ? "up" : "down"}">${d > 0 ? "+" : ""}${d.toFixed(1)} average damage</span>`);
  }
  return html`<div class="cards">
    ${raw(choiceCard(view, "Keep Current", itemBody(s.current!, "Equipped")))}
    ${raw(choiceCard(view, keepLabel, itemBody(s.new!, keepTitle) + extra))}
    </div><p>${raw(deltas.join(" · ") || "No difference in stats.")}${s.damage_type_change ? " · Changes damage type!" : ""}</p>`;
}

function shopHtml(view: View) {
  const s = view.screen;
  const prompt = SHOP_PROMPTS[s.mode ?? ""];
  const intro = prompt ? html`<p>${prompt}</p>` : "";
  if (s.mode === "buying") {
    const buy = s.offers?.[0];
    return intro + comparisonHtml(view, "Buy", "For sale", buy ? costHtml(buy.cost) : "");
  }
  if (s.mode === "crafting") return intro + comparisonHtml(view, "Keep New", "Crafted");
  const offers = s.offers ?? [];
  if (!offers.length) return intro + html`<div class="text">${view.text}</div>`;
  return intro + html`<div class="cards">${raw(offers.map((offer) => {
    const card = choiceCard(view, offer.choice ?? "", offerBody(offer), !!offer.choice);
    return offer.cost && !offer.cost.affordable ? card.replace('class="card', 'class="card pricey') : card;
  }).join(""))}</div>`;
}

function renderDialog(view: View) {
  const dialog = $("#dialog");
  const s = view.screen;
  let content: string;
  if (view.state === "LOOT_EQUIPMENT" && s.current && s.new) {
    content = comparisonHtml(view, "Keep New", "Found");
  } else if (view.state === "SHOP" && s.offers) {
    content = shopHtml(view);
  } else if (view.state === "USE_ITEM" && s.items) {
    content = html`<p>Use which item?</p><div class="cards">${raw(s.items.map((item, i) =>
      choiceCard(view, `Use Item #${i + 1}`, html`<h3><img src="${art.icon("items", item.icon)}">${item.name}</h3>
        <p>${item.description}</p>`)).join(""))}</div>`;
  } else if (view.state === "LEVEL_UP" && s.traits) {
    content = html`<p>Level up! Choose a trait.</p><div class="cards">
      ${raw(s.traits.map((t) => choiceCard(view, t.name, traitBody(t))).join(""))}</div>`;
  } else if (view.state === "LEVEL_UP_SKILL" && s.skills) {
    const cards = s.skills.map((option) => choiceCard(view, option.name,
      skillBody(option.next!, option.current ? "" : " · new skill")));
    cards.unshift(choiceCard(view, "Improve stats",
      html`<h3>Improve stats</h3><p>Add 1 to all stats.</p>`));
    content = html`<p>Choose a skill to learn or improve.</p><div class="cards">${raw(cards.join(""))}</div>`;
  } else if (view.state === "USE_SKILL" && s.skills) {
    content = html`<div class="cards">${raw(s.skills.map((skill) => {
      const usable = !!skill.affordable && !skill.used;
      const note = skill.used ? " · already used" : skill.affordable ? "" : " · not enough SP";
      return choiceCard(view, skill.name, skillBody(skill, note), usable);
    }).join(""))}</div>`;
  } else if ((view.state === "ACCEPT_QUEST" || view.state === "QUEST") && s.quest) {
    const q = s.quest;
    content = html`<div class="cards"><div class="card static">
      <h3>${q.complete ? "Quest complete!" : `Level ${q.level} quest`}</h3>
      <p>Reward: <b class="r4">${q.gold_reward} gold</b> · ${q.exp_reward} EXP · ${q.treasure_reward} treasures</p>
      <p>${q.remaining_monsters.length} monsters remain: ${q.remaining_monsters.join(", ")}</p>
    </div></div>`;
  } else if (view.state === "VICTORY") {
    content = html`<h2 class="r4">Victory!</h2><p>You conquered the Stronghold of the Ten
      in ${view.time} time units (seed ${snapshot?.seed}).</p>`;
  } else if (view.state === "CHAR_CREATE") {
    content = html`<p>Welcome, ${view.character.name}! Choose your starting specialization.</p>`;
  } else if (view.monster && view.state === "COMBAT") {
    content = turnSummary(snapshot?.events ?? []) || html`<p>${view.monster.name} attacks!</p>`;
  } else {
    content = html`<div class="text">${view.text}</div>`;
  }
  dialog.innerHTML = content;
  dialog.dataset.state = view.state;
  dialog.querySelectorAll<HTMLElement>(".card:not(.static)").forEach((card) => {
    card.onclick = () => chooseLabel(card.dataset.label!);
  });
}

/** The interesting events of the last turn, for the dialog. */
function turnSummary(events: GameEvent[]) {
  return events.filter((e) => e.type !== "action" && e.type !== "turn")
    .map((e) => html`<p class="${logClass(e)}">${e.text}</p>`).join("");
}

function choiceIcon(view: View, choice: Choice): string | null {
  const label = choice.label;
  const s = view.screen;
  if (view.state === "CHAR_CREATE") return art.hero(label, style);
  const shop = s.shops?.find((x) => x.name === label);
  if (shop) return art.shopfront(shop.shop);
  const trait = s.traits?.find((t) => t.name === label);
  if (trait) return art.icon("traits", trait.icon);
  const skill = s.skills?.find((k) => k.name === label);
  if (skill) return art.icon("skills", skill.icon ?? skill.next?.icon);
  const offer = s.offers?.find((o) => o.choice === label);
  if (offer) return offerIcon(offer);
  if (label === "Buy" || label === "Keep New") {
    if (s.new) return art.icon("equipment", s.new.icon);
  }
  const itemNumber = /^Use Item #(\d+)$/.exec(label);
  if (itemNumber && s.items) {
    const item = s.items[Number(itemNumber[1]) - 1];
    return item ? art.icon("items", item.icon) : null;
  }
  const weapon = view.character.equipment[0];
  const common: Record<string, string | null> = {
    Attack: weapon ? art.icon("equipment", weapon.icon) : null,
    Skill: art.icon("skills", "chain-lightning"),
    Item: art.icon("items", "health-potion"),
    Rest: art.icon("effects", "well-rested"),
    "Keep New": s.new ? art.icon("equipment", s.new.icon) : null,
    "Keep Current": s.current ? art.icon("equipment", s.current.icon) : null,
  };
  return common[label] ?? null;
}

function renderChoices(view: View) {
  for (const choice of view.choices) {
    const button = $<HTMLButtonElement>(`.choice[data-direction="${choice.direction}"]`);
    button.disabled = !choice.enabled;
    const icon = choice.enabled ? choiceIcon(view, choice) : null;
    button.innerHTML = choice.enabled ? html`
      <span class="arrow">${ARROWS[choice.direction]}</span>
      ${icon ? raw(html`<img src="${icon}" alt="">`) : ""}
      <span>${choice.label}</span>` : "";
  }
}

function renderHero(c: Character) {
  const materials = c.materials.reduce((sum, m) => sum + m.count, 0);
  $("#hero-card").innerHTML = html`
    <div class="hero-head">
      <img src="${art.hero(c.specialization, style)}" alt="">
      <div style="flex: 1">
        <h2>${c.name}</h2>
        <div class="muted">Level ${c.level}${c.specialization ? ` · ${c.specialization}` : ""}</div>
      </div>
    </div>
    ${raw(bar("hp", c.hp, c.max_hp, `HP ${c.hp} / ${c.max_hp}`))}
    ${raw(bar("sp", c.sp, c.max_sp, `SP ${c.sp} / ${c.max_sp}`))}
    ${raw(bar("exp", c.exp, c.next_level_exp, ""))}
    <div class="purse">
      <span title="Gold"><img src="${art.icon("items", "gold-sack")}"> ${c.gold}</span>
      <span title="Corrupted runes"><img src="${art.icon("items", "corrupted-rune")}"> ${c.runes}</span>
      <span title="Materials"><img src="${art.icon("items", "material-pack")}"> ${materials}</span>
      <span class="muted" title="Experience">${c.exp} / ${c.next_level_exp} EXP</span>
    </div>
    <div class="effects">${raw(effectIcons(c.effects))}</div>`;
}

function renderTower(view: View) {
  $("#tower-map").innerHTML = view.tower.map((f) => {
    const classes = ["floor", f.locked ? "" : "open", f.floor === view.floor ? "here" : "",
                     f.quest ? "quest" : ""].join(" ");
    const price = Math.round(f.faction * 100);
    const tip = f.locked ? `Floor ${f.floor}: not reached yet`
      : `Floor ${f.floor}: prices ${price}%${f.quest ? ", quest available" : ""}`;
    return html`<div class="${classes}" title="${tip}">${f.floor}</div>`;
  }).join("");
}

function renderTab(c: Character) {
  document.querySelectorAll<HTMLElement>("#tabs button").forEach((b) =>
    b.classList.toggle("active", b.dataset.tab === tab));
  let body = "";
  if (tab === "gear") {
    body = c.equipment.map((e) => !e ? "" : html`
      <div class="row" title="${e.text}">
        <img class="icon framed r${e.rarity}" src="${art.icon("equipment", e.icon)}">
        <div class="grow"><b class="r${e.rarity}">${e.rarity_name} ${e.slot_name}</b>
          <span class="muted">Lv ${e.level}${"★".repeat(e.enchant_count)}</span>
          <small>${e.weapon ? `${e.weapon.damage_type} ${e.weapon.low}–${e.weapon.high} · ` : ""}${e.stats.map((s) => `${s.name} ${s.value}`).join(" · ")}</small>
        </div>
      </div>`).join("");
  } else if (tab === "stats") {
    body = html`<table class="stats"><tr class="muted"><td></td><td>Base</td><td>Now</td></tr>
      ${raw(c.stats.map((s) => html`<tr><td>${s.name}</td><td>${s.base}</td>
        <td class="${s.effective > s.base ? "r1" : s.effective < s.base ? "error" : ""}">${s.effective}</td></tr>`).join(""))}
      </table><p class="muted">Line of credit: ${c.line_of_credit} gold</p>`;
  } else if (tab === "skills") {
    body = c.skills.map((s) => html`<div class="row">
      <img class="icon" src="${art.icon("skills", s.icon)}">
      <div class="grow"><b>${s.name}</b> <span class="muted">Lv ${s.level} · ${s.sp_cost} SP</span>
        <small>${s.description}</small></div></div>`).join("") || html`<p class="muted">No skills yet.</p>`;
  } else if (tab === "traits") {
    body = c.traits.map((t) => html`<div class="row">
      <img class="icon" src="${art.icon("traits", t.icon)}">
      <div class="grow"><b>${t.name}</b> <span class="muted">Lv ${t.level}</span>
        <small>${t.description}</small></div></div>`).join("") || html`<p class="muted">No traits yet.</p>`;
  } else {
    const items = c.items.map((i) => html`<div class="row">
      <img class="icon" src="${art.icon("items", i.icon)}">
      <div class="grow">${i.name}<small>${i.description}</small></div></div>`).join("");
    const materials = c.materials.map((m) => html`<div class="row">
      <img class="icon framed r${m.rarity}" src="${art.icon("misc", "material")}">
      <div class="grow r${m.rarity}">${m.rarity_name} materials</div><b>${m.count}</b></div>`).join("");
    body = (items || html`<p class="muted">No items.</p>`) + materials;
  }
  $("#tab-body").innerHTML = body;
}

///
// Log and animation
///

function logClass(e: GameEvent) {
  if (e.type === "damage") return `${e.actor}-damage`;
  return e.type;
}

function log(events: GameEvent[]) {
  const element = $("#log");
  const lines = events.map((e, i) => {
    if (e.type === "turn") return "";
    const classes = [logClass(e), i === 0 ? "turn" : ""].join(" ");
    const text = e.type === "action" ? `▸ ${String(e.choice)}` : e.text;
    return html`<p class="${classes}">${text}</p>`;
  });
  element.insertAdjacentHTML("beforeend", lines.join(""));
  while (element.childElementCount > LOG_LIMIT) element.firstElementChild!.remove();
  element.scrollTop = element.scrollHeight;
}

function floater(target: "character" | "monster", text: string, kind: string, delay: number) {
  setTimeout(() => {
    const actor = $(target === "character" ? "#hero-actor" : "#foe-actor");
    if (actor.classList.contains("hidden")) return;
    const stage = $("#stage").getBoundingClientRect();
    const box = actor.getBoundingClientRect();
    const element = document.createElement("div");
    element.className = `floater ${kind}`;
    element.textContent = text;
    element.style.left = `${box.left - stage.left + box.width / 2}px`;
    element.style.top = `${box.top - stage.top + box.height * 0.2}px`;
    $("#floaters").append(element);
    setTimeout(() => element.remove(), 1200);
  }, delay);
}

function pulse(element: HTMLElement, name: string, delay: number) {
  setTimeout(() => {
    element.classList.remove(name);
    void element.offsetWidth;  // Restart the animation.
    element.classList.add(name);
  }, delay);
}

function animate(events: GameEvent[]) {
  let delay = 0;
  for (const e of events) {
    if (e.type === "attack" || e.type === "skill") {
      const hero = e.actor === "character";
      pulse($(hero ? "#hero-actor" : "#foe-actor"), hero ? "lunge-right" : "lunge-left", delay);
    } else if (e.type === "damage" && e.target) {
      const amount = Math.round(Number(e.amount ?? /\d+/.exec(e.text)?.[0] ?? 0));
      floater(e.target, `-${amount}`, e.target === "character" ? "bad" : "big", delay);
      pulse($(e.target === "character" ? "#hero-actor" : "#foe-actor"), "hit", delay);
      delay += 220;
    } else if (e.type === "miss") {
      floater(e.actor === "character" ? "monster" : "character", "miss", "miss", delay);
      delay += 220;
    } else if (e.type === "heal") {
      floater("character", `+${e.amount}`, "good", delay);
    } else if (e.type === "level_up") {
      floater("character", "LEVEL UP!", "big", delay);
      delay += 300;
    } else if (e.type === "gold" && Number(e.amount) > 0) {
      floater("character", `+${e.amount} gold`, "big", delay);
      delay += 200;
    }
  }
}

///
// Menu
///

function openMenu(message = "") {
  $("#loading").textContent = message;
  $("#loading").hidden = !message;
  $("#menu").hidden = false;
  $("#resume-button").hidden = !snapshot;
  $("#continue-button").hidden = !!snapshot || !localStorage.getItem(SAVE_KEY);
  $("#overlay").hidden = false;
}

function closeMenu() {
  $("#overlay").hidden = true;
}

function setUpMenu() {
  const select = $<HTMLSelectElement>("#style-select");
  select.innerHTML = Object.entries(STYLES).map(([key, name]) =>
    html`<option value="${key}">${name}</option>`).join("");
  select.value = style;
  select.onchange = () => {
    style = select.value as Style;
    localStorage.setItem(STYLE_KEY, style);
    if (snapshot) render(snapshot.view);
  };
  $("#new-button").onclick = () => {
    const typed = Number.parseInt($<HTMLInputElement>("#seed-input").value, 10);
    startGame(typed > 0 ? typed : randomSeed());
  };
  $("#daily-button").onclick = () => startGame(dailySeed());
  $("#resume-button").onclick = closeMenu;
  $("#continue-button").onclick = () => {
    const save = JSON.parse(localStorage.getItem(SAVE_KEY)!);
    closeMenu();
    $("#dialog").textContent = "Restoring your game…";
    $("#log").innerHTML = html`<p class="turn">Game restored after ${save.history.length} choices.</p>`;
    run(engine.load(save.seed, save.history));
  };
  $("#menu-button").onclick = () => openMenu();
}

///
// Input
///

document.addEventListener("keydown", (event) => {
  if (event.target instanceof HTMLInputElement || event.target instanceof HTMLSelectElement) return;
  if (event.key === "Escape") {
    if ($("#overlay").hidden) openMenu();
    else if (snapshot) closeMenu();
    return;
  }
  const direction = KEYS[event.key];
  if (direction && !event.repeat) {
    event.preventDefault();
    choose(direction);
  }
});

document.querySelectorAll<HTMLButtonElement>(".choice").forEach((button) => {
  button.onclick = () => choose(button.dataset.direction as Direction);
});

document.querySelectorAll<HTMLButtonElement>("#tabs button").forEach((button) => {
  button.onclick = () => {
    tab = button.dataset.tab!;
    if (snapshot) renderTab(snapshot.view.character);
  };
});

window.addEventListener("resize", () => { if (snapshot) renderStage(snapshot.view); });

setUpMenu();
// Wait for the engine before offering to play: a throwaway game warms it up.
engine.newGame(1).then(() => openMenu(), (error) => {
  $("#loading").textContent = `Could not start the game engine: ${error}`;
});
