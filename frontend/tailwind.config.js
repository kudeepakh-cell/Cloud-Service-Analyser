/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        aws: '#FF9900',
        azure: '#0078D4',
        gcp: '#34A853',
      },
    },
  },
  plugins: [],
}
