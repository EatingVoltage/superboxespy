// Shapes of what Python sends back (superboxes.api) and of the files this app saves.

export type Pt = [number, number];
export type Seg = [number, number] | [number, number, number, number, number, number]; // line end | c1 c2 end

export interface Subpath { start: Pt; segs: Seg[]; closed: boolean }
export interface ShapePoly { outer: Pt[]; holes: Pt[][] }
export interface Wall { x: number; y: number; edges: string; label: string; frame: number[] }

export interface PartJ {
  index: number;
  name: string;
  w: number;
  h: number;
  paths: Record<string, Subpath[]>;       // "2" = CUT, "1" = LINE, "30" = T1
  labels: { text: string; x: number; y: number; size: number; align: string }[];
  shape: ShapePoly[] | null;
  children?: ShapePoly[][];
  area: number;
  walls: Wall[];
  // lines, or polys: FILL's areas [outer, holes...] (their outlines are those rings); item: the face item it is
  deco: { layer: number; lines?: Pt[][]; polys?: Pt[][][]; side?: "in"; item?: string }[];
}

export interface Placement { part: number; sheet: number; x: number; y: number; rot: number }

export interface Build {
  ok: boolean;
  error?: string;
  title: string;
  parts: PartJ[];
  placements: Placement[];
  too_big: number[];
  sheets: { index: number; offcut: number }[];
  warnings: string[];
  // layout: TrayLayout's wall grid in step with sx/sy; params: values the build tidied (TypeTray's removed sections)
  info: { cli: string; thickness: number; burn: number; layout?: string; params?: Record<string, any> };
  boxes_version: string;
  mark: string;
  notes?: string;
  assembly?: unknown;
  stampcase?: StampData;       // StampCase only: what the board editor draws and hit-tests
  faces?: Record<string, FaceInfo>;   // the closed box's faces for the face editor (python/superboxes/faces.py)
}

/** A logo in the library (python faces.library): its size as drawn, whether it has filled shapes, and a preview's
 *  path data (y up, inside `box`). A file that can't be read has only its error. */
export interface LogoEntry {
  logo: string;
  label: string;
  w?: number;
  h?: number;
  box?: number[];
  fills?: boolean;
  lines?: string;
  fill?: string;
  error?: string;
}

/** An item on a box face, in the face's view seen from outside (mm, y up): its own anchor point sits (dx, dy) from
 *  the face's, so it keeps its place when the box changes size (python/superboxes/faces.py). */
export interface FaceItem {
  id: string;
  kind: "text" | "logo" | "svg" | "symbol" | "hole" | "pattern";
  text?: string;               // lines split by \n
  logo?: string;               // a file in the logos folder (.svg or .lbrn2), linked by name
  symbol?: string;             // a library symbol's id ("lucide:midi-port"), with its drawing as placed (src/symbols.ts):
  path?: string;               // ... stroked, SVG path data on a 24-unit grid
  path_fill?: string;          // ... filled
  svg?: string;                // an imported SVG's text: in the box file and for Python
  svg_ref?: string;            // ... in the page: that text in its store instead (src/svgs.ts)
  name?: string;               // the imported file's name
  shape?: "round" | "rect" | "notch";   // a hole: round (d), a rectangle (w, h, corner radius r), or a thumb notch
                                        // (d, its centre on the top or bottom edge), mm, the finished size
  d?: number;
  w?: number;
  h?: number;
  r?: number;
  part?: string;               // the library part a hole is for
  board?: boolean;             // an edge connector's opening: at the board's height on its wall, it moves sideways only
  lift?: number;               // its bottom from the board's top, mm (-0.5: air below)
  size: number;                // cap height, a logo's height, or a symbol's grid, mm
  bold?: boolean;
  style?: "outline" | "hatch" | "line" | "solid" | "fill" | "cut";   // a .lbrn2 logo: "outline" for outlines only,
                                                    // else as drawn; a symbol: its centre lines, or its strokes
                                                    // filled; a pattern: line, hatch, fill or cut
  halo_box?: boolean;          // a pattern under it clears a box round it, not a halo round its drawing
  // a pattern (python/superboxes/patterns.py, .grill/surface-patterns.md): cells over its area, engraved or cut
  pattern?: "voronoi" | "hex" | "grid";
  area?: "pane" | "panes" | "rect" | "round";   // its pane (the one its anchor point is in), every pane, or a shape
                                                // (w, h, r / d)
  cell?: number;               // mm: a stone's spacing, a hexagon's width, a square's side
  web?: number;                // mm of wood between the cells
  invert?: boolean;            // hatch, fill: the web dark, not the cells
  whole?: boolean;             // whole cells only (none cut off at the area's edge)
  even?: number;               // Voronoi: 0 random .. 1 even stones
  shift?: number;              // grid: each row moved on by this share of a cell (0.5: bricks)
  ratio?: number;              // grid: a cell's height / width
  turn?: number;               // hex, grid: degrees
  grad?: "off" | "dir" | "item";   // the size gradient: along a direction, or out from an item
  angle?: number;              // its direction, degrees (90: from the bottom up)
  grad_to?: string;            // the item it grows out from
  grad_start?: number;         // % of the cell at the start (the item)
  grad_end?: number;           // % at the far end
  grad_curve?: "linear" | "ease";
  margin?: number;             // mm: the halo round the items on it
  seed?: number;
  rot: 0 | 90 | 180 | 270;
  anchor: string;              // tl t tr l c r bl b br
  dx: number;
  dy: number;
}

