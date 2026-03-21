/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["DM Sans", "system-ui", "sans-serif"],
        display: ["Cinzel", "serif"],
      },
      colors: {
        wow: {
          gold: "#f8b93c",
          dark: "#0c0e12",
          panel: "#14181f",
          border: "#2a3344",
        },
      },
      boxShadow: {
        glow: "0 0 40px -10px rgba(248, 185, 60, 0.25)",
      },
    },
  },
  plugins: [],
};
