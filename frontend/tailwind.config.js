/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: '#0875E8',
          sky: '#079CEB',
          deep: '#073B91',
          navy: '#071B3A',
          mist: '#EAF5FF',
          bg: '#F7FAFF',
          ink: '#172B4D',
          muted: '#718096',
        },
      },
      fontFamily: {
        sans: ['var(--font-sans)'],
      },
      boxShadow: {
        soft: '0 1px 2px rgba(7,27,58,.04), 0 12px 32px -12px rgba(8,117,232,.18)',
        lift: '0 2px 4px rgba(7,27,58,.05), 0 24px 48px -16px rgba(7,59,145,.28)',
      },
      backgroundImage: {
        'brand-gradient': 'linear-gradient(135deg,#073B91 0%,#0875E8 55%,#079CEB 100%)',
        'navy-gradient': 'linear-gradient(160deg,#071B3A 0%,#073B91 120%)',
      },
    },
  },
  plugins: [],
};
