"use client";

import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

import { cn } from "@/lib/utils";

gsap.registerPlugin(ScrollTrigger);

// The PC is rendered in Blender (blender/build_pc.py) as a sequence of
// frames, assembled to fully exploded. Scrolling through this section scrubs
// that sequence on a canvas. labels.json, written by the same render, says
// where each part's callout dot sits in every frame.

type Track = [x: number, y: number, t: number][];
type Labels = {
  frames: number;
  width: number;
  height: number;
  parts: Record<string, { label: string; track: Track }>;
};

// In the order they come out of the case. `pos` is which corner of its dot
// the callout sits at (up/down, right/left), chosen so neighbours in the
// crowded middle of the exploded view don't overlap.
type Corner = "ur" | "ul" | "dr" | "dl";
const PARTS: Record<string, { name: string; spec: string; pos: Corner }> = {
  glass: { name: "Glass panels", spec: "tempered, front and side", pos: "ur" },
  gpu: { name: "Graphics card", spec: "triple fan, 336 mm", pos: "ur" },
  rad: { name: "360 mm radiator", spec: "3 × 120 mm fans", pos: "ur" },
  fans: { name: "Intake fans", spec: "3 × 120 mm, bottom", pos: "ur" },
  ram: { name: "Memory", spec: "2 DIMMs, RGB", pos: "ur" },
  pump: { name: "AIO pump", spec: "LCD cap, RGB ring", pos: "dl" },
  cpu: { name: "Processor", spec: "under the cold plate", pos: "dl" },
  ssd: { name: "NVMe SSD", spec: "M.2 2280 boot drive", pos: "dr" },
  board: { name: "Motherboard", spec: "ATX", pos: "dr" },
  psu: { name: "Power supply", spec: "rear chamber", pos: "ur" },
  shell: { name: "Dual-chamber case", spec: "no front pillar", pos: "ur" },
};
const PART_KEYS = Object.keys(PARTS);

// Copy changes at 0, 30, 65 and 100 % of the way through.
const STAGES = [
  {
    at: 0,
    title: "Fully assembled.",
    body: "A white dual-chamber build: 360 mm AIO, a triple-fan GPU and six RGB fans behind two sheets of glass.",
  },
  {
    at: 0.3,
    title: "Glass off, GPU out.",
    body: "The panels lift away first, then the graphics card slides out of its slot.",
  },
  {
    at: 0.65,
    title: "Down to the board.",
    body: "Cooler, memory and storage come off until only the motherboard is left in the case.",
  },
  {
    at: 1,
    title: "Eleven parts. One machine.",
    body: "Every build I do starts like this: a pile of parts on a desk and an afternoon of cable management.",
  },
];

function stageFor(p: number) {
  if (p < 0.18) return 0;
  if (p < 0.5) return 1;
  if (p < 0.86) return 2;
  return 3;
}

