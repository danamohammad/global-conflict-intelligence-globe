import type { Config } from "tailwindcss";

/**
 * Status colours are intentionally paired with a text label everywhere they
 * are used. Colour is never the only signal - see components/StatusBadge.tsx.
 */
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        surface: {
          DEFAULT: "#0b0f16",
          raised: "#141a24",
          border: "#232c3a",
        },
        ink: {
          DEFAULT: "#e6ebf2",
          muted: "#8e9bb0",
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
      fontFamily: {
        sans: ["ui-sans-serif", "system-ui", "Segoe UI", "Roboto", "Helvetica Neue", "Arial", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
