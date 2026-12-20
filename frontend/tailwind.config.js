/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        serif: ['"Cormorant Garamond"', "Georgia", "Cambria", '"Times New Roman"', "serif"],
        sans: ['"Plus Jakarta Sans"', "Inter", "system-ui", "-apple-system", "sans-serif"],
      },
      colors: {
        royal: {
          950: "#161233",
          900: "#1E1B4B",
          800: "#2E2A6E",
          700: "#3D378F",
        },
        gold: {
          400: "#E5C158",
          500: "#C9A227",
          600: "#A6841A",
        },
        ivory: "#FAF8F4",
      },
    },
  },
  plugins: [],
};
