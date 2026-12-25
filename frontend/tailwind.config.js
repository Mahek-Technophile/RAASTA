/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Manrope Variable", "Manrope", "system-ui", "sans-serif"],
        display: ["Fraunces Variable", "Fraunces", "Georgia", "serif"],
      },
      colors: {
        ink: {
          950: "#0A1A2B",
          900: "#0E2238",
          800: "#16324C",
          700: "#234866",
          600: "#3C607D",
          500: "#5D7D96",
          400: "#8AA3B7",
          300: "#B7C8D5",
          200: "#D7E1E9",
          100: "#EAF0F4",
          50: "#F5F8FA",
        },
        teal: {
          700: "#0B5E57",
          600: "#0E766E",
          500: "#12968B",
          400: "#2FB5A6",
          300: "#75D1C4",
          200: "#B5E6DE",
          100: "#DDF4F0",
          50: "#F0FAF8",
        },
        saffron: {
          700: "#A64B0A",
          600: "#C65D10",
          500: "#E07A1F",
          400: "#F09A45",
          300: "#F6BC7C",
          200: "#FADBB7",
          100: "#FDF0DF",
        },
        sand: {
          50: "#FCFAF5",
          100: "#F8F3E8",
          200: "#EFE6D4",
          300: "#E2D5BC",
        },
        rose: {
          600: "#B4233A",
          500: "#D33A50",
          100: "#FBE6E9",
          50: "#FDF3F4",
        },
      },
      boxShadow: {
        card: "0 1px 2px rgba(10,26,43,0.04), 0 10px 30px -12px rgba(10,26,43,0.14)",
        lift: "0 2px 4px rgba(10,26,43,0.05), 0 24px 48px -18px rgba(10,26,43,0.22)",
        insetline: "inset 0 1px 0 rgba(255,255,255,0.65)",
      },
      borderRadius: {
        "4xl": "2rem",
      },
      keyframes: {
        "pulse-ring": {
          "0%": { transform: "scale(0.92)", opacity: "0.65" },
          "70%": { transform: "scale(1.28)", opacity: "0" },
          "100%": { transform: "scale(1.28)", opacity: "0" },
        },
        "soft-float": {
          "0%, 100%": { transform: "translateY(0)" },
          "50%": { transform: "translateY(-6px)" },
        },
        "bar-dance": {
          "0%, 100%": { transform: "scaleY(0.28)" },
          "50%": { transform: "scaleY(1)" },
        },
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(10px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
      },
      animation: {
        "pulse-ring": "pulse-ring 2.4s cubic-bezier(0.22, 0.61, 0.36, 1) infinite",
        "soft-float": "soft-float 5s ease-in-out infinite",
        "bar-dance": "bar-dance 1.05s ease-in-out infinite",
        "fade-up": "fade-up 0.45s ease-out both",
        shimmer: "shimmer 2s linear infinite",
      },
    },
  },
  plugins: [],
};
