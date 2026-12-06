// Build-time Tailwind config for index.html (was the in-page Play CDN config).
// deploy.yml compiles assets/site.css from this on every deploy, so phones
// download a small ready stylesheet instead of the ~400 KB Tailwind compiler
// and building the CSS in the browser. Local build:
//   npx tailwindcss@3.4.17 -c tailwind.config.js -i assets/tailwind.input.css -o assets/site.css --minify
module.exports = {
  // generate_pages.py holds the cart widget markup used on every /s/ product page.
  content: ['./index.html', './assets/cart.js', './scripts/generate_pages.py', './admin.html'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Manrope"', 'sans-serif'],
        serif: ['"Archivo"', 'sans-serif'],
        // `mono` is aliased to Manrope: font-mono drives the tracked eyebrow
        // labels, and removing it would fall back to a real monospace font.
        mono: ['"Manrope"', 'sans-serif'],
      },
      colors: {
        brand: { maroon: '#131313', gold: '#FFF200', goldBright: '#FFF200', dark: '#000000', light: '#F6F3EA' },
      },
      boxShadow: { sleek: 'none', glow: 'none' },
    },
  },
};
