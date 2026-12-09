import type { Config } from 'tailwindcss'

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          50: '#eef4fa',
          100: '#d7e5f2',
          200: '#b0cbe4',
          300: '#7ea9d0',
          400: '#4a84b8',
          500: '#2c6a9f',
          600: '#1f5484',
          700: '#173f63',
          800: '#0f2a44',
          900: '#0a1f33',
          950: '#061524',
        },
        teal: {
          500: '#0d9488',
          600: '#0f766e',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
    },
  },
  plugins: [],
} satisfies Config
