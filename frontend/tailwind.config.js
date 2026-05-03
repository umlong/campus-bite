/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cream: {
          50: '#fdfbf9',
          100: '#f9f7f4',
          200: '#efe9e3',
        },
        taupe: {
          600: '#9a8b7a',
          700: '#7d6f61',
          800: '#635750',
        },
        warmgray: {
          300: '#d4ccc1',
          400: '#c5bbb2',
          500: '#a89f96',
          600: '#8b8279',
        },
        warmblack: '#5a5350',
      },
      boxShadow: {
        'card': '0 1px 3px rgba(90, 83, 80, 0.08), 0 1px 2px rgba(90, 83, 80, 0.04)',
        'card-hover': '0 4px 12px rgba(90, 83, 80, 0.12), 0 2px 4px rgba(90, 83, 80, 0.08)',
        'card-active': '0 6px 16px rgba(90, 83, 80, 0.16), 0 3px 6px rgba(90, 83, 80, 0.1)',
      },
    },
  },
  plugins: [],
}
