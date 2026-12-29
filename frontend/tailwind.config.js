/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: { ink: { DEFAULT: "#000000", card: "#090909", line: "#1B1B1B" } },
      fontFamily: { sans: ['"Geist Variable"', "ui-sans-serif", "system-ui", "sans-serif"] },
      boxShadow: { glow: "0 0 60px -12px rgba(255,255,255,0.18)", soft: "0 24px 60px -30px rgba(0,0,0,0.9)" },
    },
  },
  plugins: [],
};
