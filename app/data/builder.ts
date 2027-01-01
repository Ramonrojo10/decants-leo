/**
 * Catálogo del armador de Seiko Mods: solo piezas propias de Leo, en cinco clases
 * (GMT, Nautilus, Santos, Daytona y Day-Date). Dentro de cada clase todo es combinable.
 *
 * Cada capa de public/builder/leo/<clase> es una pieza real con el fondo
 * quitado, en el mismo lienzo de 1000 x 2000 px (1000 px = 48 mm, centro de la
 * esfera en 500,1000), así que se apilan sin desplazamientos.
 * Se generan con scripts/builder/export_leo_parts.py. Las variantes santos-17 en adelante
 * salen de esas mismas capas con scripts/builder/santos_variants.py.
 */

export type ClassId = "gmt" | "nautilus" | "santos" | "daytona" | "daydate";
export type StepId = "case" | "dial" | "bezel" | "bracelet" | "strap";

/** NH35 automático (el normal), NH34 con aguja GMT o cronógrafo VK63 mecacuarzo. */
export type Movement = "nh35" | "nh34" | "vk";

/** Versiones de la clase GMT / Submariner: comparten caja, bisel y extensible; cambia la esfera. */
export type GmtVersion = "gmt" | "sub";

export type PartOption = {
  id: string;
  name: string;
  detail: string;
  /** Cajas y esferas de cronógrafo (vk) y esferas con aguja GMT (nh34); sin valor = NH35. */
  movement?: Movement;
  /** Zurdo: corona a la izquierda y fecha a las 9; su caja y su esfera van juntas. */
  lefty?: boolean;
};

export type Step = {
  id: StepId;
  label: string;
  question: string;
  options: PartOption[];
};

export type Build = { cls: ClassId; parts: Partial<Record<StepId, string>> };

export const FAMILY = {
  name: "Mod · movimiento japonés NH35",
  note: "Piezas reales de Leo · todas combinables dentro de su clase",
};

export const MOVEMENTS: Record<Movement, { family: string; spec: string }> = {
  nh35: { family: FAMILY.name, spec: "Japonés NH35 automático" },
  nh34: { family: "Mod · movimiento japonés NH34", spec: "Japonés NH34 automático con aguja GMT" },
  vk: { family: "Mod · cronógrafo japonés VK63", spec: "Japonés VK63 mecacuarzo, cronógrafo (usa pila)" },
};

/** Donde hay variantes de color dibujadas sobre las piezas de Leo. */
export const noteOf = (cls: ClassId) => (cls === "santos" || cls === "daydate" || cls === "gmt" ? "Vista ilustrativa · Leo confirma cada pieza" : FAMILY.note);

/** Aviso del armador: solo en las clases donde la caja limita las esferas. */
export const comboNoteOf = (cls: ClassId) =>
  cls === "santos" ? "En los modelos cronógrafo, las opciones de carátula son limitadas." : null;

export const CLASSES: { id: ClassId; label: string; name: string }[] = [
  { id: "gmt", label: "GMT / Submariner", name: "GMT / Submariner" },
  { id: "nautilus", label: "Nautilus", name: "Clase Nautilus" },
  { id: "santos", label: "Santos", name: "Clase Santos" },
  { id: "daytona", label: "Daytona", name: "Clase Daytona" },
  { id: "daydate", label: "Day-Date", name: "Clase Day-Date" },
];

const opt = (cls: ClassId, id: string, name: string): PartOption => ({
  id,
  name,
  detail: `Pieza de Leo · compatible con toda la clase ${CLASSES.find((c) => c.id === cls)!.label}`,
});
const list = (cls: ClassId, items: [string, string][]) => items.map(([id, name]) => opt(cls, id, name));

const crono = (cls: ClassId, items: [string, string][]): PartOption[] =>
  items.map(([id, name]) => ({ id, name, detail: "Cronógrafo VK63 mecacuarzo · caja y esfera de cronógrafo van juntas", movement: "vk" }));

