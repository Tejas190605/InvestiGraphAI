import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./features/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-sans)", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
      },
      colors: {
        canvas: "#07090e",
        surface: "#0d1117",
        panel: "#131922",
        elevated: "#1a2230",
        accent: {
          DEFAULT: "#3dd3b2",
          indigo: "#6366f1",
        },
        borderSubtle: "rgba(255, 255, 255, 0.07)",
        borderMedium: "rgba(255, 255, 255, 0.12)",
      },
    },
  },
  plugins: [],
};

export default config;
