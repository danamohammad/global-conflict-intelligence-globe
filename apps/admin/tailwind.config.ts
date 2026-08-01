import type { Config } from "tailwindcss";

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
      },
    },
  },
  plugins: [],
};

export default config;
