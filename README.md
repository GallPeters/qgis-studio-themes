<p align="center">
<img src="icon.png" alt="QGIS Studio Themes icon" width="96">
</p>

<p align="center">
<picture>
<source media="(prefers-color-scheme: dark)" srcset="docs/title-dark.svg">
<img src="docs/title-light.svg" alt="QGIS Studio Themes. Modern themes that bring out the full power of QGIS, with a clean, professional interface and a complete set of icons." width="640">
</picture>
</p>

---

<p align="center">
<kbd><img src="docs/screenshots/hero-project.png" alt="Studio Pro Light with Colourful Pro icons" width="820"></kbd>
</p>

**See all the icons:** every Colourful Pro icon at 16, 24 and 32 px on a
[light theme](docs/icons/all-icons-light.png) and a [dark theme](docs/icons/all-icons-dark.png).

## Install

1. **Plugins → Manage and Install Plugins**: install QGIS Studio Themes, or download it
   from the [plugin repository](https://plugins.qgis.org/plugins/qgis_studio_themes/).
2. **Settings → Options → General → UI Theme**: pick a Studio theme.
3. Restart QGIS.

Requires QGIS 4.0 or later.

## Themes

**Studio Premium Dark** and **Studio Pro Light** are the main dark and light themes; the others are alternatives.

Colours, left to right: window, fields, selection, text and accent.

| Theme | Look | Colours |
|---|---|---|
| **Studio Premium Dark** · main dark | Neutral grey, QGIS green accents | <img src="docs/themes/premium.svg" alt="Studio Premium Dark colours" height="24"> |
| **Studio Pro Light** · main light | Light grey, blue accents | <img src="docs/themes/pro.svg" alt="Studio Pro Light colours" height="24"> |
| Studio Web Dark | Navy, like qgis.org | <img src="docs/themes/web.svg" alt="Studio Web Dark colours" height="24"> |
| Studio Orange Dark | Near-black, orange accents | <img src="docs/themes/dark.svg" alt="Studio Orange Dark colours" height="24"> |
| Studio Orange Light | Warm paper, <a href="https://kartoza.com">Kartoza</a> colours | <img src="docs/themes/light_orange.svg" alt="Studio Orange Light colours" height="24"> |
| Studio QGIS Light | Light paper, <a href="https://qgis.org/styleguide/">QGIS brand</a> colours | <img src="docs/themes/qgis_light.svg" alt="Studio QGIS Light colours" height="24"> |

## Icons

- **Colourful Pro**: flat colour icons in soft tones, like professional GIS icon sets: 1 px outlines in each object's own colour and a curved flat shadow on the lower right. Databases, web services and files carry a coloured name tag (PG, WMS, PDF...). The default.
- **Monochrome**: clean line icons in the theme's colour.
- **QGIS classic**: QGIS's own icons.

Monochrome and Colourful Pro replace icons across the whole interface. Every
icon is drawn for its exact pixel size, its edges and letters on whole
pixels, so it stays sharp at every size and screen scaling.

<p>
<b>Colourful Pro</b><br>
<kbd><img src="docs/screenshots/pro-light_icons-color.png" alt="Colourful Pro icons" width="820"></kbd><br><br>

<b>Monochrome</b><br>
<kbd><img src="docs/screenshots/pro-light_icons-mono.png" alt="Monochrome icons" width="820"></kbd><br><br>

<b>QGIS classic</b><br>
<kbd><img src="docs/screenshots/pro-light_icons-classic.png" alt="QGIS classic icons" width="820"></kbd>
</p>

## Data providers

In Colourful Pro, every database and file type has the same look: its shape
(a database drum or a page) with a name tag in the type's colour, such as
PG, ORA, SAP, CSV or PDF. Web services show a globe with what they serve: a
folded map (WMS), a database drum (WFS) or a raster grid (WCS). One type
keeps one colour everywhere, and the letters stay sharp down to 16 px.

<p>
<kbd><img src="docs/screenshots/pro-light_data.png" alt="The ribbon's Data tab with provider icons" width="820"></kbd>
</p>

## Features

- **Ribbon**: every toolbar and menu command in tabs of large and small buttons,
  plugins included. Inspired by the [Ribbon Toolbar](https://github.com/eithanwes/ribbon_toolbar)
  plugin by Eithan Wes and Anita Graser.
- **Your own layout**: drag the ribbon's tabs into any order; right-click a tab
  for *Customize Ribbon* to order the groups on each tab, or to restore the default.
- **Languages**: English, French and Spanish, following QGIS.
- **Toolbar names**: a name next to each toolbar's buttons.
- **Layers panel**: a search field and a List by Data Source view.
- **Clean layout**: flat buttons and tabs, roomy panel rows, slim scrollbars
  and the bundled Inter typeface.
- **One size rule**: at QGIS's default icon size (24) the ribbon's small
  buttons, the panels, dialog page lists and toolbars use 20 px icons and the
  ribbon's large buttons 32 px (16 and 24 px on screens scaled to 125% or
  more); raise the icon size in Settings > Options >
  General and everything grows in proportion. **On a small screen (e.g. a 14"
  laptop at 100% scaling), keep it at 24.**
- **Fast**: finished icons for every common screen scaling come with the plugin,
  so they are sharp from the first start and themes switch at once.

## Contributing

Pull requests are welcome; for larger changes, open an
[issue](https://github.com/GallPeters/qgis-studio-themes/issues) first.

## License

[GNU GPL v2](LICENSE). Bundled: [Tabler Icons](https://github.com/tabler/tabler-icons)
(MIT, `icons/tabler/LICENSE`) and [Inter](https://rsms.me/inter/) (OFL 1.1, `fonts/OFL.txt`).
