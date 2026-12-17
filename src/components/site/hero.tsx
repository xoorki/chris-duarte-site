"use client";

import { motion, type Variants } from "framer-motion";
import { ArrowDown } from "lucide-react";

import { Button } from "@/components/ui/button";

const EASE = [0.16, 1, 0.3, 1] as const;

// Each headline line rises out of its own clipping mask, one after another.
const line: Variants = {
  hidden: { y: "105%" },
  show: (i: number) => ({
    y: "0%",
    transition: { duration: 1.1, ease: EASE, delay: 0.15 + i * 0.12 },
  }),
};

const fadeUp: Variants = {
  hidden: { opacity: 0, y: 16 },
  show: (delay: number) => ({
    opacity: 1,
    y: 0,
    transition: { duration: 0.9, ease: EASE, delay },
  }),
};

const readouts = [
  { label: "building PCs", value: "10+ years" },
  { label: "studying", value: "Computer Science" },
  { label: "currently", value: "Building a homelab" },
];

export function Hero() {
  return (
    <section
      id="top"
      className="relative flex min-h-dvh flex-col justify-end overflow-hidden px-5 pt-28 sm:px-8"
    >
      <div className="mx-auto w-full max-w-7xl">
        <motion.p
          variants={fadeUp}
          initial="hidden"
          animate="show"
          custom={0.05}
          className="mb-6 font-mono text-[13px] text-muted-foreground"
        >
          Computer Science student, PC builder
        </motion.p>

        <h1 className="text-[clamp(4.25rem,15vw,13.5rem)] leading-[0.84] font-extrabold tracking-[-0.06em] text-foreground">
          {["Chris", "Duarte"].map((word, i) => (
            <span key={word} className="block overflow-hidden pb-[0.06em]">
              <motion.span
                className="block"
                variants={line}
                initial="hidden"
                animate="show"
                custom={i}
              >
                {word}
              </motion.span>
            </span>
          ))}
        </h1>

        <div className="mt-10 flex flex-col gap-8 sm:mt-12 md:flex-row md:items-end md:justify-between">
          <motion.p
            variants={fadeUp}
            initial="hidden"
            animate="show"
            custom={0.55}
            className="max-w-[34ch] text-lg leading-relaxed text-muted-foreground sm:text-xl"
          >
            I build PCs, run a homelab, and write code to see what breaks.
            Scroll down and I&rsquo;ll take one apart.
          </motion.p>

          <motion.div
            variants={fadeUp}
            initial="hidden"
            animate="show"
            custom={0.68}
            className="flex flex-wrap gap-3"
          >
            <Button asChild size="lg">
              <a href="#build">See the build</a>
            </Button>
            <Button asChild size="lg" variant="outline">
              <a href="#projects">View projects</a>
            </Button>
          </motion.div>
        </div>

        <motion.dl
          variants={fadeUp}
          initial="hidden"
          animate="show"
          custom={0.85}
          className="mt-16 grid grid-cols-1 border-t border-white/10 sm:mt-20 sm:grid-cols-[1fr_1fr_1fr_auto]"
        >
          {readouts.map((r) => (
            <div
              key={r.label}
              className="flex items-baseline justify-between gap-4 border-b border-white/[0.06] py-4 sm:block sm:border-b-0 sm:py-6"
            >
              <dt className="font-mono text-xs text-subtle">{r.label}</dt>
              <dd className="text-[15px] font-medium text-foreground sm:mt-1.5">{r.value}</dd>
            </div>
          ))}
          <div className="hidden items-center justify-end gap-2 py-6 font-mono text-xs text-subtle sm:flex">
            scroll
            <motion.span
              aria-hidden
              animate={{ y: [0, 4, 0] }}
              transition={{ duration: 1.8, repeat: Infinity, ease: "easeInOut" }}
            >
              <ArrowDown className="size-3.5" />
            </motion.span>
          </div>
        </motion.dl>
      </div>
    </section>
  );
}