export function BuildExplode() {
  const sectionRef = useRef<HTMLElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const labelRefs = useRef<Record<string, HTMLDivElement | null>>({});
  const pctRef = useRef<HTMLSpanElement>(null);
  const barRef = useRef<HTMLDivElement>(null);
  const [stage, setStage] = useState(0);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const section = sectionRef.current;
    const canvas = canvasRef.current;
    if (!section || !canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let labels: Labels | null = null;
    let images: (HTMLImageElement | null)[] = [];
    let progress = 0;
    let lastStage = 0;
    let disposed = false;
    // Where the frame is drawn on the canvas, in CSS pixels
    const box = { x: 0, y: 0, w: 0, h: 0 };

    function layout() {
      if (!labels || !canvas || !ctx) return;
      const vw = canvas.clientWidth;
      const vh = canvas.clientHeight;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(vw * dpr);
      canvas.height = Math.round(vh * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const iw = labels.width;
      const ih = labels.height;
      if (vw / vh >= 1.2) {
        // Wide: fit the whole frame; the render leaves the left third
        // empty for the copy
        const s = Math.min(vw / iw, vh / ih);
        box.w = iw * s;
        box.h = ih * s;
        box.x = (vw - box.w) / 2;
        box.y = (vh - box.h) / 2;
      } else {
        // Tall: fit the part of the frame the PC occupies (about 0.35 to
        // 0.97 across) to the width, below the copy
        const s = vw / (iw * 0.64);
        box.w = iw * s;
        box.h = ih * s;
        box.x = vw / 2 - box.w * 0.665;
        box.y = vh * 0.6 - box.h / 2;
      }
    }

    function nearestLoaded(i: number) {
      for (let d = 0; d < images.length; d++) {
        const a = images[i - d];
        if (a && a.complete && a.naturalWidth) return a;
        const b = images[i + d];
        if (b && b.complete && b.naturalWidth) return b;
      }
      return null;
    }

    function draw() {
      if (!labels || !canvas || !ctx) return;
      const vw = canvas.clientWidth;
      const vh = canvas.clientHeight;
      const n = labels.frames;
      const f = progress * (n - 1);
      const i = Math.round(f);

      ctx.fillStyle = "#050505";
      ctx.fillRect(0, 0, vw, vh);
      const img = nearestLoaded(i);
      if (img) ctx.drawImage(img, box.x, box.y, box.w, box.h);

      // Callouts: interpolate between the two nearest frames' anchors. On
      // narrow screens only the part currently coming off gets one.
      const narrow = vw / vh < 1.2;
      let active = "";
      if (narrow) {
        for (const key of PART_KEYS) {
          const tr = labels.parts[key]?.track;
          if (tr && tr[i][2] > 0.05) active = key;
        }
        if (progress > 0.86) active = "shell";
      }
      const i0 = Math.floor(f);
      const i1 = Math.min(n - 1, i0 + 1);
      const k = f - i0;
      for (const key of PART_KEYS) {
        const el = labelRefs.current[key];
        const track = labels.parts[key]?.track;
        if (!el || !track) continue;
        const [x0, y0, t0] = track[i0];
        const [x1, y1, t1] = track[i1];
        const nx = x0 + (x1 - x0) * k;
        const ny = y0 + (y1 - y0) * k;
        const t = t0 + (t1 - t0) * k;
        let show: number;
        if (key === "shell") show = gsap.utils.clamp(0, 1, (progress - 0.8) / 0.08);
        else if (key === "glass") show = t > 0.08 && t < 0.6 ? 1 : 0;
        else show = gsap.utils.clamp(0, 1, (t - 0.75) / 0.2);
        const px = box.x + nx * box.w;
        const py = box.y + ny * box.h;
        const inside = px > 8 && px < vw - 8 && py > 72 && py < vh - 8;
        const visible = inside && (!narrow || key === active) ? show : 0;
        el.style.opacity = String(visible);
        el.style.visibility = visible > 0 ? "visible" : "hidden";
        if (visible > 0) {
          el.style.transform = `translate3d(${px.toFixed(1)}px, ${py.toFixed(1)}px, 0)`;
          let pos = PARTS[key].pos;
          // Near the right edge every callout swaps to the left of its dot
          if (px > vw * 0.8) pos = pos[0] === "u" ? "ul" : "dl";
          // On phones there is only ever one, so it always sits up-right
          if (narrow) pos = px > vw * 0.55 ? "ul" : "ur";
          el.dataset.pos = pos;
        }
      }

      if (pctRef.current) pctRef.current.textContent = String(Math.round(progress * 100)).padStart(3, " ");
      if (barRef.current) barRef.current.style.transform = `scaleX(${progress})`;

      const s = stageFor(progress);
      if (s !== lastStage) {
        lastStage = s;
        setStage(s);
      }
    }

    function load(set: "lg" | "sm", n: number) {
      images = new Array(n).fill(null);
      const order = [0, n - 1, ...Array.from({ length: n - 2 }, (_, j) => j + 1)];
      let next = 0;
      const startOne = () => {
        if (disposed || next >= order.length) return;
        const i = order[next++];
        const img = new Image();
        img.decoding = "async";
        img.onload = () => {
          if (i === 0) setReady(true);
          draw();
          startOne();
        };
        img.onerror = startOne;
        img.src = `/build/${set}/f${String(i).padStart(3, "0")}.webp`;
        images[i] = img;
      };
      for (let c = 0; c < 6; c++) startOne();
    }

    const state = { p: 0 };
    const tween = gsap.to(state, {
      p: 1,
      ease: "none",
      scrollTrigger: {
        trigger: section,
        start: "top top",
        end: "bottom bottom",
        scrub: 0.4,
      },
      onUpdate: () => {
        progress = state.p;
        draw();
      },
    });

    const onResize = () => {
      layout();
      draw();
    };

    fetch("/build/labels.json")
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((data: Labels) => {
        if (disposed) return;
        labels = data;
        const wide = window.innerWidth * Math.min(window.devicePixelRatio || 1, 2) > 1100;
        layout();
        load(wide ? "lg" : "sm", data.frames);
        progress = state.p;
        draw();
        window.addEventListener("resize", onResize);
      })
      .catch(() => {
        /* frames not published yet: the copy still works on its own */
      });

    return () => {
      disposed = true;
      tween.scrollTrigger?.kill();
      tween.kill();
      window.removeEventListener("resize", onResize);
    };
  }, []);

  const current = STAGES[stage];

  return (
    <section
      id="build"
      ref={sectionRef}
      aria-labelledby="build-title"
      className="relative h-[400vh]"
    >
      <div className="sticky top-0 h-dvh overflow-hidden">
        <canvas
          ref={canvasRef}
          aria-hidden
          className={cn(
            "absolute inset-0 h-full w-full transition-opacity duration-700",
            ready ? "opacity-100" : "opacity-0",
          )}
        />

        {/* HUD callouts, positioned from labels.json every frame */}
        <div aria-hidden className="pointer-events-none absolute inset-0">
          {PART_KEYS.map((key) => (
            <div
              key={key}
              ref={(el) => {
                labelRefs.current[key] = el;
              }}
              data-pos="ur"
              className="group/label invisible absolute top-0 left-0 opacity-0 will-change-transform"
            >
              <span className="absolute -top-[4px] -left-[4px] size-2 rounded-full bg-primary shadow-[0_0_0_4px_rgb(91_120_255/0.2),0_0_16px_rgb(91_120_255/0.8)]" />
              <span
                className={cn(
                  "absolute top-0 left-0 h-px w-7 bg-white/40",
                  "group-data-[pos=ur]/label:origin-left group-data-[pos=ur]/label:-rotate-[35deg]",
                  "group-data-[pos=dr]/label:origin-left group-data-[pos=dr]/label:rotate-[35deg]",
                  "group-data-[pos=ul]/label:-left-7 group-data-[pos=ul]/label:origin-right group-data-[pos=ul]/label:rotate-[35deg]",
                  "group-data-[pos=dl]/label:-left-7 group-data-[pos=dl]/label:origin-right group-data-[pos=dl]/label:-rotate-[35deg]",
                )}
              />
              <div
                className={cn(
                  "absolute w-max rounded-md border border-white/10 bg-black/75 px-2.5 py-1.5 backdrop-blur-md",
                  "group-data-[pos=ur]/label:bottom-[12px] group-data-[pos=ur]/label:left-[22px]",
                  "group-data-[pos=ul]/label:right-[22px] group-data-[pos=ul]/label:bottom-[12px]",
                  "group-data-[pos=dr]/label:top-[12px] group-data-[pos=dr]/label:left-[22px]",
                  "group-data-[pos=dl]/label:top-[12px] group-data-[pos=dl]/label:right-[22px]",
                )}
              >
                <p className="text-[13px] leading-tight font-semibold tracking-tight text-foreground">
                  {PARTS[key].name}
                </p>
                <p className="mt-0.5 font-mono text-[10.5px] leading-tight text-muted-foreground">
                  {PARTS[key].spec}
                </p>
              </div>
            </div>
          ))}
        </div>

        {/* Copy: changes at 0 / 30 / 65 / 100 % */}
        <div className="pointer-events-none absolute inset-0 px-5 pt-24 sm:px-8 md:pt-0">
          <div className="mx-auto flex h-full max-w-7xl flex-col md:justify-center">
            <div className="max-w-[22rem]">
              <p className="mb-4 font-mono text-xs text-subtle">the build</p>
              <h2 id="build-title" className="sr-only">
                The build, taken apart
              </h2>
              <AnimatePresence mode="wait" initial={false}>
                <motion.div
                  key={stage}
                  initial={{ opacity: 0, y: 14 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  transition={{ duration: 0.45, ease: [0.16, 1, 0.3, 1] }}
                >
                  <p className="text-[clamp(2rem,4.2vw,3.5rem)] leading-[0.95] font-extrabold tracking-[-0.045em] text-foreground">
                    {current.title}
                  </p>
                  <p className="mt-4 text-[15px] leading-relaxed text-muted-foreground sm:text-base">
                    {current.body}
                  </p>
                </motion.div>
              </AnimatePresence>
            </div>
          </div>
        </div>

        {/* Telemetry: how far apart it is */}
        <div className="pointer-events-none absolute inset-x-0 bottom-0 px-5 pb-6 sm:px-8 sm:pb-8">
          <div className="mx-auto flex max-w-7xl items-center gap-4 font-mono text-xs text-subtle">
            <span className="whitespace-pre">
              exploded <span ref={pctRef} className="text-foreground">  0</span>%
            </span>
            <div className="relative h-px flex-1 bg-white/10">
              <div
                ref={barRef}
                className="absolute inset-0 origin-left scale-x-0 bg-primary"
              />
              {[0.3, 0.65].map((m) => (
                <span
                  key={m}
                  className="absolute -top-[3px] h-[7px] w-px bg-white/30"
                  style={{ left: `${m * 100}%` }}
                />
              ))}
            </div>
            <span>{STAGES.length - 1 === stage ? "11/11 parts" : "scroll"}</span>
          </div>
        </div>

        <ul className="sr-only">
          {PART_KEYS.map((key) => (
            <li key={key}>
              {PARTS[key].name}: {PARTS[key].spec}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
