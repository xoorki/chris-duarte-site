import type { NextConfig } from "next";

// Static export: `next build` writes plain HTML/CSS/JS to out/, which GitHub
// Pages serves on chris-duarte.com. Nothing here may need a Node server.
const nextConfig: NextConfig = {
  output: "export",
  images: { unoptimized: true },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
