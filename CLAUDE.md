@AGENTS.md

# chris-duarte.com

Personal site for Chris Duarte: a CS student who builds PCs and runs a
homelab. The centerpiece is a scroll-driven, exploded-view 3D gaming PC.

## Stack

- Next.js 16 (App Router) + TypeScript, **static export** (`output: "export"`).
  `npm run build` writes plain files to `out/`, served by GitHub Pages on the
  custom domain in `public/CNAME`. Nothing may need a Node server: no route
  handlers that read requests, no server actions, no `next/image` default
  loader, no rewrites/redirects/headers, no Cache Components.
- Tailwind CSS v4 (tokens live in `src/app/globals.css`, no tailwind.config).
- shadcn/ui, installed by hand (the CLI's registry host is blocked in the
  build sandbox). Components are copied from the official repo into
  `src/components/ui/` and retuned to the tokens below.
- Scroll: GSAP + ScrollTrigger, smoothed with Lenis. UI motion: Framer
  Motion. Icons: lucide-react.
- 3D: the PC is modelled, lit and rendered in headless Blender Cycles
  (`blender/build_pc.py`, runs under the `bpy` Python package). It renders
  72 transparent frames of the explode plus `labels.json` (each part's 2D
  anchor per frame). `blender/encode_frames.py` flattens them onto the page
  colour as WebP (`lg` 1600px, `sm` 960px) into `public/build/`. The
  `#build` section scrubs those frames on a canvas and positions the HUD
  callouts from `labels.json`. No WebGL at runtime.
- Re-render after any model or camera change:
  `python build_pc.py --out renders/full --frames 72 --width 1600 --height 900 --samples 32`
  (about 45 min on 4 cores), then
  `python encode_frames.py renders/full ../public/build` from `blender/`.
  `--only 999` writes just `labels.json`, in seconds.

## Colour tokens

Dark only. One accent, used for actions and for things that glow (the PC's
RGB lighting is the same blue). Never add a second accent or a gradient wash.

| Token | Value | Use |
| --- | --- | --- |
| `background` | `#050505` | Page (obsidian) |
| `surface` | `#0c0c0e` | Raised panels, bento cells |
| `surface-2` | `#141417` | Hover/pressed panels |
| `foreground` | `#f5f5f7` | Primary text |
| `muted-foreground` | `#8b8b94` | Body copy, secondary text |
| `subtle` | `#55555c` | Mono labels, tertiary text |
| `border` | `white / 10%` | 1px hairlines and glass edges |
| `border-strong` | `white / 20%` | Hover edges |
| `primary` | `#5b78ff` | Volt blue: buttons, focus rings, RGB |
| `primary-foreground` | `#050505` | Text on primary |

Glass = `bg-black/55 backdrop-blur-xl border-white/10`. Use it only on things
that float over content (navbar, HUD callouts), not on static cards.

## Typography

- **Plus Jakarta Sans** (`font-sans`) for everything people read.
- **JetBrains Mono** (`font-mono`) only for technical data: specs, telemetry
  readouts, HUD labels, part numbers. Never for headings or body copy.
- Headlines: weight 800, `tracking-[-0.06em]` at display sizes and
  `tracking-tighter` below, `leading-[0.84]`–`leading-none`.
- Mono labels are lowercase or sentence case, never tracked-out all caps.
- Body copy: `text-muted-foreground`, max ~60ch per line (`max-w-[34ch]`
  to `max-w-prose`), `leading-relaxed`.
- Sentence case everywhere, including buttons and nav.

## Layout and motion

- Content column: `mx-auto max-w-7xl`, with `px-5 sm:px-8` on the outer
  element (header/section), never inside the max-width wrapper, so every
  section's left edge lines up with the navbar logo.
- Left-aligned. Lots of empty space; let the 3D carry the visual weight.
- Easing: `[0.16, 1, 0.3, 1]` (`ease-out-expo` in CSS).
- One orchestrated moment per view: the hero line reveal on load, the explode
  on scroll. No fade-up-on-every-section, no hover lift on every card.
- `MotionProvider` sets Framer's `reducedMotion="user"`. Anything driven by
  GSAP or Lenis must check `prefers-reduced-motion` itself.
- Interactive states: visible focus ring (primary), `active:scale-[0.97]`
  on buttons.

## Folder structure

```
src/
  app/              layout.tsx (fonts, metadata), page.tsx, globals.css (tokens)
  components/
    ui/             shadcn/ui primitives (button, ...)
    site/           page sections: navbar, hero, build-explode, ...
  lib/              utils.ts (cn), site.ts (nav links, shared content)
public/             CNAME, favicon, robots.txt, sitemap.xml, build/ (frames)
blender/            build_pc.py renders the PC, encode_frames.py ships it
legacy/             the previous static site, kept for porting its pages
                    (homelab dashboard, privacy/terms/refund/cookies)
scripts/            push-status.sh: homelab pushes status.json to the
                    status-data branch; the homelab page reads it
```

## Roadmap

1. Setup, design system, navbar, hero. **(done)**
2. `#build`: sticky 400vh scroll track, Cycles-rendered PC that explodes
   on scroll with HUD callouts. **(done)**
3. Bento specs grid with spotlight borders, about/projects/contact, footer,
   port legacy pages, GitHub Pages deploy workflow, mobile QA.