const conAgujaGmt = (items: [string, string][]): PartOption[] =>
  list("gmt", items).map((o) => ({ ...o, movement: "nh34" }));

const zurdo = (items: [string, string][], movement?: Movement): PartOption[] =>
  items.map(([id, name]) => ({ id, name, detail: "Zurdo · su caja y su esfera van juntas", movement, lefty: true }));

export const GMT_VERSIONS: { id: GmtVersion; label: string; detail: string }[] = [
  { id: "gmt", label: "GMT", detail: "Con aguja GMT · NH34" },
  { id: "sub", label: "Submariner", detail: "Sin aguja GMT · NH35" },
];

export const STEPS: Record<ClassId, Step[]> = {
  gmt: [
    {
      id: "case",
      label: "Caja",
      question: "¿Con qué caja empezamos?",
      options: [
        ...list("gmt", [
        ["gmt-02", "Acero"],
        ["gmt-05", "Oro rosa"],
        ["gmt-07", "Bicolor oro rosa"],
        ["gmt-12", "Oro amarillo"],
        ["gmt-13", "Bicolor oro amarillo"],
        ["gmt-14", "Negro PVD"],
        ]),
        ...zurdo([["gmt-15", "Acero zurdo · corona a la izquierda"]]),
      ],
    },
    {
      id: "dial",
      label: "Esfera",
      question: "¿Qué esfera?",
      options: [
        ...conAgujaGmt([
        ["gmt-01", "Aventurina azul · manecillas doradas"],
        ["gmt-02", "Negra · aguja GMT roja"],
        ["gmt-03", "Meteorito · aguja GMT roja"],
        ["gmt-05", "Negra · detalles oro rosa"],
        ["gmt-08", "Negra · aguja GMT azul"],
        ["gmt-09", "Negra · aguja GMT morada"],
        ["gmt-10", "Meteorito · aguja GMT verde"],
        ["gmt-11", "Negra · aguja GMT verde"],
        ["gmt-12", "Negra · detalles dorados"],
        ["gmt-13", "Blanca · aguja GMT naranja"],
        ]),
        ...list("gmt", [
          ["sub-01", "Negra"],
          ["sub-02", "Azul"],
          ["sub-03", "Verde"],
          ["sub-04", "Azul degradado a negro"],
          ["sub-05", "Gris · segundero turquesa"],
          ["sub-06", "Azul · segundero rojo"],
          ["sub-07", "Chocolate · detalles oro rosa"],
          ["sub-08", "Negra · detalles dorados"],
          ["sub-09", "Negra · detalles oro rosa"],
          ["sub-10", "Azul · detalles dorados"],
        ]),
        ...zurdo([["gmt-15", "Zurda negra · aguja GMT verde"]], "nh34"),
        ...zurdo([["sub-12", "Zurda negra"]]),
      ],
    },
    {
      id: "bezel",
      label: "Bisel",
      question: "¿Y el bisel?",
      options: list("gmt", [
        ["gmt-02", "Rojo"],
        ["gmt-03", "Pepsi (azul y rojo)"],
        ["gmt-01", "Negro y dorado"],
        ["gmt-04", "Negro y gris"],
        ["gmt-05", "Root Beer (café y negro)"],
        ["gmt-08", "Batman (azul y negro)"],
        ["gmt-09", "Morado y negro"],
        ["gmt-11", "Sprite (verde y negro)"],
        ["gmt-12", "Coke (negro y rojo)"],
        ["gmt-13", "Negro y gris, oro rosa"],
        ["gmt-14", "Acero 24 h"],
        ["gmt-16", "Negro mate 24 h"],
        ["gmt-17", "Negro mate 24 h, borde PVD"],
        ["sub-01", "60 min · negro"],
        ["sub-02", "60 min · azul"],
        ["sub-03", "60 min · verde"],
        ["sub-04", "60 min · negro y dorado"],
        ["sub-05", "60 min · azul y dorado"],
        ["sub-06", "60 min · gris plata en relieve"],
        ["sub-07", "60 min · negro mate"],
        ["sub-08", "60 min · negro mate, borde dorado"],
        ["sub-09", "60 min · negro mate, borde oro rosa"],
        ["sub-10", "60 min · negro mate PVD"],
        ["sub-11", "60 min · oro rosa en relieve"],
      ]),
    },
    {
      id: "bracelet",
      label: "Extensible",
      question: "¿Y el extensible?",
      options: list("gmt", [
        ["gmt-02", "Jubilee acero"],
        ["gmt-01", "Jubilee bicolor dorado"],
        ["gmt-07", "Jubilee bicolor oro rosa"],
        ["gmt-08", "Oyster acero"],
        ["gmt-05", "Oyster oro rosa"],
        ["gmt-12", "Oyster oro amarillo"],
        ["gmt-13", "Oyster bicolor dorado"],
        ["gmt-14", "Oyster bicolor oro rosa"],
        ["gmt-15", "Oyster negro PVD"],
        ["gmt-16", "Jubilee oro amarillo"],
        ["gmt-17", "Jubilee oro rosa"],
        ["gmt-18", "Caucho negro"],
      ]),
    },
  ],
  nautilus: [
    {
      id: "case",
      label: "Caja",
      question: "¿Con qué caja empezamos?",
      // naut-03 (acero), naut-08 (oro rosa), naut-05 (negro PVD): las más limpias
      options: list("nautilus", [
        ["naut-03", "Acero"],
        ["naut-08", "Oro rosa"],
        ["naut-05", "Negro PVD"],
        ["naut-20", "Oro rosa · piedras azules"],
        ["naut-21", "Oro rosa · piedras fucsia"],
        ["naut-24", "Acero · piedras azules"],
      ]),
    },
    {
      id: "dial",
      label: "Esfera",
      question: "¿Qué esfera?",
      options: list("nautilus", [
        ["naut-01", "Amarillo a verde"],
        ["naut-02", "Azul"],
        ["naut-03", "Rosa"],
        ["naut-04", "Rosa a violeta"],
        ["naut-05", "Negra"],
        ["naut-06", "Gris plata"],
        ["naut-07", "Verde esmeralda"],
        ["naut-08", "Café degradado"],
        ["naut-09", "Blanca"],
        ["naut-10", "Gris carbón"],
        ["naut-11", "Azul Tiffany"],
        ["naut-12", "Negra · corazón abierto"],
        ["naut-13", "Azul · corazón abierto"],
        ["naut-14", "Turquesa · corazón abierto"],
        ["naut-15", "Azul marino · corazón abierto"],
        ["naut-16", "Negra y azul · corazón abierto"],
        ["naut-17", "Café chocolate"],
        ["naut-18", "Café · corazón abierto"],
        ["naut-19", "Negra · corazón abierto (oro rosa)"],
      ]),
    },
    {
      id: "strap",
      label: "Correa",
      question: "¿Y la correa?",
      options: list("nautilus", [
        ["naut-03", "Extensible acero"],
        ["naut-08", "Extensible oro rosa"],
        ["naut-05", "Extensible negro PVD"],
        ["naut-15", "Piel azul"],
        ["naut-16", "Piel negra"],
        ["naut-17", "Piel café"],
      ]),
    },
  ],
  santos: [
    {
      id: "case",
      label: "Caja",
      question: "¿Con qué caja empezamos?",
      options: [
        ...list("santos", [
          ["santos-08", "Acero"],
          ["santos-05", "Acero bisel negro"],
          ["santos-17", "Acero bisel azul"],
          ["santos-12", "Bicolor oro amarillo"],
          ["santos-19", "Bicolor oro rosa"],
          ["santos-18", "Oro rosa"],
          ["santos-16", "Negro PVD"],
        ]),
        ...crono("santos", [
          ["santos-22", "Cronógrafo · acero bisel negro"],
          ["santos-21", "Cronógrafo · bicolor oro amarillo"],
          ["santos-20", "Cronógrafo · negro PVD"],
        ]),
      ],
    },
    {
      id: "dial",
      label: "Esfera",
      question: "¿Qué esfera?",
      options: [
        ...list("santos", [
        ["santos-08", "Azul"],
        ["santos-19", "Azul a rayas, fecha a las 6"],
        ["santos-02", "Negra"],
        ["santos-01", "Café degradado"],
        ["santos-11", "Verde"],
        ["santos-10", "Roja con fecha"],
        ["santos-21", "Gris degradado, fecha a las 6"],
        ["santos-15", "Blanca clásica"],
        ["santos-20", "Blanca, fecha a las 6"],
        ["santos-09", "Blanca guilloché con fecha"],
        ["santos-17", "Blanca arábiga"],
        ["santos-13", "Azul arábiga"],
        ["santos-16", "Arena arábiga"],
        ["santos-07", "Skeleton blanca"],
        ["santos-24", "Skeleton negra"],
        ["santos-25", "Skeleton turquesa"],
        ["santos-26", "Skeleton oro rosa"],
        ["santos-27", "Skeleton abierta, sin números"],
        ["santos-03", "Time Is Money blanca"],
        ["santos-14", "Time Is Money negra"],
        ["santos-04", "The World Is Yours"],
        ["santos-05", "Fuck 9,5"],
        ["santos-18", "Fuck 9,5 negra"],
        ]),
        ...crono("santos", [
          ["santos-22", "Cronógrafo plateada"],
          ["santos-23", "Cronógrafo plateada, aros dorados"],
        ]),
      ],
    },
    {
      id: "strap",
      label: "Correa",
      question: "¿Y la correa?",
      options: list("santos", [
        ["santos-08", "Extensible acero"],
        ["santos-17", "Extensible acero, tornillos azules"],
        ["santos-20", "Extensible bicolor oro amarillo"],
        ["santos-19", "Extensible bicolor oro rosa"],
        ["santos-18", "Extensible oro rosa"],
        ["santos-16", "Extensible negro PVD"],
        ["santos-21", "Caucho negro"],
        ["santos-09", "Piel azul"],
        ["santos-12", "Piel café"],
        ["santos-15", "Piel negra"],
      ]),
    },
  ],
  daytona: [
    {
      id: "case",
      label: "Caja y bisel",
      question: "¿Con qué caja y bisel empezamos?",
      options: list("daytona", [
        ["dt-02", "Acero · bisel acero"],
        ["dt-07", "Acero · bisel cerámica negra"],
        ["dt-01", "Oro amarillo · bisel oro"],
        ["dt-08", "Oro amarillo · bisel cerámica negra"],
        ["dt-05", "Oro rosa · bisel cerámica negra"],
        ["dt-14", "Acero · bisel rainbow"],
        ["dt-15", "Acero · bisel piedras blancas"],
        ["dt-11", "Oro rosa · bisel rainbow"],
        ["dt-10", "Oro rosa · bisel piedras blancas"],
      ]),
    },
    {
      id: "dial",
      label: "Esfera",
      question: "¿Qué esfera?",
      options: list("daytona", [
        ["dt-02", "Negra panda"],
        ["dt-01", "Negra con oro"],
        ["dt-03", "Plata panda"],
        ["dt-08", "Champagne"],
        ["dt-07", "Negra arábiga"],
        ["dt-06", "Azul arábiga"],
        ["dt-04", "Azul cielo arábiga"],
        ["dt-05", "Negra arábiga oro rosa"],
        ["dt-09", "Negra rainbow"],
        ["dt-12", "Blanca con subesferas azules"],
        ["dt-14", "Azul con subesferas blancas"],
        ["dt-13", "Nácar azul cielo"],
        ["dt-11", "Pavé de diamantes rainbow"],
        ["dt-10", "Giraffe con diamantes"],
      ]),
    },
    {
      id: "strap",
      label: "Extensible",
      question: "¿Y el extensible?",
      options: list("daytona", [
        ["dt-02", "Oyster acero"],
        ["dt-11", "Oyster oro rosa"],
        ["dt-08", "Oysterflex goma negra"],
      ]),
    },
  ],
  daydate: [
    {
      id: "case",
      label: "Caja y bisel",
      question: "¿Con qué caja y bisel empezamos?",
      options: list("daydate", [
        ["dd-05", "Acero"],
        ["dd-07", "Oro amarillo"],
        ["dd-08", "Oro rosa"],
      ]),
    },
    {
      id: "dial",
      label: "Esfera",
      question: "¿Qué esfera?",
      options: list("daydate", [
        ["dd-01", "Azul rey"],
        ["dd-02", "Negra"],
        ["dd-10", "Negra con oro"],
        ["dd-09", "Verde"],
        ["dd-11", "Verde olivo, romanos oro rosa"],
        ["dd-03", "Chocolate"],
        ["dd-12", "Chocolate, romanos oro rosa"],
        ["dd-14", "Chocolate, marcadores baguette"],
        ["dd-13", "Champagne, romanos oro"],
        ["dd-04", "Azul cielo arábiga"],
        ["dd-05", "Gris arábiga"],
        ["dd-06", "Chocolate arábiga"],
        ["dd-07", "Blanca arábiga oro"],
        ["dd-08", "Blanca arábiga oro rosa"],
      ]),
    },
    {
      id: "strap",
      label: "Extensible",
      question: "¿Y el extensible?",
      options: list("daydate", [
        ["dd-01", "President acero"],
        ["dd-09", "President oro amarillo"],
        ["dd-03", "President oro rosa"],
        ["dd-02", "Jubilee acero"],
        ["dd-07", "Jubilee oro amarillo"],
        ["dd-08", "Jubilee oro rosa"],
      ]),
    },
  ],
};

