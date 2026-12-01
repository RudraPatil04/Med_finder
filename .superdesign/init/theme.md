# Theme

## Part 1 — token summary
- Fonts: Inter (body), Poppins (headings)
- bg #f8fafc, soft bg #eef7f6, text #1f2937, muted #64748b, card #fff, border #dfe7ee
- primary teal #0f766e, primary-2 #14b8a6, secondary blue #2563eb, amber #b45309, rose #be123c, emerald #047857
- radius 24px; shadows: soft 0 8px 30px -8px rgba(31,41,55,.14), glow 0 20px 60px -20px rgba(15,118,110,.42)
- Glassmorphism (.glass: rgba(255,255,255,.68) + blur 18px), teal→blue gradient buttons and gradient headline words

## Part 2 — :root block (static/css/style.css)
```css
:root {
    --font-sans: "Inter", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    --font-display: "Poppins", var(--font-sans);
    --bg: #f8fafc;
    --bg-soft: #eef7f6;
    --text: #1f2937;
    --muted: #64748b;
    --card: #ffffff;
    --border: #dfe7ee;
    --primary: #0f766e;
    --primary-2: #14b8a6;
    --secondary: #2563eb;
    --amber: #b45309;
    --rose: #be123c;
    --emerald: #047857;
    --shadow-soft: 0 8px 30px -8px rgba(31, 41, 55, 0.14);
    --shadow-glow: 0 20px 60px -20px rgba(15, 118, 110, 0.42);
    --radius: 24px;
}

```
