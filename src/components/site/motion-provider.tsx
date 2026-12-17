"use client";

import { MotionConfig } from "framer-motion";

// Honour the visitor's reduced-motion setting everywhere: Framer Motion then
// skips transform and layout animation and keeps only opacity fades.
export function MotionProvider({ children }: { children: React.ReactNode }) {
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}
