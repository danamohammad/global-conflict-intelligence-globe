import type { Config } from "tailwindcss";

/**
 * Mirrors apps/web's config. Colours resolve through the CSS variables in
 * app/globals.css as `rgb(<channels> / <alpha-value>)`, which is what makes opacity
 * modifiers like `bg-brand/20` work — a bare var() would make Tailwind emit an invalid
 * colour and drop the opacity silently.
 */
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: "rgb(var(--bg-rgb) / <alpha-value>)",
          raised: "rgb(var(--panel-rgb) / <alpha-value>)",
          sunken: "rgb(var(--panel-2-rgb) / <alpha-value>)",
          border: "rgb(var(--line-rgb) / <alpha-value>)",
        },
        ink: {
          DEFAULT: "rgb(var(--text-rgb) / <alpha-value>)",
          muted: "rgb(var(--muted-rgb) / <alpha-value>)",
        },
        brand: {
          DEFAULT: "rgb(var(--accent-rgb) / <alpha-value>)",
        },
      },
      fontFamily: {
        sans: [
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "Helvetica Neue",
          "Arial",
          "Noto Sans Arabic",
          "sans-serif",
        ],
        mono: ["ui-monospace", "Cascadia Code", "JetBrains Mono", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