export const DEFAULT_PARTS: Record<ClassId, Build["parts"]> = {
  gmt: { case: "gmt-02", dial: "gmt-02", bezel: "gmt-02", bracelet: "gmt-02" },
  nautilus: { case: "naut-03", dial: "naut-02", strap: "naut-03" },
  santos: { case: "santos-08", dial: "santos-08", strap: "santos-08" },
  daytona: { case: "dt-02", dial: "dt-02", strap: "dt-02" },
  daydate: { case: "dd-05", dial: "dd-01", strap: "dd-01" },
};

export const defaultBuild = (cls: ClassId): Build => ({ cls, parts: { ...DEFAULT_PARTS[cls] } });

export function optionOf(cls: ClassId, step: StepId, id: string) {
  return STEPS[cls].find((s) => s.id === step)!.options.find((o) => o.id === id)!;
}

/** En Santos manda la caja (automático o cronógrafo); en GMT / Submariner manda la esfera. */
export const movementOf = (build: Build): Movement => {
  const step = build.cls === "gmt" ? "dial" : "case";
  return optionOf(build.cls, step, build.parts[step]!).movement ?? "nh35";
};

export const gmtVersionOf = (build: Build): GmtVersion => (movementOf(build) === "nh34" ? "gmt" : "sub");

/** Cambia entre GMT y Submariner: conserva caja y extensible, y pone esfera y bisel de esa versión. */
export function withGmtVersion(build: Build, version: GmtVersion): Build {
  if (gmtVersionOf(build) === version) return build;
  const bezel = version === "gmt" ? "gmt-02" : "sub-01";
  // withPart cambia la esfera por la zurda si la caja es zurda
  return withPart({ ...build, parts: { ...build.parts, bezel } }, "dial", version === "gmt" ? "gmt-02" : "sub-01");
}

