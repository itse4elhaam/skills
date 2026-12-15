# Mermaid v11 hand-drawn (Excalidraw) styling

Use this configuration whenever an HTML page renders a Mermaid diagram (explicit `$show-me` inline renders, local HTML files, or pre-rendered SVGs for Postplan).

## Inline T3 Code and local HTML

Load the UMD build of Mermaid v11 in `<head>` so it initializes synchronously before `html_preview` captures a snapshot (async ESM `import` can race with snapshot capture).

```html
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Architects+Daughter&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;600&display=swap" rel="stylesheet" />
<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>
```

Keep the container block-level so `<svg width="100%">` never collapses to zero width (avoid `display: flex` on `.mermaid`):

```css
.mermaid {
  text-align: center;
  overflow-x: auto;
}
.mermaid svg {
  max-width: 100%;
  height: auto;
}
```

Initialize Mermaid with `look: 'handDrawn'` and a warm paper (light) or soft charcoal (dark) palette:

```html
<script>
  const isDark =
    document.documentElement.dataset.theme === 'dark' ||
    (!document.documentElement.dataset.theme &&
      window.matchMedia('(prefers-color-scheme: dark)').matches);

  mermaid.initialize({
    startOnLoad: true,
    look: 'handDrawn',
    handDrawnSeed: 42,
    theme: 'base',
    themeVariables: isDark
      ? {
          background: '#1A1A1F',
          primaryColor: '#2A221E',
          primaryTextColor: '#F3F2EE',
          primaryBorderColor: '#FB923C',
          lineColor: '#B3B3BC',
          secondaryColor: '#222229',
          tertiaryColor: '#25263A',
          fontFamily: '"Architects Daughter", "Virgil", "Segoe Print", cursive, sans-serif',
          fontSize: '14px'
        }
      : {
          background: '#FAF9F5',
          primaryColor: '#FFF3ED',
          primaryTextColor: '#17171B',
          primaryBorderColor: '#C2410C',
          lineColor: '#4B4E57',
          secondaryColor: '#F2EFE8',
          tertiaryColor: '#EEF2FF',
          fontFamily: '"Architects Daughter", "Virgil", "Segoe Print", cursive, sans-serif',
          fontSize: '14px'
        }
  });
</script>
```

## Postplan pages

Postplan blocks external `<script src>` tags. When a Postplan page needs a Mermaid diagram, pre-render the Mermaid v11 `handDrawn` diagram to an inline `<svg>` locally and embed that `<svg>` directly in the HTML, or draw the diagram as clean inline SVG.

## Chat Markdown Mermaid

Native chat Markdown ` ```mermaid ` blocks are rendered by the host app (such as T3 Code), not by skill files. Skills control the diagram type (`stateDiagram-v2` by default) and the HTML-rendered Mermaid styling above; changing the chat Markdown renderer's visual theme requires a host app change.
