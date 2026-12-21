// The face editor: text and logos on a box's outside faces (python/superboxes/faces.py, .grill/face-editor.md).
//
// The 2D half gets a tab per face of the closed box (Top, Front, Back, Left, Right, Bottom) beside Sheets. A face is
// drawn as seen from outside, up being the box's up (its back for the top). Python places every item and says whether
// it's clear of the edges; while an item is dragged it moves here, and on release it pins to the nearest of the 9
// anchor spots (corners, edge middles, centre) with its distance to it, so it keeps its place when the box changes
// size. Every edit goes to the host as the box's new items, which keeps undo and asks Python again.
//
// Library opens one library (.grill/logo-library.md, .grill/symbol-library.md): a search box, Recent (the last 16
// placed), the logos folder's .svg and LightBurn .lbrn2 files (read again each time it opens), then the symbols
// (Lucide, Tabler: src/symbols.ts) the typed words find. Drag one onto the face (it lands where it's dropped, at its
// true size), or click it. A selected text, logo, SVG or symbol has corner handles: drag one to size it, proportions
// kept, the opposite corner fixed.
//
// Pattern fills an area with cells (python/superboxes/patterns.py, .grill/surface-patterns.md): Voronoi stones,
// hexagons or a grid, engraved as lines, hatched, filled or cut out. It fills the pane it's in (dividers split a face
// into panes) and follows the pane when the box changes size; drag it to another pane; drag a corner and it becomes a
// rectangle of its own. It keeps a halo round the other items on the face. It's drawn under them and picked where
// nothing else is.
//
// The toolbar over the face adds things (Text, Library, SVG…, Hole ▾, Pattern) and picks the side; its ? card holds
// the keys. The bar under the face shows only the selected item's settings (.grill/ui-toolbars-menus.md).

import { openFile } from "./files";
import { h } from "./params";
import { call } from "./py";
import { clientToMM, insideRing, ringsD, svgEl } from "./sheetview";
import { keep } from "./svgs";
import { loadSymbols, matches, queryWords, recent, searchSymbols, setOf, symbolName, symbolPreview, tagsOf, used,
         type Recent, type SymbolIndex } from "./symbols";
import { DRAG_PX, btn, fillBar, fillToolbar, helpButton, helpCard, menuButton, seg, toggle, type MenuItem, type PageEditor } from "./ui";
import type { Build, FaceInfo, FaceItem, LogoEntry } from "./types";

export type Faces = Record<string, FaceItem[]>;

export interface FaceHost {
  build(): Build | null;
  faces(): Faces;
  commit(faces: Faces): void;
  showSheets(on: boolean): void;
  boards(): Record<string, number>;
  setBoard(role: string, mm: number | null): void;
  refresh(): void;             // ask Python again, nothing changed here (a logo file may have)
}

// Every face the closed box has: Python leaves out a face only a mirrored cut could decorate (assembly).
const ORDER = ["top", "front", "back", "left", "right", "bottom"];
const TITLE: Record<string, string> = { top: "Top", front: "Front", back: "Back", left: "Left", right: "Right", bottom: "Bottom" };
const ANCHOR_NAME: Record<string, string> = {
  tl: "top left", t: "top", tr: "top right", l: "left", c: "centre", r: "right", bl: "bottom left", b: "bottom", br: "bottom right",
};
const SNAP = 3;          // mm: closer than this to the centre line snaps onto it
const LOGO_SIZE = 20;    // mm: a new logo's height
const SYMBOL_SIZE = 10;  // mm: a new symbol's grid (its 24 units)
const FILL_MAX = 20;     // mm: a logo this high or less fills its filled shapes, a taller one is hatched (faces.FILL_MAX)
const SIZED = new Set(["text", "logo", "svg", "symbol"]);   // what the corner handles size (a hole keeps its typed size)
const SHOWN = 120;       // symbols listed for a search at most: type more to narrow it down
const WEB_CUT = 2;       // mm: a cut pattern's web at least (patterns.WEB_CUT)

/** A new pattern: Voronoi stones over the pane it lands in, engraved as one line between neighbours. */
const newPattern = (): Partial<FaceItem> => ({ kind: "pattern", pattern: "voronoi", area: "pane", cell: 10, web: 0,
  style: "line", even: 0.6, margin: 2, grad: "off", seed: newSeed(), size: 0, rot: 0 });
const newSeed = () => Math.floor(Math.random() * 2 ** 31);

let library: LogoEntry[] | null = null;           // the last listing of the logos folder
let reading: Promise<LogoEntry[]> | null = null;
let symbols: SymbolIndex | null | undefined;     // the symbol index: undefined until read, null when there's none

/** What the library offers: a logo from the logos folder, or a symbol with its drawing. */
type LibEntry = { kind: "logo"; e: LogoEntry } | { kind: "symbol"; id: string; d: string; f?: string };

/** The item's fields for a library entry (what goes in the box). */
const fieldsOf = (x: LibEntry): Partial<FaceItem> => x.kind === "logo"
  ? { kind: "logo", logo: x.e.logo, symbol: undefined, path: undefined, path_fill: undefined }
  : { kind: "symbol", symbol: x.id, path: x.d, path_fill: x.f || undefined, logo: undefined };

const recentOf = (x: LibEntry): Recent => x.kind === "logo" ? { kind: "logo", logo: x.e.logo }
  : { kind: "symbol", symbol: x.id, path: x.d, ...(x.f ? { path_fill: x.f } : {}) };
/** The logo library, read again (the worker copies the folder anew first). */
function readLibrary(): Promise<LogoEntry[]> {
  reading ??= call<{ ok: boolean; logos?: LogoEntry[] }>("logo_library")
    .then((r) => (library = r.ok ? r.logos ?? [] : []))
    .catch(() => (library = []))
    .finally(() => (reading = null));
  return reading;
}

/** A logo's preview: its strokes and filled areas, y up, fitted into the element. */
function logoPreview(e: LogoEntry): SVGSVGElement {
  const [x0, y0, x1, y1] = e.box ?? [0, 0, 1, 1];
  const pad = 0.04 * Math.max(x1 - x0, y1 - y0);
  const s = svgEl("svg", { class: "lib-art", viewBox: `${x0 - pad} ${-y1 - pad} ${x1 - x0 + 2 * pad} ${y1 - y0 + 2 * pad}`,
    "aria-hidden": "true" }) as SVGSVGElement;
  const g = svgEl("g", { transform: "scale(1 -1)" });
  if (e.fill) g.append(svgEl("path", { d: e.fill, class: "lib-fill", "fill-rule": "evenodd" }));
  if (e.lines) g.append(svgEl("path", { d: e.lines, class: "lib-line" }));
  s.append(g);
  return s;
}

/** An anchor's column (l, c, r) and row (t, c, b). */
const colRow = (anchor: string) =>
  ["lr".includes(anchor.slice(-1)) ? anchor.slice(-1) : "c", "tb".includes(anchor[0]) ? anchor[0] : "c"];

/** The anchor's point on a rectangle [x0, y0, x1, y1] (python faces._spot). */
function spot(r: number[], anchor: string): [number, number] {
  const [x0, y0, x1, y1] = r;
  const [col, row] = colRow(anchor);
  return [col === "l" ? x0 : col === "r" ? x1 : (x0 + x1) / 2, row === "b" ? y0 : row === "t" ? y1 : (y0 + y1) / 2];
}

/** Bounds moved by (dx, dy). */
const shift = (b: number[], dx: number, dy: number) => [b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy];

/** The anchor an item gets where it's dropped: the third of the face its centre is in. */
export function anchorAt(face: { w: number; h: number }, bounds: number[]): string {
  const cx = (bounds[0] + bounds[2]) / 2, cy = (bounds[1] + bounds[3]) / 2;
  const col = cx < face.w / 3 ? "l" : cx > (2 * face.w) / 3 ? "r" : "c";
  const row = cy > (2 * face.h) / 3 ? "t" : cy < face.h / 3 ? "b" : "c";
  if (row === "c") return col;
  return col === "c" ? row : row + col;
}

/** The item's anchor and offset once its bounds are at `bounds`: pinned to the nearest spot, snapped onto the
 *  centre lines, on a 0.5 mm grid. */
export function pin(face: { w: number; h: number }, bounds: number[]): { anchor: string; dx: number; dy: number } {
  const anchor = anchorAt(face, bounds);
  const [fx, fy] = spot([0, 0, face.w, face.h], anchor);
  const [ix, iy] = spot(bounds, anchor);
  let dx = ix - fx, dy = iy - fy;
  const [col, row] = colRow(anchor);
  if (col === "c" && Math.abs(dx) < SNAP) dx = 0;
  if (row === "c" && Math.abs(dy) < SNAP) dy = 0;
  const r = (v: number) => Math.round(v * 2) / 2 || 0;
  return { anchor, dx: r(dx), dy: r(dy) };
}

