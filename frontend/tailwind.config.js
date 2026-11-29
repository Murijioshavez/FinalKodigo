const palette = Object.fromEntries(
  ['canvas', 'panel', 'elevated', 'ink', 'muted', 'mint', 'mint-ink', 'cyan', 'gold', 'line', 'danger']
    .map(color => [color, `rgb(var(--${color}) / <alpha-value>)`]),
)

export default {
  content: ['./index.html', './src/**/*.{vue,js}'],
  theme: {
    extend: {
      colors: palette,
    },
  },
}
