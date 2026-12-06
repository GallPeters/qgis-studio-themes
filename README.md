# QGIS Studio Themes

Six modern UI themes for QGIS 4: a clean stylesheet, a complete icon set,
the Inter typeface and an optional ribbon.

<p align="center">
<kbd><img src="docs/screenshots/hero-project.png" alt="Studio Pro Light with a Natural Earth project" width="820"></kbd>
</p>

## Install

1. **Plugins → Manage and Install Plugins**: install QGIS Studio Themes, or download it
   from the [plugin repository](https://plugins.qgis.org/plugins/qgis_studio_themes/).
2. **Settings → Options → General → UI Theme**: pick a Studio theme.
3. Restart QGIS.

Requires QGIS 4.0 or later.

## Themes

<table>
<tr>
<td width="50%" valign="top">
<b>Studio Pro Light</b><br>Light grey, blue accents<br><br>
<kbd><img src="docs/screenshots/pro-light.png" alt="Studio Pro Light" width="400"></kbd>
</td>
<td width="50%" valign="top">
<b>Studio Premium Dark</b><br>Neutral grey, QGIS green accents<br><br>
<kbd><img src="docs/screenshots/premium-dark.png" alt="Studio Premium Dark" width="400"></kbd>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<b>Studio Web Dark</b><br>Navy, like qgis.org<br><br>
<kbd><img src="docs/screenshots/web-dark.png" alt="Studio Web Dark" width="400"></kbd>
</td>
<td width="50%" valign="top">
<b>Studio Orange Dark</b><br>Near-black, orange accents<br><br>
<kbd><img src="docs/screenshots/orange-dark.png" alt="Studio Orange Dark" width="400"></kbd>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<b>Studio Orange Light</b><br>Warm paper, <a href="https://kartoza.com">Kartoza</a> colours<br><br>
<kbd><img src="docs/screenshots/orange-light.png" alt="Studio Orange Light" width="400"></kbd>
</td>
<td width="50%" valign="top">
<b>Studio QGIS Light</b><br>Light paper, <a href="https://qgis.org/styleguide/">QGIS brand</a> colours<br><br>
<kbd><img src="docs/screenshots/qgis-light.png" alt="Studio QGIS Light" width="400"></kbd>
</td>
</tr>
</table>

## Icons

- **Monochrome**: clean line icons in the theme's colour.
- **Colourful Pro**: flat colour icons in soft tones, like professional GIS icon sets: 1 px outlines in each object's own colour and a curved flat shadow on the lower right. Databases, web services and files carry a coloured name tag (PG, WMS, PDF...). The default.
- **QGIS classic**: QGIS's own icons.

Monochrome and Colourful Pro replace icons across the whole interface. Every
icon is drawn for its exact pixel size, its edges and letters on whole
pixels, so it stays sharp at every size and screen scaling.

<p>
<b>Monochrome</b><br>
<kbd><img src="docs/screenshots/premium-dark_icons-mono.png" alt="Monochrome icons" width="820"></kbd><br><br>

<b>Colourful Pro</b><br>
<kbd><img src="docs/screenshots/premium-dark_icons-color.png" alt="Colourful Pro icons" width="820"></kbd><br><br>

<b>QGIS classic</b><br>
<kbd><img src="docs/screenshots/premium-dark_icons-classic.png" alt="QGIS classic icons" width="820"></kbd>
</p>

### All Colourful Pro icons

Every Colourful Pro icon at 16, 24 and 32 px, magnified 2x so each pixel
shows: [light theme](docs/icons/all-icons-light.png),
[dark theme](docs/icons/all-icons-dark.png).

<p>
<a href="docs/icons/all-icons-light.png"><img src="docs/icons/all-icons-light.png" alt="All Colourful Pro icons at 16, 24 and 32 px, light theme" width="820"></a><br><br>
<a href="docs/icons/all-icons-dark.png"><img src="docs/icons/all-icons-dark.png" alt="All Colourful Pro icons at 16, 24 and 32 px, dark theme" width="820"></a>
</p>

### Data providers

In Colourful Pro, every database, web service and file type has the same
look: its shape (a database, a globe or a page) with a name tag in the
type's colour, such as PG, ORA, HANA, WMS, WFS, CSV or PDF. One type keeps
one colour everywhere, and the letters stay sharp down to 16 px.

<p>
<kbd><img src="docs/screenshots/premium-dark_data.png" alt="The ribbon's Data tab with provider icons" width="820"></kbd>
</p>

## Features

- **Ribbon**: every toolbar and menu command in tabs of large and small buttons,
  plugins included. Inspired by the [Ribbon Toolbar](https://github.com/eithanwes/ribbon_toolbar)
  plugin by Eithan Wes and Anita Graser.
- **Toolbar names**: a name next to each toolbar's buttons.
- **Layers panel**: a search field and a List by Data Source view.
- **Clean layout**: flat buttons and tabs, roomy panel rows, slim scrollbars
  and the bundled Inter typeface.
- **One size rule**: at QGIS's default icon size (24) the ribbon's small
  buttons, the panels, dialog page lists and toolbars use 20 px icons and the
  ribbon's large buttons 32 px; raise the icon size in Settings > Options >
  General and everything grows in proportion. **On a small screen (e.g. a 14"
  laptop at 100% scaling), keep it at 24.**
- **Fast**: icons are drawn once and shared by every theme.

## Contributing

Pull requests are welcome; for larger changes, open an
[issue](https://github.com/GallPeters/qgis-studio-themes/issues) first.

## License

[GNU GPL v2](LICENSE). Bundled: [Tabler Icons](https://github.com/tabler/tabler-icons)
(MIT, `icons/tabler/LICENSE`) and [Inter](https://rsms.me/inter/) (OFL 1.1, `fonts/OFL.txt`).