/** Opciones de un paso; la esfera se limita a las del mismo movimiento que la caja. */
export function optionsFor(build: Build, step: Step) {
  // los biseles se combinan todos; primero van los propios de la versión elegida
  if (build.cls === "gmt" && step.id === "bezel") {
    const own = `${gmtVersionOf(build)}-`;
    return [...step.options].sort((a, b) => Number(b.id.startsWith(own)) - Number(a.id.startsWith(own)));
  }
  if (step.id !== "dial") return step.options;
  const movement = movementOf(build);
  const lefty = Boolean(optionOf(build.cls, "case", build.parts.case!).lefty);
  return step.options.filter((o) => (o.movement ?? "nh35") === movement && Boolean(o.lefty) === lefty);
}

/** Cambia una pieza; si la caja nueva usa otro movimiento, pone una esfera que sí le queda. */
export function withPart(build: Build, step: StepId, id: string): Build {
  const next: Build = { ...build, parts: { ...build.parts, [step]: id } };
  const dials = optionsFor(next, STEPS[next.cls].find((s) => s.id === "dial")!);
  if (!dials.some((o) => o.id === next.parts.dial)) next.parts.dial = dials[0].id;
  return next;
}

/** Los Day-Date llevan Miyota 8285: el NH35 no marca el día de la semana. */
const MIYOTA_8285 = { family: "Mod · movimiento japonés Miyota 8285", spec: "Japonés Miyota 8285 automático (día y fecha)" };

