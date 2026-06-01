import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0b1020",
        panel: "#121a2e",
        border: "#1f2940",
        accent: "#6366f1",
        accent2: "#22d3ee",
      },
    },
  },
  plugins: [],
};
export default config;
