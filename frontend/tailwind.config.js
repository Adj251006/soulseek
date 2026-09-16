/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['Sora', 'system-ui', 'sans-serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        ink: {
          950: '#07060c',
          900: '#0b0a12',
          850: '#100e1a',
          800: '#151322',
          700: '#1d1a2e',
          600: '#272339',
          500: '#3a3452',
        },
        accent: {
          DEFAULT: '#a78bfa',
          soft: '#c4b5fd',
          deep: '#7c3aed',
        },
        mood: {
          happy: '#fbbf24',
          sad: '#60a5fa',
          angry: '#fb7185',
          romantic: '#f472b6',
          calm: '#5eead4',
          lonely: '#818cf8',
          motivation: '#fb923c',
          nostalgic: '#c084fc',
          devotional: '#facc15',
        },
      },
      boxShadow: {
        glow: '0 0 0 1px rgba(167,139,250,.18), 0 18px 60px -20px rgba(124,58,237,.55)',
        card: '0 1px 0 0 rgba(255,255,255,.04) inset, 0 20px 50px -30px rgba(0,0,0,.9)',
      },
      backgroundImage: {
        aurora: 'radial-gradient(1000px 520px at 12% -10%, rgba(124,58,237,.30), transparent 62%), radial-gradient(900px 520px at 88% 0%, rgba(236,72,153,.20), transparent 60%), radial-gradient(700px 420px at 50% 100%, rgba(45,212,191,.12), transparent 60%)',
      },
      keyframes: {
        'fade-up': { '0%': { opacity: '0', transform: 'translateY(10px)' }, '100%': { opacity: '1', transform: 'none' } },
        shimmer: { '100%': { transform: 'translateX(100%)' } },
        bar: { '0%,100%': { transform: 'scaleY(.32)' }, '50%': { transform: 'scaleY(1)' } },
        float: { '0%,100%': { transform: 'translateY(0)' }, '50%': { transform: 'translateY(-6px)' } },
      },
      animation: {
        'fade-up': 'fade-up .5s cubic-bezier(.22,1,.36,1) both',
        shimmer: 'shimmer 1.8s infinite',
        bar: 'bar 1s ease-in-out infinite',
        float: 'float 6s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}
