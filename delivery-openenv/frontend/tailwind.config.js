/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        road: "#e5e7eb",
        obstacle: "#374151",
        agent: "#2563eb",
        destination: "#16a34a",
        trail: "#93c5fd",
        optimal: "#facc15",
      },
      boxShadow: {
        panel: "0 15px 40px rgba(15, 23, 42, 0.14)",
      },
    },
  },
  plugins: [],
};
