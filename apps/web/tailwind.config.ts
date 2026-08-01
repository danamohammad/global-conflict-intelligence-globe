import type { Config } from "tailwindcss";

/**
 * Palette is driven entirely by the CSS variables in app/globals.css, which mirror the
 * tokens used by dana-edu.pp.ua. Defining colours here as `var(--…)` rather than as
 * literals is what lets both properties switch to light mode from one media query and
 * stay identical — a hard-coded hex in this file would silently break that parity.
 *
 * Status colours are intentionally paired with a text label everywhere they are used.
 * Colour is never the only signal — see components/StatusBadge.tsx.
 */
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // rgb(<channels> / <alpha-value>) is what makes `bg-brand/20` work; a bare
        // var() would make Tailwind emit an invalid colour and drop the opacity.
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
          dim: "rgb(var(--accent-dim-rgb) / <alpha-value>)",
        },
        status: {
          confirmed: "#4fc27a",
          probable: "#78b4e6",
          developing: "#f0be5a",
          unconfirmed: "#9aa3b2",
          disputed: "#eb823c",
          retracted: "#d84a4a",
        },
      },
      borderRadius: {
        DEFAULT: "10px",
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
      maxWidth: {
        wrap: "1120px",
      },
    },
  },
  plugins: [],
};

export default config;