/** A hole preset from the parts library (serve.py /api/parts): its confirmed panel hole or window. */
interface HolePreset {
  code: string; name: string; kind: "hole" | "window" | "edge"; shape: "round" | "rect"; d?: number; w?: number; h?: number;
  r?: number; lift?: number;
}

let presets: Promise<HolePreset[]> | null = null;
function holePresets(): Promise<HolePreset[]> {
  presets ??= fetch("/api/parts").then((r) => (r.ok ? r.json() : [])).catch(() => []);
  return presets;
}

const holeSize = (p: { shape?: string; d?: number; w?: number; h?: number; r?: number }) =>
  p.shape === "rect" ? `${p.w} × ${p.h}${p.r ? `, r ${p.r}` : ""}` : `Ø${p.d}`;

let nextId = 0;
const newId = () => `i${Date.now().toString(36)}${(nextId++).toString(36)}`;

export class FaceEditor implements PageEditor {
  private tab = "sheets";              // a face role, or "sheets"
  private side: "out" | "in" = "out";  // the face seen from outside, or from inside the box (its other side)
  private selected: string | null = null;
  private active = false;
  private svgRoot: SVGSVGElement;
  // the face as drawn, once per build and face (and side): paint() places and marks the items on it
  private scene: { f: FaceInfo; key: string; items: Map<string, { g: Element; art: Element }>; over: Element } | null = null;
  private drag: { id: string; x0: number; y0: number; dx: number; dy: number; moved: boolean } | null = null;
  // a corner handle being dragged: the opposite corner (fx, fy) stays, the item scales by k
  private resize: { id: string; fx: number; fy: number; hx: number; hy: number; b: number[]; size: number; k: number } | null = null;
  // a pattern's corner being dragged: the opposite corner (fx, fy) stays, the corner is at (x, y); a circle stays round
  private reshape: { id: string; fx: number; fy: number; x: number; y: number; round: boolean } | null = null;
  private lib: HTMLElement;                    // the library's popover
  private libSearch: HTMLInputElement;         // ... its search box
  private libBody: HTMLElement;                // ... and what it lists
  private libFirst: LibEntry | null = null;    // the first entry listed: Enter places it
  private libMode: "add" | "swap" = "add";     // add one, or put one in place of the selected logo or symbol

