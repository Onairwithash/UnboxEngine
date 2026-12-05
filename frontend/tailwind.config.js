/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      },
      colors: {
        ink: {
          50: '#f7f7f8',
          100: '#eeeef1',
          200: '#d9d9e0',
          300: '#b7b8c4',
          400: '#8e8fa1',
          500: '#6f7085',
          600: '#585a6d',
          700: '#484959',
          800: '#2e2f3a',
          900: '#1b1c23',
        },
        accent: {
          50: '#eef4ff',
          100: '#dbe6fe',
          400: '#6e93f7',
          500: '#4a6cf0',
          600: '#3550d9',
          700: '#2b40b0',
        },
      },
      boxShadow: {
        soft: '0 1px 2px rgba(20,20,40,0.04), 0 8px 24px -8px rgba(20,20,40,0.10)',
        lift: '0 2px 4px rgba(20,20,40,0.05), 0 18px 40px -12px rgba(20,20,40,0.18)',
      },
    },
  },
  plugins: [],
};
