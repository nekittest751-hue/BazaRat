import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        neon: "#7c5cff",
        cyan: "#22d3ee",
        void: "#05060a",
      },
      backdropBlur: { xs: "2px" },
      boxShadow: {
        glass: "0 8px 32px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.08)",
        neon: "0 0 24px rgba(124,92,255,.45)",
      },
      fontFamily: { mono: ["JetBrains Mono", "Consolas", "monospace"] },
    },
  },
  plugins: [],
} satisfies Config;