  constructor(private tabs: HTMLElement, private tools: HTMLElement, private root: HTMLElement, private bar: HTMLElement,
              private host: FaceHost) {
    this.svgRoot = svgEl("svg", { class: "board-svg face-svg", tabindex: 0 }) as SVGSVGElement;
    this.lib = h("div", { class: "face-lib", role: "dialog", "aria-label": "Library", tabindex: -1, hidden: true });
    this.lib.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        this.closeLibrary();
      }
    });
    this.libSearch = h("input", { type: "search", class: "face-lib-search", placeholder: "Search logos and symbols",
      "aria-label": "Search logos and symbols", spellcheck: "false", autocomplete: "off" }) as HTMLInputElement;
    this.libSearch.addEventListener("input", () => this.renderLibraryBody());
    this.libSearch.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && this.libFirst) {
        e.preventDefault();
        this.pick(this.libFirst);
      }
    });
    this.libBody = h("div", { class: "face-lib-body" });
    root.append(this.svgRoot, this.lib);
    this.svgRoot.addEventListener("pointerdown", (e) => this.down(e));
    this.svgRoot.addEventListener("pointermove", (e) => this.move(e));
    this.svgRoot.addEventListener("pointerup", (e) => this.up(e));
    new ResizeObserver(() => this.draw()).observe(root);
  }

  /** Shown for every type but the stamp case (which has its own board editor). */
  setActive(on: boolean) {
    this.active = on;
    this.tabs.hidden = !on;
    if (on) {
      this.showFace(this.tab !== "sheets");
      return;
    }
    // switched off: hide what's ours and leave the 2D half to the stamp case's editor
    this.closeLibrary();
    this.root.hidden = this.bar.hidden = this.tools.hidden = true;
  }

  /** The face shown, or null on Sheets. */
  get face(): string | null {
    return this.active && this.tab !== "sheets" ? this.tab : null;
  }

  /** The part (index) holding the face shown, or null on Sheets. */
  get part(): number | null {
    const f = this.face;
    return f ? this.info()[f]?.part ?? null : null;
  }

  /** A part double-clicked on the sheets: open the face it holds, seen from outside. False when it holds none
   *  (a divider, a lid's rim). */
  openPart(i: number): boolean {
    const info = this.info();
    const role = this.roles().find((r) => info[r].part === i);
    if (!role) return false;
    this.setTab(role);
    return true;
  }

  private info(): Record<string, FaceInfo> {
    return this.host.build()?.faces ?? {};
  }

  /** The faces that have a page (a tab), in tab order. */
  private roles(): string[] {
    const info = this.info();
    return ORDER.filter((r) => info[r]);
  }

  private items(role = this.faceKey): FaceItem[] {
    return this.host.faces()[role] ?? [];
  }

  update() {
    if (!this.active) return;
    if (this.tab !== "sheets" && !this.roles().includes(this.tab)) this.setTab("sheets");
    if (this.selected && !this.items().some((i) => i.id === this.selected)) this.selected = null;
    this.renderTabs();
    this.renderTools();
    this.draw();
    this.renderBar();
  }

  private showFace(on: boolean) {
    this.root.hidden = this.tools.hidden = !on;
    this.bar.hidden = !on || !this.selected;
    this.host.showSheets(!on);
  }

  /** The faces' key of what's shown: "front", or "front.in" from inside. */
  private get faceKey(): string {
    return this.tab + (this.side === "in" ? ".in" : "");
  }

  private setSide(side: "out" | "in") {
    this.side = side;
    this.selected = null;
    this.closeLibrary();
    this.renderTools();
    this.draw();
    this.renderBar();
  }

  setTab(role: string) {
    this.tab = role;
    this.side = "out";
    this.selected = null;
    this.closeLibrary();
    this.renderTabs();
    this.showFace(role !== "sheets");
    this.renderTools();
    this.draw();
    this.renderBar();
  }

  private renderTabs() {
    const faces = this.host.faces();
    this.tabs.replaceChildren();
    for (const role of ["sheets", ...this.roles()]) {
      const n = role === "sheets" ? 0 : (faces[role] ?? []).length + (faces[role + ".in"] ?? []).length;
      const b = h("button", { role: "tab", "aria-selected": this.tab === role,
        title: role === "sheets" ? "The parts on the sheets" : `What goes on the ${role}, outside and inside` },
        role === "sheets" ? "Sheets" : TITLE[role] + (n ? ` · ${n}` : ""));
      b.onclick = () => this.setTab(role);
      this.tabs.append(b);
    }
    this.tabs.hidden = !this.active || this.tabs.children.length < 2;   // no face to show: no tabs either
  }

  // ---------------------------------------------------------------- drawing
  private draw() {
    const f = this.info()[this.faceKey];
    if (!f || this.root.hidden) return;
    if (this.scene?.f !== f || this.scene.key !== this.faceKey) this.drawScene(f);
    this.paint(f);
  }

  /** The face as the build has it: the wood, its lines, each item's art where Python put it. */
  private drawScene(f: FaceInfo) {
    const pad = Math.max(10, 0.08 * Math.max(f.w, f.h));
    this.svgRoot.setAttribute("viewBox", `${-pad} ${-(f.h + pad)} ${f.w + 2 * pad} ${f.h + 2 * pad}`);
    const g = svgEl("g", { transform: "scale(1 -1)" });
    g.append(svgEl("path", { d: ringsD(f.outline), class: "board-wood", "fill-rule": "evenodd" }));
    if (f.covered.length) g.append(svgEl("path", { d: ringsD(f.covered), class: "face-covered", "fill-rule": "nonzero" }));
    g.append(svgEl("path", { d: ringsD(f.free), class: "face-free" }));
    if (f.fixed.length) g.append(svgEl("path", { d: ringsD(f.fixed, false), class: "board-line face-fixed" }));
    if (f.board != null) g.append(svgEl("line", { x1: 0, y1: f.board, x2: f.w, y2: f.board, class: "face-board" }));
    const items = new Map<string, { g: Element; art: Element }>();
    // an engraved item is drawn from its decorations on the part (Python sends them once), seen as on this face
    const [[a, b], [c, d]] = f.rot, [ox, oy] = f.off;
    const view = (r: number[][]) => r.map(([x, y]) => [a * x + b * y + ox, c * x + d * y + oy]);
    const inside = this.side === "in";
    const deco = this.host.build()?.parts[f.part]?.deco ?? [];
    for (const it of this.patternsFirst(f.items)) {
      // per item: its art (moved and scaled as a whole), then its hit box and handles (paint)
      const ig = svgEl("g"), art = svgEl("g");
      if (it.bounds) {
        const own = it.hole ? [] : deco.filter((e) => e.item === it.id && (e.side === "in") === inside);
        const fill = own.flatMap((e) => e.polys?.flat() ?? []).map(view);
        const lines = it.hole ? it.lines ?? [] : own.flatMap((e) => (e.polys ? [] : e.lines ?? [])).map(view);
        if (fill.length) art.append(svgEl("path", { d: ringsD(fill), class: "face-fill", "fill-rule": "evenodd" }));
        art.append(svgEl("path", { d: ringsD(lines, false), class: it.hole ? "board-cut" : "board-line" }));
      }
      ig.append(art);
      g.append(ig);
      items.set(it.id, { g: ig, art });
    }
    const over = svgEl("g");       // the size while a corner is dragged, where a dragged item will pin
    g.append(over);
    this.svgRoot.replaceChildren(g);
    this.scene = { f, key: this.faceKey, items, over };
  }

  /** The face's items with its patterns first: drawn under the rest, so they're picked only where nothing else is. */
  private patternsFirst<T extends { id: string }>(list: T[]): T[] {
    const kinds = new Map(this.items().map((i) => [i.id, i.kind]));
    const rank = (x: T) => (kinds.get(x.id) === "pattern" ? 0 : 1);
    return [...list].sort((a, b) => rank(a) - rank(b));
  }

  /** A pattern's rectangle while its corner is dragged: from the fixed corner to the pointer (a circle: square). */
  private reshaped(r: NonNullable<FaceEditor["reshape"]>): number[] {
    let [w, h] = [r.x - r.fx, r.y - r.fy];
    if (r.round) {
      const d = Math.max(Math.abs(w), Math.abs(h));
      [w, h] = [d * Math.sign(w || 1), d * Math.sign(h || 1)];
    }
    return [Math.min(r.fx, r.fx + w), Math.min(r.fy, r.fy + h), Math.max(r.fx, r.fx + w), Math.max(r.fy, r.fy + h)];
  }

  /** The items as they stand: an item dragged moves, one sized scales about its fixed corner; hit boxes, handles,
   *  red, and while dragging where it will pin. */
  private paint(f: FaceInfo) {
    const s = this.scene!;
    const items = new Map(this.items().map((i) => [i.id, i]));
    const d = this.drag;
    for (const it of f.items) {
      const node = s.items.get(it.id)!;
      const item = items.get(it.id);
      node.g.querySelectorAll(":scope > rect").forEach((e) => e.remove());
      if (!item || (!it.bounds && !it.error)) {          // deleted here and still in the build, or nothing to show
        node.g.setAttribute("display", "none");
        continue;
      }
      node.g.removeAttribute("display");
      if (!it.bounds) {
        const [ax, ay] = spot([0, 0, f.w, f.h], item.anchor);
        node.g.append(svgEl("rect", { x: ax - 10, y: ay - 6, width: 20, height: 12, "data-id": it.id,
          class: `hit face-item bad${this.selected === it.id ? " sel" : ""}` }));
        continue;
      }
      const [ox, oy] = d && d.id === it.id ? [d.dx, d.dy] : [0, 0];
      const r = this.resize?.id === it.id ? this.resize : null;
      const move = r ? `translate(${r.fx} ${r.fy}) scale(${r.k}) translate(${-r.fx} ${-r.fy})` : ox || oy ? `translate(${ox} ${oy})` : null;
      if (move) node.art.setAttribute("transform", move);
      else node.art.removeAttribute("transform");
      const pattern = item.kind === "pattern";
      const rs = this.reshape?.id === it.id ? this.reshape : null;
      const [x0, y0, x1, y1] = rs ? this.reshaped(rs) : r ? this.scaled(r) : shift(it.bounds, ox, oy);
      // a pattern is cut to the free area wherever it goes: it's red only when Python finds nothing to fill
      const bad = !pattern && ((d && d.id === it.id && d.moved) || r) ? !this.clear(f, [x0, y0, x1, y1]) : it.bad;
      node.g.append(svgEl("rect", { x: x0 - 1, y: y0 - 1, width: x1 - x0 + 2, height: y1 - y0 + 2, "data-id": it.id,
        class: `hit face-item${pattern ? " face-pattern" : ""}${this.selected === it.id ? " sel" : ""}${bad ? " bad" : ""}` }));
      if (this.selected === it.id && !d?.moved && (SIZED.has(item.kind) || (pattern && item.area !== "panes"))) {
        this.handles(node.g, f, it.id, [x0, y0, x1, y1]);
      }
    }
    s.over.replaceChildren();
    if (this.resize) this.sizeLabel(s.over, f);
    if (this.reshape) {
      const [x0, y0, x1, y1] = this.reshaped(this.reshape);
      const px = this.mmPerPx(f);
      const t = svgEl("text", { x: x1 + 6 * px, y: -(y1 + 6 * px), transform: "scale(1 -1)", class: "face-size",
        "font-size": 13 * px });
      t.textContent = this.reshape.round ? `Ø${+(x1 - x0).toFixed(1)} mm` : `${+(x1 - x0).toFixed(1)} × ${+(y1 - y0).toFixed(1)} mm`;
      s.over.append(t);
    }
    // while dragging: where it will pin
    if (d?.moved) {
      const it = f.items.find((i) => i.id === d.id);
      if (it?.bounds) {
        const b = shift(it.bounds, d.dx, d.dy);
        const p = pin(f, b);
        const [fx, fy] = spot([0, 0, f.w, f.h], p.anchor);
        const [ix, iy] = spot(b, p.anchor);
        s.over.append(svgEl("line", { x1: fx, y1: fy, x2: ix, y2: iy, class: "face-pin" }));
        s.over.append(svgEl("circle", { cx: fx, cy: fy, r: 1.6, class: "face-spot" }));
      }
    }
  }

  /** The four corner handles of the selected item, a fixed size on screen. */
  private handles(g: Element, f: FaceInfo, id: string, b: number[]) {
    const s = this.mmPerPx(f) * 9;
    for (const [name, x, y] of [["bl", b[0], b[1]], ["br", b[2], b[1]], ["tl", b[0], b[3]], ["tr", b[2], b[3]]] as const) {
      g.append(svgEl("rect", { x: x - s / 2, y: y - s / 2, width: s, height: s, "data-id": id, "data-handle": name,
        class: `face-handle ${name === "bl" || name === "tr" ? "nesw" : "nwse"}` }));
    }
  }

  /** The item's height while a corner is dragged, beside that corner (upright: the drawing is flipped). */
  private sizeLabel(g: Element, f: FaceInfo) {
    const r = this.resize!;
    const it = this.items().find((i) => i.id === r.id);
    if (!it) return;
    const mm = r.size * r.k;
    const what = it.kind === "text" ? "cap " : "";
    const entry = it.kind === "logo" ? library?.find((l) => l.logo === it.logo) : undefined;
    const filled = it.kind === "symbol" ? it.style === "solid" : !!entry?.fills && it.style !== "outline";
    const fills = filled ? (mm <= FILL_MAX ? " · filled" : " · hatched") : "";
    const px = this.mmPerPx(f);
    const [hx, hy] = [r.fx + (r.hx - r.fx) * r.k, r.fy + (r.hy - r.fy) * r.k];
    const t = svgEl("text", { x: hx + 8 * px * Math.sign(hx - r.fx || 1), y: -(hy + 8 * px * Math.sign(hy - r.fy || 1)),
      transform: "scale(1 -1)", class: "face-size", "font-size": 13 * px,
      "text-anchor": hx >= r.fx ? "start" : "end" });
    t.textContent = `${what}${+mm.toFixed(1)} mm${fills}`;
    g.append(t);
  }

  /** mm of the face per screen pixel. */
  private mmPerPx(f: FaceInfo): number {
    const m = this.svgRoot.getScreenCTM();
    return m && m.a ? 1 / m.a : Math.max(f.w, f.h) / 600;
  }

  /** The bounds of an item being sized, scaled about the fixed corner. */
  private scaled(r: NonNullable<FaceEditor["resize"]>): number[] {
    const xs = [r.fx + (r.b[0] - r.fx) * r.k, r.fx + (r.b[2] - r.fx) * r.k];
    const ys = [r.fy + (r.b[1] - r.fy) * r.k, r.fy + (r.b[3] - r.fy) * r.k];
    return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
  }

  /** Bounds inside the free area (approximately: its four corners; Python has the last word). */
  private clear(f: FaceInfo, b: number[]): boolean {
    // even-odd over all the free area's rings: inside an odd number of them
    const inside = (x: number, y: number) => f.free.filter((r) => insideRing(x, y, r)).length % 2 === 1;
    return inside(b[0], b[1]) && inside(b[2], b[1]) && inside(b[2], b[3]) && inside(b[0], b[3]);
  }

  private toFace(e: PointerEvent): [number, number] {
    return clientToMM(this.svgRoot, e, true)!;
  }

  private down(e: PointerEvent) {
    if (e.button !== 0) return;
    this.closeLibrary();
    this.svgRoot.focus({ preventScroll: true });
    const target = e.target as Element;
    const id = target.getAttribute?.("data-id");
    const handle = target.getAttribute?.("data-handle");
    this.selected = id;
    this.renderBar();
    if (!id) {
      this.draw();
      return;
    }
    const it = this.info()[this.faceKey]?.items.find((i) => i.id === id);
    const item = this.items().find((i) => i.id === id);
    if (handle && it?.bounds && item?.kind === "pattern") {
      const [x0, y0, x1, y1] = it.bounds;
      const [hx, hy] = [handle.endsWith("l") ? x0 : x1, handle.startsWith("b") ? y0 : y1];
      this.reshape = { id, fx: x0 + x1 - hx, fy: y0 + y1 - hy, x: hx, y: hy, round: item.area === "round" };
    } else if (handle && it?.bounds && item) {
      const [x0, y0, x1, y1] = it.bounds;
      const [hx, hy] = [handle.endsWith("l") ? x0 : x1, handle.startsWith("b") ? y0 : y1];
      this.resize = { id, fx: x0 + x1 - hx, fy: y0 + y1 - hy, hx, hy, b: it.bounds, size: item.size, k: 1 };
    } else {
      const [x, y] = this.toFace(e);
      this.drag = { id, x0: x, y0: y, dx: 0, dy: 0, moved: false };
    }
    try {
      this.svgRoot.setPointerCapture(e.pointerId);
    } catch {
      /* a pointer the browser doesn't track (a synthetic event): the drag still works inside the face */
    }
    this.draw();
  }

  private move(e: PointerEvent) {
    const rs = this.reshape;
    if (rs) {
      const [x, y] = this.toFace(e).map((v) => Math.round(v * 2) / 2);      // 0.5 mm steps
      if (x !== rs.x || y !== rs.y) {
        [rs.x, rs.y] = [x, y];
        this.draw();
      }
      return;
    }
    const r = this.resize;
    if (r) {
      const [x, y] = this.toFace(e);
      const w0 = Math.max(r.b[2] - r.b[0], 1e-6), h0 = Math.max(r.b[3] - r.b[1], 1e-6);
      const k = Math.max(Math.abs(x - r.fx) / w0, Math.abs(y - r.fy) / h0);
      const size = Math.max(1, Math.round(r.size * k * 2) / 2);        // 0.5 mm steps
      if (size / r.size !== r.k) {
        r.k = size / r.size;
        this.draw();
      }
      return;
    }
    const d = this.drag;
    if (!d) return;
    const [x, y] = this.toFace(e);
    const it = this.items().find((i) => i.id === d.id);
    if (it?.kind === "pattern" && it.area === "panes") return;      // every pane: there's nowhere else to go
    d.dx = x - d.x0;
    d.dy = it?.board ? 0 : y - d.y0;                 // an edge connector stays at its board
    if (!d.moved && Math.hypot(d.dx, d.dy) < 0.8) return;
    d.moved = true;
    this.draw();
  }

  private up(e: PointerEvent) {
    const d = this.drag, r = this.resize, rs = this.reshape;
    this.drag = this.resize = this.reshape = null;
    if (this.svgRoot.hasPointerCapture(e.pointerId)) this.svgRoot.releasePointerCapture(e.pointerId);
    if (rs) {                    // a pattern's corner: it becomes (or stays) a shape of its own, that size
      const f = this.info()[this.faceKey];
      const b = this.reshaped(rs);
      const [w, hh] = [b[2] - b[0], b[3] - b[1]];
      if (!f || w < 2 || hh < 2) {
        this.draw();
        return;
      }
      const it = this.items().find((i) => i.id === rs.id);
      const shape = rs.round ? { area: "round" as const, d: w } : { area: "rect" as const, w, h: hh, r: it?.area === "rect" ? it.r ?? 0 : 0 };
      this.change(rs.id, { ...shape, ...pin(f, b) });
      return;
    }
    if (r) {
      const f = this.info()[this.faceKey];
      if (f && r.k !== 1) this.change(r.id, { size: Math.round(r.size * r.k * 2) / 2, ...pin(f, this.scaled(r)) });
      else this.draw();
      return;
    }
    if (!d?.moved) {
      this.draw();
      return;
    }
    const item = this.items().find((i) => i.id === d.id);
    const f = this.info()[this.faceKey];
    if (f && item?.kind === "pattern" && (item.area ?? "pane") === "pane") {
      const [px, py] = [d.x0 + d.dx, d.y0 + d.dy];       // dropped into the pane under the pointer
      this.change(d.id, pin(f, [px, py, px, py]));
      return;
    }
    this.moveBy(d.id, d.dx, d.dy);
  }

  /** Move an item by (dx, dy) mm and pin it where it lands. */
  private moveBy(id: string, dx: number, dy: number) {
    const f = this.info()[this.faceKey];
    const it = f?.items.find((i) => i.id === id);
    const item = this.items().find((i) => i.id === id);
    if (!f || !it?.bounds || !item) return;
    if (item.kind === "pattern" && item.area === "panes") return;
    if (item.kind === "pattern" && (item.area ?? "pane") === "pane") {
      // a pane's pattern: its point moves, and it fills the pane the point lands in (pinned so it stays there)
      const [ax, ay] = spot([0, 0, f.w, f.h], item.anchor);
      const [px, py] = [ax + item.dx + dx, ay + item.dy + dy];
      this.change(id, pin(f, [px, py, px, py]));
      return;
    }
    this.change(id, pin(f, shift(it.bounds, dx, dy)));
  }

  // ---------------------------------------------------------------- edits
  private change(id: string, patch: Partial<FaceItem>) {
    const faces = structuredClone(this.host.faces());
    const list = faces[this.faceKey] ?? [];
    const it = list.find((i) => i.id === id);
    if (!it) return;
    Object.assign(it, patch);
    faces[this.faceKey] = list;
    this.host.commit(faces);
  }

  /** Import SVG: a file picked here, its text kept in the box. Its own size if it says it in mm (height="40mm"). */
  async importSvg() {
    const file = await openFile(".svg,image/svg+xml");
    if (!file) return;
    const m = (new DOMParser().parseFromString(file.text, "image/svg+xml").documentElement.getAttribute("height") ?? "")
      .match(/^\s*([\d.]+)\s*(mm|cm|in)\s*$/);
    const mm = m ? Number(m[1]) * { mm: 1, cm: 10, in: 25.4 }[m[2] as "mm"] : 0;
    const f = this.info()[this.faceKey];
    const size = mm > 0 && f ? Math.min(mm, f.h * 0.8) : 30;
    this.addItem({ id: newId(), kind: "svg", svg_ref: keep(file.text), name: file.name, size: Math.round(size * 2) / 2,
      style: "outline", rot: 0, anchor: "c", dx: 0, dy: 0 });
  }

  /** A hole at the face's centre: `p` a library preset, or a plain round / rectangle. */
  addHole(p: Omit<Partial<HolePreset>, "shape"> & { shape: "round" | "rect" | "notch" }) {
    if (p.shape === "notch") {                       // a thumb notch: on the top edge to start with
      this.addItem({ id: newId(), kind: "hole", shape: "notch", d: 30, rot: 0, anchor: "t", dx: 0, dy: 0, size: 0 });
      return;
    }
    const item: FaceItem = { id: newId(), kind: "hole", shape: p.shape, rot: 0, anchor: "c", dx: 0, dy: 0, size: 0,
      ...(p.shape === "rect" ? { w: p.w ?? 20, h: p.h ?? 10, r: p.r ?? 1 } : { d: p.d ?? 6 }),
      ...(p.name ? { part: p.name } : {}),
      ...(p.kind === "edge" ? { board: true, lift: p.lift ?? -0.5 } : {}) };
    // the first connector on a wall asks for the board's height: its bar opens with the field in focus
    this.addItem(item, p.kind === "edge" && this.host.boards()[this.tab] == null);
  }

  /** A new item, selected: its bar shows at once (askBoard: with the board height field in focus). */
  private addItem(item: FaceItem, askBoard = false) {
    const faces = structuredClone(this.host.faces());
    faces[this.faceKey] = [...(faces[this.faceKey] ?? []), item];
    this.selected = item.id;
    this.host.commit(faces);
    this.renderBar(askBoard);
  }

  /** Hole ▾: the plain shapes, the parts library's panel holes, and on a wall the edge connectors. A hole lands in
   *  the face's centre (a notch on the top edge); drag it from there. */
  private async holeItems(): Promise<MenuItem[]> {
    const ps = await holePresets();
    const wall = this.info()[this.faceKey]?.floor != null;
    const panel = ps.filter((p) => p.kind !== "edge"), edge = ps.filter((p) => p.kind === "edge");
    const items: MenuItem[] = [
      { label: "Round", detail: "any size", run: () => this.addHole({ shape: "round" }) },
      { label: "Rectangle", detail: "any size", run: () => this.addHole({ shape: "rect" }) },
      { label: "Thumb notch", detail: "on an edge", title: "A half-round notch in a plain edge, to lift a lid",
        run: () => this.addHole({ shape: "notch" }) },
      { heading: "Parts library" },
      ...(panel.length
        ? panel.map((p): MenuItem => ({ label: p.name + (p.kind === "window" ? " (window)" : ""), detail: holeSize(p),
          title: `${p.code}: its confirmed front-plate ${p.kind}`, run: () => this.addHole(p) }))
        : [{ note: "None: start the app with serve.py (start.bat)" }]),
    ];
    if (wall && edge.length) {
      items.push({ heading: "Edge connectors, at the board" },
        ...edge.map((p): MenuItem => ({ label: p.name, detail: holeSize(p), title: "Its opening at the board's edge: it stays at the board",
          run: () => this.addHole(p) })));
    }
    return items;
  }

  add(kind: "text") {
    const f = this.info()[this.faceKey];
    if (!f) return;
    this.addItem({ id: newId(), kind, text: "TEXT", size: 10, bold: false, style: "outline", rot: 0, anchor: "c", dx: 0, dy: 0 });
  }

  /** A pattern over the pane at the face's middle (the nearest pane when a divider runs there). */
  addPattern() {
    if (!this.info()[this.faceKey]) return;
    this.addItem({ id: newId(), ...newPattern(), anchor: "c", dx: 0, dy: 0 } as FaceItem);
  }

  // ---------------------------------------------------------------- the library: logos and symbols
  /** Open the library over the face: to add a logo or symbol, or to put one in place of the selected one. */
  openLibrary(mode: "add" | "swap") {
    this.libMode = mode;
    this.libSearch.value = "";
    this.lib.hidden = false;
    this.renderLibrary();
    this.libSearch.focus({ preventScroll: true });
    readLibrary().then(() => {
      if (!this.lib.hidden) this.renderLibraryBody();
      this.renderBar();
      // a box links its logos by name: the folder was just copied again, so they're drawn from the files as they are
      if (Object.values(this.host.faces()).some((list) => list.some((i) => i.kind === "logo"))) this.host.refresh();
    });
    if (symbols === undefined) {
      loadSymbols().then((ix) => {
        symbols = ix;
        if (!this.lib.hidden) this.renderLibraryBody();
      });
    }
  }

  private closeLibrary() {
    if (this.lib.hidden) return;
    this.lib.hidden = true;
    if (this.root.contains(document.activeElement)) this.svgRoot.focus({ preventScroll: true });
  }

  private renderLibrary() {
    const swap = this.libMode === "swap";
    const close = h("button", { class: "face-lib-close", title: "Close (Esc)", "aria-label": "Close" }, "×");
    close.onclick = () => this.closeLibrary();
    const head = h("div", { class: "face-lib-head" }, h("b", {}, swap ? "Change it" : "Library"),
      h("span", { class: "hint" }, swap ? "Click one to put it in its place: the same place and height."
        : "Drag one onto the face, or click it to put it at the top left. Enter takes the first."), close);
    const sets = symbols ? Object.values(symbols.sets).map((s) => `${s.name} (${s.license})`).join(" and ") : "Lucide (ISC) and Tabler Icons (MIT)";
    const foot = h("p", { class: "hint face-lib-foot" }, "Logos: the logos folder (C:\\Projects\\eating voltage Fonts\\logos), " +
      ".svg or LightBurn .lbrn2, linked by name: change the file and the box follows. " +
      `Symbols: ${sets}, open source, their licenses in the app's symbols folder; a box keeps the drawing it placed.`);
    this.lib.replaceChildren(head, this.libSearch, this.libBody, foot);
    this.renderLibraryBody();
  }

  /** What the library lists for the search box's words: Recent, the logos, then the symbols found (none for no
   *  words). */
  private renderLibraryBody() {
    const q = queryWords(this.libSearch.value);
    const out: Node[] = [];
    const shown: LibEntry[] = [];
    const section = (title: string, entries: LibEntry[], cls = "") => {
      out.push(h("div", { class: "face-lib-sec" }, title));
      const grid = h("div", { class: `face-lib-grid${cls}` });
      for (const x of entries) grid.append(this.tile(x));
      out.push(grid);
      shown.push(...entries);
    };
    const hint = (text: string) => out.push(h("p", { class: "hint face-lib-note" }, text));
    const found = (x: LibEntry) => !q.length || !!(x.kind === "logo" ? matches(q, queryWords(x.e.label))
      : matches(q, queryWords(symbolName(x.id)), tagsOf(symbols ?? null, x.id)));
    // Recent: what was placed last, logos and symbols
    const rec = recent().map((r): LibEntry | null => {
      if (r.kind === "symbol") return { kind: "symbol", id: r.symbol, d: r.path, f: r.path_fill };
      const e = library?.find((l) => l.logo === r.logo && !l.error);
      return e ? { kind: "logo", e } : null;
    }).filter((x): x is LibEntry => !!x && found(x));
    if (rec.length) section("Recent", rec, " sym");
    // the logos folder
    const logos = (library ?? []).map((e): LibEntry => ({ kind: "logo", e })).filter(found);
    if (library === null) hint("Reading the logos folder…");
    else if (!library.length && !q.length) hint("No logos: start the app with serve.py (start.bat), and put .svg or " +
      ".lbrn2 files into the logos folder.");
    if (logos.length) section("Logos", logos);
    // the symbols
    if (symbols === undefined) hint("Reading the symbols…");
    else if (symbols === null) hint("No symbols: the app was built without them (npm run setup).");
    else if (!q.length) hint(`Type to search ${symbols.symbols.length.toLocaleString("en")} symbols (Lucide, Tabler Icons): ` +
      "usb, midi, power, screw…");
    else {
      const hits = searchSymbols(symbols, q);
      if (!hits.length) hint(`No symbol matches “${this.libSearch.value.trim()}”.`);
      else {
        section(hits.length > SHOWN ? `Symbols · the first ${SHOWN} of ${hits.length}` : `Symbols · ${hits.length}`,
          hits.slice(0, SHOWN).map((s): LibEntry => ({ kind: "symbol", id: s.id, d: s.d, f: s.f })), " sym");
        if (hits.length > SHOWN) hint("Type more to narrow it down.");
      }
    }
    this.libFirst = shown.find((x) => x.kind === "symbol" || !x.e.error) ?? null;
    this.libBody.replaceChildren(...out);
    this.libBody.scrollTop = 0;
  }

  /** A library tile: drag it onto the face, or click it (Enter or Space too). */
  private tile(x: LibEntry): HTMLElement {
    let tile: HTMLElement;
    if (x.kind === "logo") {
      const e = x.e;
      const size = e.w && e.h ? `${+e.w.toFixed(1)} × ${+e.h.toFixed(1)} mm as drawn` : "";
      tile = h("button", { class: "face-lib-tile", disabled: !!e.error,
        title: e.error ? `${e.logo}: ${e.error}` : `${e.logo}\n${size}${e.fills ? "\nfilled shapes: filled up to " +
          FILL_MAX + " mm high, hatched above" : ""}` },
        e.error ? h("span", { class: "bad-text" }, "can't be read") : logoPreview(e), h("span", { class: "face-lib-name" }, e.label));
    } else {
      tile = h("button", { class: "face-lib-tile", title: `${symbolName(x.id)}\n${setOf(x.id, symbols ?? null)}` },
        symbolPreview(x.d, x.f), h("span", { class: "face-lib-name" }, symbolName(x.id)));
    }
    tile.addEventListener("pointerdown", (ev) => this.libDown(ev, x));
    tile.onclick = (ev) => {
      if (ev.detail === 0) this.pick(x);            // Enter or Space; a pointer's click is handled by libDown
    };
    return tile;
  }

  /** Pointer down on a library tile: a click picks it; a drag carries it, at its true size, onto the face. */
  private libDown(ev: PointerEvent, x: LibEntry) {
    if (ev.button !== 0 || (x.kind === "logo" && x.e.error)) return;
    ev.preventDefault();
    const [sx, sy] = [ev.clientX, ev.clientY];
    let ghost: HTMLElement | null = null;
    const move = (m: PointerEvent) => {
      if (!ghost) {
        if (this.libMode === "swap" || Math.hypot(m.clientX - sx, m.clientY - sy) < DRAG_PX) return;
        ghost = this.ghost(x);
        document.body.append(ghost);
        this.lib.hidden = true;                     // the whole face is the drop target
      }
      ghost.style.left = `${m.clientX}px`;
      ghost.style.top = `${m.clientY}px`;
      ghost.classList.toggle("off", !this.overFace(m));
    };
    const end = (u: PointerEvent, drop: boolean) => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", cancel);
      if (!ghost) {
        if (drop) this.pick(x);
        return;
      }
      ghost.remove();
      if (drop && this.overFace(u)) this.dropAt(x, this.toFace(u));
      this.closeLibrary();
    };
    const up = (u: PointerEvent) => end(u, true);
    const cancel = (u: PointerEvent) => end(u, false);
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", cancel);
  }

  /** A new item's height and its width as it lands (mm): a logo at its own proportions, a symbol's square grid. */
  private landing(x: LibEntry): [number, number] {
    if (x.kind === "symbol") return [SYMBOL_SIZE, SYMBOL_SIZE];
    const e = x.e;
    return [LOGO_SIZE, e.w && e.h ? (LOGO_SIZE * e.w) / e.h : LOGO_SIZE * 2.5];
  }

  /** What follows the pointer while one is dragged in: as big as it will land on the face. */
  private ghost(x: LibEntry): HTMLElement {
    const f = this.info()[this.faceKey];
    const px = f ? 1 / this.mmPerPx(f) : 3;
    const [hmm, wmm] = this.landing(x);
    const k = x.kind === "symbol" ? 26 / 24 : 1;   // a symbol's preview has room for its strokes around the grid
    const el = h("div", { class: "face-lib-ghost" });
    el.style.width = `${wmm * px * k}px`;
    el.style.height = `${hmm * px * k}px`;
    el.append(x.kind === "logo" ? logoPreview(x.e) : symbolPreview(x.d, x.f));
    return el;
  }

  private overFace(e: PointerEvent): boolean {
    const r = this.svgRoot.getBoundingClientRect();
    return e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
  }

  /** The fields of a new item from the library (what goes in the box), at its starting size. */
  private newFrom(x: LibEntry): Pick<FaceItem, "id" | "size" | "rot"> & Partial<FaceItem> {
    return { id: newId(), ...fieldsOf(x), size: this.landing(x)[0], rot: 0, ...(x.kind === "symbol" ? { style: "line" } : {}) };
  }

  /** One dropped on the face: its centre where it was dropped, pinned to the nearest spot. */
  private dropAt(x: LibEntry, [px, py]: [number, number]) {
    const f = this.info()[this.faceKey];
    if (!f) return;
    const [hmm, wmm] = this.landing(x);
    used(recentOf(x));
    this.addItem({ ...this.newFrom(x), ...pin(f, [px - wmm / 2, py - hmm / 2, px + wmm / 2, py + hmm / 2]) } as FaceItem);
  }

  /** A tile clicked: the selected logo or symbol becomes this one (its place and height kept), or this one goes in
   *  at the top left. */
  private pick(x: LibEntry) {
    if (x.kind === "logo" && x.e.error) return;
    const it = this.items().find((i) => i.id === this.selected);
    this.closeLibrary();
    used(recentOf(x));
    if (this.libMode === "swap" && (it?.kind === "logo" || it?.kind === "symbol")) {
      // a logo's style (outline only or as drawn) and a symbol's (line or solid) don't carry over to the other kind
      const style = it.kind === x.kind ? it.style : x.kind === "symbol" ? "line" : undefined;
      this.change(it.id, { ...fieldsOf(x), style });
    } else this.addItem({ ...this.newFrom(x), anchor: "tl", dx: 15, dy: -15 } as FaceItem);
  }

  private remove() {
    if (!this.selected) return;
    const faces = structuredClone(this.host.faces());
    faces[this.faceKey] = (faces[this.faceKey] ?? []).filter((i) => i.id !== this.selected);
    if (!faces[this.faceKey].length) delete faces[this.faceKey];
    this.selected = null;
    this.host.commit(faces);
  }

  private duplicate() {
    const it = this.items().find((i) => i.id === this.selected);
    if (!it) return;
    // text below the original, a hole beside it (a row of pots), a pattern where it is with stones of its own
    const copy = it.kind === "pattern" ? { ...structuredClone(it), id: newId(), seed: newSeed() }
      : it.kind === "hole"
      ? { ...structuredClone(it), id: newId(), dx: it.dx + (it.shape === "rect" ? it.w ?? 10 : it.d ?? 6) + 4 }
      : { ...structuredClone(it), id: newId(), dy: it.dy - Math.max(4, it.size * 1.5) };
    this.addItem(copy);
  }

  /** Keys while the face is shown: arrows nudge (Shift 10 mm), R rotates, Ctrl+D duplicates, Del deletes. */
  key(e: KeyboardEvent): boolean {
    if (!this.face || !this.selected) return false;
    const it = this.items().find((i) => i.id === this.selected);
    if (!it) return false;
    const step = e.shiftKey ? 10 : 1;
    const k = e.key;
    if ((e.ctrlKey || e.metaKey) && k.toLowerCase() === "d") this.duplicate();
    else if (e.ctrlKey || e.metaKey || e.altKey) return false;
    else if (k === "Delete" || k === "Backspace") this.remove();
    else if ((k === "r" || k === "R") && it.kind === "pattern") return false;      // it turns by its own Turn
    else if (k === "r" || k === "R") this.change(it.id, { rot: (((it.rot ?? 0) + (e.shiftKey ? 270 : 90)) % 360) as FaceItem["rot"] });
    else if (k === "Escape") {
      this.selected = null;
      this.draw();
      this.renderBar();
    } else if (k.startsWith("Arrow")) {
      const [dx, dy] = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, step], ArrowDown: [0, -step] }[k as "ArrowUp"];
      this.moveBy(it.id, dx, dy);
    } else return false;
    return true;
  }

  // ---------------------------------------------------------------- the toolbar over the face
  private renderTools() {
    if (!this.active || this.tab === "sheets") return;
    const add: (Node | string)[] = [h("span", { class: "tb-label" }, "Add"),
      btn("Text", "Text in eV Sans, engraved", () => this.add("text")),
      btn("Library", "Your logos and the open-source symbols, with a search: drag one onto the face, or click it",
        () => this.openLibrary("add")),
      btn("SVG…", "Line art from an SVG file, engraved: its paths and shapes (convert text to paths first). " +
        "The file is kept in the box.", () => this.importSvg())];
    if (this.side === "out") {
      add.push(menuButton("Hole", "A hole through the wood (CUT), at its finished size: the kerf is taken care of",
        () => this.holeItems()));
    }
    add.push(btn("Pattern", "Fill the face with cells: Voronoi stones, hexagons or a grid, engraved as lines, hatched, " +
      "filled or cut out. It fills the pane it's in and keeps a halo round the other items", () => this.addPattern()));
    const sides = seg<"out" | "in">("Seen from", [["out", "Outside", "The face as seen from outside the box"],
      ["in", "Inside", "Its other side, as seen from inside the box: engraved on a page of its own before the sheet's, " +
        "the sheet turned over left to right"]], this.side, (v) => this.setSide(v));
    fillToolbar(this.tools, add, [sides, h("span", { class: "tb-gap" }), helpButton((b) => this.openHelp(b))]);
  }

  /** The ? card: the keys, then what the face's lines and colours mean. */
  private openHelp(anchor: HTMLElement) {
    const f = this.info()[this.faceKey];
    const inside = this.side === "in";
    const notes = ["The dashed line keeps the wood's thickness + 1.5 mm off the edges and the finger joints. An item " +
      "across it turns red and blocks the export."];
    if (f?.covered.length) notes.push(inside ? "Grey: where other parts meet this face inside the box."
      : "Grey: covered on the closed box (a lid's rim).");
    if (inside) notes.push("Inside: engraved on the part's other side. The export adds a page before the sheet's, for the " +
      "sheet turned over left to right. Holes go through anyway: add them outside.");
    if (f?.board != null) notes.push("Green dashes: the board's top. Edge connectors (Hole ▾) sit at it and only move " +
      "sideways; its height is in a connector's bar.");
    if (f?.fixed.length) notes.push("The maker's mark moves out of the items' way.");
    if (this.items().some((i) => i.kind === "pattern")) notes.push("A pattern fills the pane it's in: a divider's " +
      "slots split a face into panes. Drag it into another pane; drag a corner and it becomes a rectangle of its own. " +
      "It keeps a halo round the other items (Box around it on an item: a box instead), and clears the maker's mark.");
    helpCard(anchor, `${TITLE[this.tab]}, seen from ${inside ? "inside" : "outside"}` +
      (f ? ` · ${f.w.toFixed(0)} × ${f.h.toFixed(0)} mm` : ""), [
      ["Drag", "move an item. It pins to the nearest corner, edge middle or the centre, and keeps that place when the box changes size"],
      ["Corner", "drag a selected item's corner to size it: proportions kept, 0.5 mm steps"],
      ["R / Shift+R", "rotate a quarter turn, either way"],
      ["Arrows", "nudge 1 mm (Shift: 10 mm)"],
      ["Ctrl+D", "duplicate"],
      ["Del", "delete"],
      ["Esc", "deselect"],
      ["Ctrl+Z / Ctrl+Y", "undo / redo"],
    ], notes);
  }

  // ---------------------------------------------------------------- the bar under the face: the selected item
  private renderBar(askBoard = false) {
    const f = this.info()[this.faceKey];
    const it = this.items().find((i) => i.id === this.selected);
    this.bar.hidden = this.root.hidden || !f || !it;
    if (!f || !it) {
      fillBar(this.bar, "", []);
      return;
    }
    const kids: (Node | string)[] = [];
    let ask: HTMLInputElement | null = null;
    const num = (value: number, label: string, set: (v: number) => void, step = 0.5, min = 1) => {
      const i = h("input", { type: "number", min, step, value: value, class: "num", "aria-label": label }) as HTMLInputElement;
      i.onchange = () => {
        const v = Number(i.value);
        if (v >= min) set(v);
      };
      return i;
    };
    const mm2 = (v: number) => +Math.abs(v).toFixed(2);
    const where = `${ANCHOR_NAME[it.anchor]}${it.dx || it.dy ? `, ${mm2(it.dx)} / ${mm2(it.dy)} mm` : ""}`;
    const got = f.items.find((i) => i.id === it.id);
    const state = got?.error ? h("span", { class: "bad-text" }, it.kind === "hole" || it.kind === "pattern" ? got.error
      : `can't be read: ${got.error}`)
      : got?.bad ? h("span", { class: "bad-text" }, "runs into an edge, a finger joint or what covers it") : "";
    // pick one of two: a segmented control, like Outside | Inside
    const styleSeg = () => seg<"outline" | "hatch">("Engraving", [["outline", "Outline", "Engraved as outlines (LINE)"],
      ["hatch", "Hatched", "Filled with a drawn hatch (LINE)"]], it.style === "hatch" ? "hatch" : "outline",
      (v) => this.change(it.id, { style: v }));
    if (it.kind === "text") {
      const text = h("textarea", { rows: 1, class: "face-text", spellcheck: "false", "aria-label": "Text" }) as HTMLTextAreaElement;
      text.value = it.text ?? "";
      text.rows = Math.min(4, Math.max(1, text.value.split("\n").length));
      text.onchange = () => this.change(it.id, { text: text.value });
      kids.push(text, h("span", {}, "cap"), num(it.size, "Cap height, mm", (v) => this.change(it.id, { size: v })),
        h("span", { class: "unit" }, "mm"),
        toggle("Bold", "eV Sans Bold", !!it.bold, (on) => this.change(it.id, { bold: on })), styleSeg());
    } else if (it.kind === "hole") {
      kids.push(h("b", { title: it.shape === "notch" ? "A half-round notch in the edge, to lift a lid: drag it to the " +
        "top or bottom edge. Under a lid's rim (grey) make it deeper than the rim, so a finger reaches the rim's edge"
        : "Cut through, at its finished size" },
        it.part ?? (it.shape === "notch" ? "Thumb notch" : it.shape === "rect" ? "Rectangle hole" : "Round hole")));
      if (it.shape === "rect") {
        kids.push(num(it.w ?? 20, "Width, mm", (v) => this.change(it.id, { w: v }), 0.01, 0.5), h("span", {}, "×"),
          num(it.h ?? 10, "Height, mm", (v) => this.change(it.id, { h: v }), 0.01, 0.5), h("span", { class: "unit" }, "mm, r"),
          num(it.r ?? 0, "Corner radius, mm", (v) => this.change(it.id, { r: v }), 0.05, 0));
      } else {
        kids.push(h("span", {}, "Ø"), num(it.d ?? 6, "Diameter, mm", (v) => this.change(it.id, { d: v }), 0.01, 0.5));
      }
      kids.push(h("span", { class: "unit" }, "mm"));
      if (it.board) {                                 // an edge connector: the wall's board height lives here
        const role = this.tab;
        const v = this.host.boards()[role];
        const board = h("input", { type: "number", min: 0, step: 0.1, value: v ?? "", class: "num", placeholder: "—",
          "aria-label": "The board's top above the inside floor, mm" }) as HTMLInputElement;
        board.onchange = () => this.host.setBoard(role, board.value === "" ? null : Math.max(0, Number(board.value)));
        kids.push(h("label", { class: `check${v == null ? " bad-text" : ""}`, title: "The board's top surface above the " +
          "box's inside floor (standoff + board), the same for every connector on this wall" },
          "board at", board, "mm above the floor"));
        if (askBoard) ask = board;
      }
    } else if (it.kind === "svg") {
      kids.push(h("b", { title: "An imported SVG, kept in the box" }, it.name ?? "SVG"), h("span", {}, "height"),
        num(it.size, "Height, mm", (v) => this.change(it.id, { size: v })), h("span", { class: "unit" }, "mm"),
        styleSeg());
    } else if (it.kind === "symbol") {
      const id = it.symbol ?? "";
      kids.push(h("b", { title: `${id}, ${setOf(id, symbols ?? null)}: its drawing is kept in the box` },
        symbolName(id) || "Symbol"),
        btn("Change…", "Put another symbol or logo from the library in its place", () => this.openLibrary("swap")),
        h("span", { title: "The symbol's grid: the drawing as designed, a little inside it" }, "size"),
        num(it.size, "Symbol size, mm", (v) => this.change(it.id, { size: v })), h("span", { class: "unit" }, "mm"),
        seg<"line" | "solid">("Engraving", [["line", "Line", "One pass along each line's centre (LINE): fast, thinner " +
          "than drawn"], ["solid", "Solid", `The lines at their drawn width: filled (FILL) up to ${FILL_MAX} mm, ` +
          "hatched on LINE above"]], it.style === "solid" ? "solid" : "line", (v) => this.change(it.id, { style: v })));
      if (it.style === "solid") {
        kids.push(h("span", { class: "hint" }, it.size <= FILL_MAX ? `filled (FILL, ${FILL_MAX} mm or less)`
          : `hatched (above ${FILL_MAX} mm)`));
      }
    } else if (it.kind === "pattern") {
      kids.push(...this.patternBar(it, got));
    } else {
      if (library === null) readLibrary().then(() => this.renderBar());     // to know whether it has filled shapes
      const entry = library?.find((l) => l.logo === it.logo);
      kids.push(h("b", { title: `${it.logo} in the logos folder, linked by name: change the file and this box follows` },
        (it.logo ?? "").replace(/\.(svg|lbrn2)$/i, "") || "Logo"),
        btn("Change…", "Put another logo or symbol from the library in its place", () => this.openLibrary("swap")),
        h("span", {}, "height"), num(it.size, "Logo height, mm", (v) => this.change(it.id, { size: v })),
        h("span", { class: "unit" }, "mm"));
      if (entry?.fills) {
        kids.push(seg<"drawn" | "outline">("Engraving", [["drawn", "As drawn", "The file's Scan layers filled (FILL up to " +
          `${FILL_MAX} mm high, hatched on LINE above), its Cut and Line layers as outlines`],
        ["outline", "Outline only", "Every shape as an outline (LINE)"]], it.style === "outline" ? "outline" : "drawn",
        (v) => this.change(it.id, { style: v === "outline" ? "outline" : undefined })));
        if (it.style !== "outline") {
          kids.push(h("span", { class: "hint" }, it.size <= FILL_MAX ? `filled (FILL, ${FILL_MAX} mm high or less)`
            : `hatched (above ${FILL_MAX} mm)`));
        }
      }
    }
    // round looks the same turned; at the board it stays; a pattern turns by its own Turn
    if (!(it.kind === "hole" && (it.shape !== "rect" || it.board)) && it.kind !== "pattern") {
      kids.push(btn("Rotate", "R (Shift+R the other way)", () => this.change(it.id, { rot: (((it.rot ?? 0) + 90) % 360) as FaceItem["rot"] })));
    }
    if (it.kind !== "pattern" && it.kind !== "hole" && this.items().some((i) => i.kind === "pattern")) {
      kids.push(toggle("Box around it", "A pattern on this face clears a box round it, not a halo round its drawing",
        !!it.halo_box, (on) => this.change(it.id, { halo_box: on || undefined })));
    }
    kids.push(btn("Duplicate", "Ctrl+D", () => this.duplicate()), btn("Delete", "Del", () => this.remove()),
      h("span", { class: "hint" }, where), state);
    fillBar(this.bar, `${this.faceKey} ${it.id} ${it.kind}`, kids);
    if (ask) {
      ask.focus();
      ask.select();
    }
  }

  /** A pattern's settings: its cells, how they're engraved or cut, the gradient, its area and halo, its time. */
  private patternBar(it: FaceItem, got: FaceInfo["items"][number] | undefined): (Node | string)[] {
    const set = (patch: Partial<FaceItem>) => this.change(it.id, patch);
    const num = (value: number, label: string, apply: (v: number) => void, step: number, min: number, max = Infinity,
                 title = "") => {
      const i = h("input", { type: "number", min, ...(max < Infinity ? { max } : {}), step, value: +value.toFixed(2),
        class: "num", "aria-label": label, title: title || label }) as HTMLInputElement;
      i.onchange = () => {
        const v = Number(i.value);
        if (Number.isFinite(v) && v >= min && v <= max) apply(v);
      };
      return i;
    };
    const unit = (u: string) => h("span", { class: "unit" }, u);
    const word = (w: string, title = "") => h("span", { title }, w);
    const kind = it.pattern ?? "voronoi", style = it.style ?? "line", area = it.area ?? "pane", grad = it.grad ?? "off";
    const inside = this.side === "in";
    const out: (Node | string)[] = [
      h("b", { title: "Cells over an area of the face" }, "Pattern"),
      seg<string>("Cells", [["voronoi", "Voronoi", "Stones round scattered points"], ["hex", "Hex", "A honeycomb"],
        ["grid", "Grid", "Squares or rectangles; shift the rows for bricks"]], kind, (v) => set({ pattern: v as FaceItem["pattern"] })),
      word("cell", kind === "voronoi" ? "A stone's spacing" : kind === "hex" ? "A hexagon's width across its flats" : "A cell's width"),
      num(it.cell ?? 10, "Cell size, mm", (v) => set({ cell: v }), 0.5, 2), unit("mm"),
    ];
    if (kind === "voronoi") {
      out.push(word("even", "0: scattered at random, 100: even stones"),
        num(Math.round((it.even ?? 0.6) * 100), "Evenness, %", (v) => set({ even: v / 100 }), 10, 0, 100), unit("%"),
        btn("Shuffle", "New stones: another scatter of the same kind", () => set({ seed: newSeed() })));
    } else {
      if (kind === "grid") {
        out.push(word("shift", "Each row moved on by this share of a cell: 50 % lays bricks"),
          num(Math.round((it.shift ?? 0) * 100), "Row shift, %", (v) => set({ shift: v / 100 }), 5, 0, 100), unit("%"),
          word("ratio", "A cell's height to its width"),
          num(it.ratio ?? 1, "Height to width", (v) => set({ ratio: v }), 0.1, 0.1, 10));
      }
      out.push(word("turn"), num(it.turn ?? 0, "Turn, degrees", (v) => set({ turn: v }), 5, -360, 360), unit("°"));
    }
    // how it's engraved, or cut
    const styles: [string, string, string?][] = [["line", "Line", "Each cell's outline once (LINE): the quickest"],
      ["hatch", "Hatch", "The cells outlined and crosshatched (LINE): dark, a few minutes"],
      ["fill", "Fill", "The cells filled (FILL): solid dark, slow on a big area"]];
    if (!inside) styles.push(["cut", "Cut", `The cells cut out (CUT): a lattice, at least ${WEB_CUT} mm of wood between them`]);
    out.push(seg<string>("Engraving", styles, inside && style === "cut" ? "line" : style, (v) => {
      const patch: Partial<FaceItem> = { style: v as FaceItem["style"] };
      if (v === "cut") Object.assign(patch, { web: Math.max(WEB_CUT, it.web ?? 0), whole: it.whole ?? true });
      else if (v !== "line" && !(it.web ?? 0)) patch.web = 1.5;      // dark cells want wood between them to read
      set(patch);
    }));
    out.push(word("web", "Wood between the cells. Line at 0: one line between two cells"),
      num(it.web ?? 0, "Web, mm", (v) => set({ web: v }), 0.1, style === "cut" ? WEB_CUT : 0), unit("mm"));
    if (style === "hatch" || style === "fill") {
      out.push(toggle("Invert", "The web dark, the cells bare wood", !!it.invert, (on) => set({ invert: on || undefined })));
    }
    out.push(toggle("Whole cells", "Only cells wholly inside the area: none cut off at its edge or a halo",
      it.whole ?? style === "cut", (on) => set({ whole: on })));
    // the size gradient
    out.push(seg<string>("Gradient", [["off", "Even", "The same size everywhere"],
      ["dir", "Across", "Growing or shrinking across the area, in a direction"],
      ["item", "From item", "Growing or shrinking out from an item on the face (the title)"]], grad, (v) => {
      const patch: Partial<FaceItem> = { grad: v as FaceItem["grad"] };
      if (v !== "off" && (it.grad_start ?? 100) === (it.grad_end ?? 100)) Object.assign(patch, { grad_start: 40, grad_end: 100 });
      if (v === "item" && !it.grad_to) patch.grad_to = this.items().find((i) => i.kind !== "pattern")?.id;
      set(patch);
    }));
    if (grad === "dir") {
      out.push(num(it.angle ?? 90, "Gradient direction, degrees", (v) => set({ angle: v }), 15, -360, 360,
        "The direction it runs, from the start size to the end size: 0 left to right, 90 bottom to top"), unit("°"));
    }
    if (grad === "item") {
      const others = this.items().filter((i) => i.kind !== "pattern");
      const pick = h("select", { "aria-label": "Grows out from", title: "The item it grows out from" }) as HTMLSelectElement;
      for (const o of others) pick.append(h("option", { value: o.id, selected: o.id === it.grad_to }, this.itemLabel(o)));
      if (!others.length) pick.append(h("option", { value: "" }, "no item on this face"));
      pick.onchange = () => set({ grad_to: pick.value || undefined });
      out.push(pick);
    }
    if (grad !== "off") {
      out.push(num(it.grad_start ?? 40, "Size at the start, % of the cell", (v) => set({ grad_start: v }), 5, 5, 1000,
        grad === "item" ? "The cells' size at the item, % of the cell size" : "The cells' size at the start, % of the cell size"),
      unit("% →"), num(it.grad_end ?? 100, "Size at the end, % of the cell", (v) => set({ grad_end: v }), 5, 5, 1000,
        "The cells' size at the far end, % of the cell size"), unit("%"),
      toggle("Eased", "Changes slowly at both ends, faster in between", it.grad_curve === "ease",
        (on) => set({ grad_curve: on ? "ease" : undefined })));
    }
    // where it goes
    out.push(seg<string>("Area", [["pane", "Pane", "The pane it's in: a divider's slots split a face into panes. It follows " +
      "the pane when the box changes size"], ["panes", "All panes", "Every pane of the face, one field across the dividers"],
      ["rect", "Rectangle", "A rectangle of its own: drag it and its corners"], ["round", "Circle", "A circle of its own"]],
      area, (v) => {
        const b = got?.bounds;
        const w = b ? Math.max(10, Math.round(b[2] - b[0])) : 40, hh = b ? Math.max(10, Math.round(b[3] - b[1])) : 30;
        set(v === "rect" ? { area: "rect", w: it.w ?? w, h: it.h ?? hh } : v === "round" ? { area: "round", d: it.d ?? Math.min(w, hh) }
          : { area: v as FaceItem["area"] });
      }));
    if (area === "rect") {
      out.push(num(it.w ?? 40, "Width, mm", (v) => set({ w: v }), 0.5, 2), word("×"),
        num(it.h ?? 30, "Height, mm", (v) => set({ h: v }), 0.5, 2), unit("mm, r"),
        num(it.r ?? 0, "Corner radius, mm", (v) => set({ r: v }), 0.5, 0));
    } else if (area === "round") {
      out.push(word("Ø"), num(it.d ?? 40, "Diameter, mm", (v) => set({ d: v }), 0.5, 2), unit("mm"));
    }
    out.push(word("halo", "Bare wood round the other items on the face"),
      num(it.margin ?? 2, "Halo, mm", (v) => set({ margin: v }), 0.5, 0), unit("mm"));
    if (got?.minutes != null) {
      const what = style === "cut" ? `${got.count ?? 0} cells cut, ` : "";
      out.push(h("span", { class: got.slow ? "msg-warn" : "hint", title: "A first guess, as the sheets' times: LightBurn's " +
        "preview has the real number" }, `${what}~${got.minutes} min`));
    }
    return out;
  }

  /** An item as the gradient's list names it. */
  private itemLabel(i: FaceItem): string {
    if (i.kind === "text") return `“${(i.text ?? "").split("\n")[0].slice(0, 24)}”`;
    if (i.kind === "logo") return (i.logo ?? "logo").replace(/\.(svg|lbrn2)$/i, "");
    if (i.kind === "symbol") return symbolName(i.symbol ?? "") || "symbol";
    if (i.kind === "svg") return i.name ?? "SVG";
    if (i.kind === "hole") return i.part ?? (i.shape === "notch" ? "thumb notch" : i.shape === "rect" ? "rectangle hole" : `Ø${i.d} hole`);
    return i.kind;
  }
}