/** Todos los Daytona son cronógrafos VK63. */
export const movementInfoOf = (build: Build) =>
  build.cls === "daydate" ? MIYOTA_8285 : MOVEMENTS[build.cls === "daytona" ? "vk" : movementOf(build)];

export function combosOf(cls: ClassId) {
  const steps = STEPS[cls];
  if (cls === "gmt") {
    const by = (lefty: boolean) =>
      steps.reduce((total, s) => total * (s.id === "case" || s.id === "dial" ? s.options.filter((o) => Boolean(o.lefty) === lefty) : s.options).length, 1);
    return by(false) + by(true);
  }
  const per = (movement: Movement) =>
    steps.reduce(
      (total, s) =>
        total * (s.id === "case" || s.id === "dial" ? s.options.filter((o) => (o.movement ?? "nh35") === movement) : s.options).length,
      1,
    );
  return per("nh35") + per("vk");
}

export function encodeBuild(build: Build) {
  return [build.cls, ...STEPS[build.cls].map((s) => build.parts[s.id])].join(".");
}

export function decodeBuild(value: string | null): Build | null {
  if (!value) return null;
  const [cls, ...ids] = value.split(".");
  if (cls !== "gmt" && cls !== "nautilus" && cls !== "santos" && cls !== "daytona" && cls !== "daydate") return null;
  const steps = STEPS[cls];
  if (ids.length !== steps.length) return null;
  const parts: Build["parts"] = {};
  for (const [i, step] of steps.entries()) {
    if (!step.options.some((o) => o.id === ids[i])) return null;
    parts[step.id] = ids[i];
  }
  const build: Build = { cls, parts };
  const dial = optionsFor(build, steps.find((s) => s.id === "dial")!);
  return dial.some((o) => o.id === parts.dial) ? build : null;
}

