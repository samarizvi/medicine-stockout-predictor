import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./frontend/src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        forest: "#174B3B",
        coral: "#FF765E",
        paper: "#F8F8F5",
        ink: "#17332B",
      },
      boxShadow: {
        soft: "0 16px 40px rgba(23, 75, 59, 0.08)",
      },
    },
  },
  plugins: [],
} satisfies Config;