/** A face as Python drew it: its size, outline and free area (rings, view coordinates) and each item's place. An
 *  engraved item's lines are its part's deco (item: its id), seen through rot and off: view = rot · part + off. */
export interface FaceInfo {
  part: number;
  w: number;
  h: number;
  rot: number[][];
  off: number[];
  outline: number[][][];
  free: number[][][];
  covered: number[][][];       // what other parts cover on the closed box (a lid's rim over a wall)
  fixed: number[][][];         // what else is engraved there (the maker's mark), lines
  floor: number | null;        // a wall's: the box's inside floor, view y
  board: number | null;        // a wall's: the board's top, view y, once its height is set
  items: { id: string; bounds: number[] | null; bad: boolean; lines?: number[][][]; error?: string;
           hole?: boolean;      // lines: a hole's, or a cut pattern's cells (cut, not in the deco)
           pattern?: boolean; minutes?: number; slow?: boolean; count?: number | null }[];
           // a pattern's: its time (minutes, slow: a long fill), how many cells it cuts
}

// ------------------------------------------------------------------ the stamp case (python/superboxes/stampcase)
export type Side = "left" | "right" | "bottom" | "top";
export interface Pocket {
  name: string; w: number; h: number; x: number; y: number;      // stamp size as placed, air not included
  notch_side: Side; notch_end: "low" | "high"; label_pos: "notch" | "side" | "end"; id: string;
  thickness?: number;                                            // optional stamp thickness, 0 = not given
}
export interface Block { x: number; y: number; size: number; rot: number; placed: boolean }
export type BlockKey = "top_block" | "lid_title" | "lid_logo";
/** A stamp case: a box file's params for generator "StampCase" (model.Case). */
export interface Case {
  project: string; pocket_boards: number; air: number; logo: string;
  pockets: Pocket[]; magnets: [number, number][]; magnets_auto: boolean;
  top_block: Block; lid_title: Block; lid_logo: Block;
}
export interface Problem { level: "error" | "warning"; text: string; refs: string[] }
export interface StampData {
  rect: [number, number, number, number];
  origin: [number, number];                 // design = part coordinates + origin
  boards: { key: string; title: string; part: number }[];
  top_key: string;
  pockets: { id: string; hole: ShapePoly[]; label_box: ShapePoly[] | null }[];
  magnets: [number, number][];
  magnet_r: number;
  blocks: Record<BlockKey, { region: ShapePoly[] | null; x: number; y: number; size: number; rot: number; placed: boolean }>;
  problems: Problem[];
  size: [number, number];
  max_board: [number, number];
  per_sheet: number;
  sheets: number | null;
  hint: [number, string, number] | null;    // (mm smaller, "narrower" | "shorter", sheets then)
  depth: number;
  logos: string[];
  snap: number; web: number; magnet_wood: number;
}

export interface Param {
  name: string;
  kind: "float" | "int" | "bool" | "choice" | "edge" | "sections" | "ints" | "text" | "dividers";
  default: any;
  help: string;
  min?: number;
  max?: number;
  step?: number;
  choices?: string[];
  labels?: Record<string, string>;
}
export interface Group { title: string; advanced: boolean; params: Param[] }

export interface Sheet { name: string; w: number; h: number; usable: number }
export const A3: Sheet = { name: "A3", w: 297, h: 420, usable: 390 };

export type Fit = "press" | "glue";

// What a material is right now on this machine: thickness and fits measured with calipers.
export interface MaterialProfile {
  key: string;                 // evlaser machine.MATERIALS key - decides the LightBurn layer values
  label: string;
  thickness: number;
  thicknessMeasured: boolean;
  kerfX: number | null;        // mm, from the 00a strips
  kerfY: number | null;
  fitPress: number | null;     // winners from the 00b comb, as offsets on top of kerf / 2
  fitGlue: number | null;
  measuredOn: string | null;   // ISO date of the last calibration entry
}

export interface Options {
  labels_engrave: boolean;
  mark: { enabled: boolean; text: string | null; part: number | null };
  rest_cuts: boolean;        // a last layer cuts each sheet's rest wood free (sheets.rest_pieces)
}

// A saved box (.sbox, JSON; .box.json before 2026-11-07). Every parameter is stored, not only the changed ones, so a later boxes.py with other
// defaults still makes the same box.
export interface BoxConfig {
  app: "superboxespy";
  version: 1;
  name: string;
  generator: string;
  boxes_version: string;
  params: Record<string, any>;
  // per axis: burn_x / burn_y, always for a stamp case (kerf / 2, no fit); stamp case files before 2026-11-12 also
  // carry that kerf (kerf_x / kerf_y), unread now
  material: { key: string; thickness: number; fit: Fit; burn: number; burn_x?: number; burn_y?: number;
              kerf_x?: number; kerf_y?: number };
  sheet: Sheet;
  layout: Placement[] | null;  // the hand-arranged layout, null = packed automatically
  options: Options;
  faces?: Record<string, FaceItem[]>;   // the face editor's items per face (top, front, ...)
  boards?: Record<string, number>;      // per wall: the board's top above the inside floor, mm (edge connectors)
  notes: string;
  saved: string;
}

export interface OutFile { name: string; kind: "lbrn2" | "svg"; content: string; minutes?: Record<string, number>; offcut?: number }
/** export / calibration_export: ONE .lbrn2 project (a page per sheet), one .svg per sheet, the numbers per sheet. */
export interface ExportResult {
  ok: boolean;
  error?: string;
  files: OutFile[];
  sheets: { minutes: Record<string, number>; offcut: number }[];
  kept: boolean;               // layer settings carried over from a LightBurn-saved version of the project
}
