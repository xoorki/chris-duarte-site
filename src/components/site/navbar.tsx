"use client";

import { useEffect, useState } from "react";
import { AnimatePresence, motion, useMotionValueEvent, useScroll } from "framer-motion";
import { Menu, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { contactHref, navLinks } from "@/lib/site";

export function Navbar() {
  const { scrollY } = useScroll();
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  // The bar is fully transparent over the hero and turns to glass once the
  // page moves, so the hero reads as one uninterrupted field at load.
  useMotionValueEvent(scrollY, "change", (y) => setScrolled(y > 12));

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <header
      className={cn(
        "fixed inset-x-0 top-0 z-50 border-b px-5 transition-[background-color,border-color,backdrop-filter] duration-300 sm:px-8",
        open
          ? "border-white/10 bg-background"
          : scrolled
          ? "border-white/10 bg-black/55 backdrop-blur-xl backdrop-saturate-150"
          : "border-transparent bg-transparent",
      )}
    >
      <nav
        aria-label="Main"
        className="mx-auto flex h-16 max-w-7xl items-center justify-between"
      >
        <a
          href="#top"
          className="text-[15px] font-bold tracking-tight text-foreground"
          onClick={() => setOpen(false)}
        >
          chris<span className="text-primary">.</span>duarte
        </a>

        <ul className="hidden items-center gap-1 md:flex">
          {navLinks.map((link) => (
            <li key={link.href}>
              <a
                href={link.href}
                className="group relative rounded-full px-3.5 py-2 text-[13.5px] font-medium text-muted-foreground transition-colors duration-200 hover:text-foreground"
              >
                <span
                  aria-hidden
                  className="absolute inset-0 scale-90 rounded-full bg-white/[0.06] opacity-0 transition-[opacity,transform] duration-200 ease-out-expo group-hover:scale-100 group-hover:opacity-100"
                />
                <span className="relative">{link.label}</span>
              </a>
            </li>
          ))}
          <li className="ml-3">
            <Button asChild size="sm">
              <a href={contactHref}>Contact</a>
            </Button>
          </li>
        </ul>

        <Button
          variant="ghost"
          size="icon"
          className="md:hidden"
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          aria-controls="mobile-menu"
          onClick={() => setOpen((v) => !v)}
        >
          {open ? <X /> : <Menu />}
        </Button>
      </nav>

      <AnimatePresence>
        {open && (
          <motion.div
            id="mobile-menu"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.25, ease: [0.16, 1, 0.3, 1] }}
            className="-mx-5 h-[calc(100dvh-4rem)] overflow-hidden border-t border-white/10 sm:-mx-8 md:hidden"
          >
            <ul className="flex flex-col px-5 pt-2 pb-6 sm:px-8">
              {[...navLinks, { href: contactHref, label: "Contact" }].map((link, i) => (
                <motion.li
                  key={link.href}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.04 * i, duration: 0.3 }}
                >
                  <a
                    href={link.href}
                    onClick={() => setOpen(false)}
                    className="flex items-center justify-between border-b border-white/[0.06] py-4 text-2xl font-semibold tracking-tighter text-foreground"
                  >
                    {link.label}
                  </a>
                </motion.li>
              ))}
            </ul>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
}