export type Layer = { slot: string; src: string };

const src = (cls: ClassId, name: string) => `/builder/leo/${cls}/${name}.webp`;

/** Capas de atrás hacia adelante, todas del mismo lienzo 1000 x 2000. */
export function layersOf(build: Build): Layer[] {
  const p = build.parts;
  if (build.cls === "gmt") {
    return [
      { slot: "bracelet", src: src("gmt", `bracelet-${p.bracelet}`) },
      { slot: "case", src: src("gmt", `case-${p.case}`) },
      { slot: "shadow", src: src("gmt", `shadowbezel-${p.case}`) },
      { slot: "dial", src: src("gmt", `dial-${p.dial}`) },
      { slot: "shadow", src: src("gmt", "shadowdial") },
      { slot: "bezel", src: src("gmt", `bezel-${p.bezel}`) },
    ];
  }
  const cls = build.cls;
  return [
    { slot: "strap", src: src(cls, `strap-${p.strap}`) },
    { slot: "dial", src: src(cls, `dial-${p.dial}`) },
    { slot: "shadow", src: src(cls, "shadowdial") },
    { slot: "case", src: src(cls, `case-${p.case}`) },
  ];
}

/** Imagen de la pieza para el selector. */
export function thumbOf(cls: ClassId, step: StepId, id: string) {
  const type = step === "bracelet" ? "bracelet" : step;
  return src(cls, `${type}-${id}`);
}
