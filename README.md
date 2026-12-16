# PEARL documentation theme

`pearl-zensical-theme` is a Python package that extends Zensical's modern
theme. Each project builds a complete, independently browsable site from
its own Markdown and navigation. No hub checkout, catalog, AWS credentials,
CDN or Node.js toolchain is required.

## Preview the example

Use Python 3.11+, [uv](https://docs.astral.sh/uv/) and Make. From the repository
root:

```sh
make setup
make serve
```

Open <http://localhost:8000/docs/data-feed/guides/read/>. The
[five-page example](example/zensical.toml) demonstrates the template with
illustrative telemetry, not a live feed. Use the HTTP server rather than
opening HTML from disk: the native search worker loads a local index.

On desktop, the chapter tree and heading outline stick below the section
menu and stop above the footer. Long menus scroll within the available
height. Search is at the right of the scrolling masthead. The website link
sits at the end of the section menu or, on narrow screens, inside the
drawer with the chapters and outline. Press `/` to search the
current project, or Escape to dismiss the drawer. There is no standalone
project switcher.

## Use the theme in another repository

After the first PyPI release, add the theme to the consuming docset with:

```sh
uv add --group docs pearl-zensical-theme
```

To work on the theme in a sibling checkout, run **from that project**.
Adjust the path if you named your local checkout differently:

```sh
uv add --group docs --editable ../pearl-zensical-theme
```

Use `pearl-serve` for live preview when editing the theme. It forwards
Zensical's serve options and restarts on the same port if Zensical 0.1.6
tries to bind its own listener again during a reload. A port already in use
at startup is still an error. To run two previews, give the second one a
different port, e.g. `make serve SERVE_ARGS="-a localhost:8080"`.

To test a distribution instead, run `make build` in this repository,
then in the consumer:

```sh
uv add --group docs ../pearl-zensical-theme/dist/pearl_zensical_theme-*-py3-none-any.whl
```

This records a local path for testing. Do not commit that path to a project
that needs to build independently. For shared builds, use a Git dependency
at a published tag or a wheel from an approved package index. No release is
required to preview this checkout.

Keep the project's existing `nav`, content, Markdown extensions and plugins.
Merge these settings into its `zensical.toml`:

```toml
[project]
site_name = "PEARL Project"
site_url = "https://docs.example.org/project/"

[project.theme]
name = "pearl"
```

```sh
uv run --group docs zensical build --clean --strict
uv run --group docs pearl-serve
```

Each top-level `nav` entry becomes a tab. The chapter list in the left rail
and mobile drawer shows only the active tab's subtree, including any nested
groups. A tab that links directly to a page has no chapter list. With a flat
`nav`, the article stays centered and the tabs are the only page index.

Breadcrumbs start with **Docs › project name**. Each section links to its
landing page using the same rule as the tabs, including nested sections and
`navigation.indexes`. The trail omits the current page and any section that
would link back to it.

The right rail lists the current page's headings. On compact screens the
drawer includes those headings even if there are no chapters. Previous/Next
cards still follow the project-wide page order across section boundaries.
Use relative Markdown links locally and canonical HTTPS links across projects.

### Link prefetching

The PEARL feature `navigation.prefetch` is on by default. If you already
set `[project.theme].features`, add `"navigation.prefetch"` to that list.
To turn it off without replacing the other defaults:

```toml
[project.extra.pearl]
prefetch = false
```

After 160 ms of hover or keyboard focus, or on touch down, the browser can
fetch the linked HTML before a click. This uses Speculation Rules where
supported and `rel="prefetch"` otherwise. Links still navigate normally.
Reuse depends on the browser and cache headers. No client-side router or
`navigation.instant` is needed.

Hints are limited to directory and HTML links inside the current docset.
The theme skips data-saving connections, external sites, downloads, API
paths, query strings and same-page anchors. Put `data-no-prefetch` on a
link or enclosing element to opt out. Each destination is hinted only once
per page, even when several links point to different headings.

### Branding and content

Defaults match the [PEARL design](https://www.figma.com/design/NI4KIVS60E8KRukTBxsjg6/PEARL?node-id=108-8987).
The MIT-branded footer defaults to **© 2020–present Massachusetts Institute
of Technology**, with no license displayed. The browser replaces “present”
with the current year on page load. If the start year is the current year,
it shows just that year.

Override the holder or start year independently. To add a license, set
`license` to its label and optionally set `license_url` to a link. For example:

```toml
[project.extra.pearl]
copyright_holder = "Example Lab"
copyright_start_year = 2024
license = "CC BY 4.0"
license_url = "https://creativecommons.org/licenses/by/4.0/"
```

A custom `project.copyright` replaces the entire generated notice, including
the years, without affecting the license. With `show_mit = false` and no
explicit notice or holder, the footer shows the site name instead.
Only display a license that applies to the documentation.

The “Built with Zensical” credit is shown by default. To omit it, use
Zensical's standard `generator` setting directly under `[project.extra]`:

```toml
[project.extra]
generator = false
```

Other optional overrides:

```toml
[project.extra.pearl]
brand = "PEARL"
website = "https://followpearl.mit.edu/"
show_mit = true
lab = "Engineering Systems Laboratory"
department = "Department of Aeronautics and Astronautics"
lab_url = "https://systems.mit.edu/"
department_url = "https://aeroastro.mit.edu/"
address = "77 Massachusetts Avenue, 33-407\nCambridge, MA 02139 USA"
contact = "https://followpearl.mit.edu/partners/"
publications = "https://followpearl.mit.edu/research/#selected-work"
news = "https://followpearl.mit.edu/field-notes/"
feed = "https://followpearl.mit.edu/live"
accessibility = "https://accessibility.mit.edu/"
```

In the [footer](https://www.figma.com/design/NI4KIVS60E8KRukTBxsjg6/PEARL?node-id=117-10203),
`contact` sets the **Partner with us** destination. Set any of `contact`,
`publications`, `news` or `feed` to `false` to omit that link. Use `\n` in a
double-quoted address to start a new line, or `address = false` to omit it.
`show_mit = false` hides the MIT marks; it does not change the other
affiliation settings or remove image files from the wheel.
Use `project.extra_css` for downstream
styles. The theme supplies its own fonts and feature defaults in
[mkdocs_theme.yml](src/pearl_theme/mkdocs_theme.yml). If you override
`features`, retain the features you need, particularly `content.code.copy`,
`navigation.path` and `navigation.footer`. Use the default multi-page
navigation, not instant navigation, with this theme.

### Image viewer and diagram downloads

Enable Zensical's built-in lightbox for Markdown images and Typst diagrams:

```toml
[project.plugins.glightbox]

[project.extra.pearl]
figure_downloads = "overlay"
```

Select an image or its expand icon to open the viewer. Use the zoom button
or select the image again to magnify it, then drag, scroll or use the arrow
keys to pan. Escape closes the viewer and returns focus to the image.
The theme supplies GLightbox locally, with no CDN or extra Python plugin.
Omit the plugin table to leave images unlinked.

Captioned figures are numbered in reading order, starting at 1 on each page.
Use `caption="Measurement path"` on a Typst fence or a `<figcaption>` inside
a standard `<figure>`. The bold figure label is followed by two spaces and
an upright caption in the body text color. Numbering works in print and
without JavaScript. Images with only alt text or downloads do not take a number.

The download setting works independently of the viewer:

- `overlay` (default): hover over an image or focus it with the keyboard to
  reveal the download button. On touchscreens the controls stay visible
  above the picture. Without JavaScript the links remain below the image.
- `inline`: keep the links below the figure.
- `hidden`: hide optional links while keeping the caption and any primary
  PDF link. The exported files are still public.

Choose which files to generate with `[project.extra.typst]` (for example,
`downloads = ["svg", "svg-outlined", "pdf"]`). A fence's `downloads` replaces
that list; `downloads=""` omits optional exports for just that diagram.
Ordinary Markdown images have no download menu.

### Optional Typst and CeTZ diagrams

The [Typst preamble](src/pearl_typst/preamble.typ) is a Python resource,
not part of the public site. Only docsets using diagrams need the separate
`zensical-typst-diagrams` package. Install it alongside the theme with
`uv add --group docs zensical-typst-diagrams`. Keep `docs_dir` pointing at
your Markdown sources (default: `docs/`) and add:

```toml
[project.extra.typst]
preamble = [
    "package:pearl_typst/preamble.typ",
    "package:pearl_typst/architecture.typ",
]
format = "svg-outlined"
```

The [architecture preamble](src/pearl_typst/architecture.typ) is optional.
Load it after the base preamble for editable architecture drawings. It
exposes the drawing primitives plus `diagram-title`, `legend-key`, `network`,
`participant`, `service`, `platform`, `bullets` and `service-row`. Keep component
names, connections and layout in the docset.

The default architecture drawing uses Libertinus Serif, square panels and
monochrome service connections. Insert
[`package:pearl_typst/illustrated.typ`](src/pearl_typst/illustrated.typ)
**between** the two files above for Inter, rounded panels, icons and colored
connections. You can also insert a project file that sets `label-font`,
`corner-radius`, `show-icons` and `strokes` before the helpers capture them.
The website's `[project.theme]` is independent of figure styling.

Omit `preamble` on a fence to inherit the configured list. To replace it for
one figure use `preamble="package:pearl_typst/preamble.typ,diagrams/custom.typ"`,
or use `preamble=""` for no preamble.

Run `zensical-typst-diagrams build --clean --strict` and
`zensical-typst-diagrams serve`.
The renderer provisions pinned Typst and CeTZ once per invocation, or uses
a previously prepared runtime. The theme itself never installs the compiler.

````markdown
```typst alt="Sensor sends readings to a node" caption="Measurement path" format="svg" downloads="svg-outlined,pdf"
#diagram.sheet(500, 120, {
  pearl-node(20, 28, "Sensor")
  pearl-node(308, 28, "Node", primary: true)
  diagram.wire("direct", (192, 60), (308, 60))
})
```

```typst src="docs/architecture/node.typ" format="svg" downloads="svg,svg-outlined,pdf" alt="Node architecture"
```
````

The preamble supplies `canvas`, `draw`, the `diagram` module and the `pearl`
color palette. `pearl-node` uses the renderer's editable label protocol.
Use `svg-outlined` for arbitrary Typst sources. See the renderer README for
supported options, offline installation and font handling.

## Contract for the documentation hub

The theme never fetches a catalog or guesses its mode from the hostname.
The future composer should modify **its copy** of each generated page:

| Selector | Standalone | Composed |
| --- | --- | --- |
| `span[data-pearl-docs-root]` | Plain “Docs” in the masthead and breadcrumb (when present) | Replace each with `<a href="/docs/">Docs</a>`; keep the project breadcrumb linked to its own home |
| `[data-pearl-project]` | Plain project name in the masthead and drawer | Replace both elements with catalog controls |
| `[data-pearl-search]` | Native Zensical search trigger | Replace with a single global search integration |
| `[data-pagefind-body]` | Article body, excluding rails, pager and footer | Index the marked content and add the project filter |
| `script[data-pearl-prefetch-root]` | Relative docset root when enabled | Set the attribute to `/docs/` to include sibling docsets and links inside `[data-pearl-project]` |

Leave the local archive intact. Do not index 404s. Zensical 0.1.6 also
copies package metadata to its output. The publishing job should exclude
`__init__.py`, `__pycache__`, `*.pyc` and `mkdocs_theme.yml`. The example's
`make docs` removes these files from `example/site/`.

## Development and verification

```sh
make browser   # one-time Playwright Chromium installation
make check     # Ruff, strict build, distributions and installed-wheel tests
```

On Linux CI, use `uv run --locked playwright install --with-deps chromium`
instead of `make browser` to install system dependencies too. Set
`CHROMIUM_PATH` to use an existing compatible browser. Tests install the
wheel into an isolated environment and serve it under a nested path with
external requests blocked. They also build an unrelated docset at the root.

### Package assets

`make build` (`uv build`) creates a source distribution and builds a wheel
from it under `dist/`. Editable installs, including `make serve`, use the
original CSS and JavaScript. Edit the ordered lists in
[pearl/assets.html](src/pearl_theme/pearl/assets.html) to add a source file.

The [wheel build](pearl_build.py) runs esbuild in a temporary copy, including
for `uv build --wheel` and installs from source. The Python build frontend
installs the pinned esbuild binary in its isolated build environment. No npm,
Node.js or manual bundling step is needed. Installing a wheel or building a
documentation site does not run esbuild.

Each page loads one minified PEARL stylesheet and one minified ES module.
The wheel contains two module variants so disabling prefetching also
omits its code from the download. Pages with lightbox images additionally
load a stylesheet and a classic script before Zensical initializes the
viewer. The filenames include the first 12 hex
digits of the SHA-256 digest of the final bytes. Cache those hashed files
as immutable, but not the HTML that points to them. Zensical's own assets
and downstream overrides stay separate.

The [CI workflow](.github/workflows/check.yml) checks the installed theme
and uploads the distributions and static example for review. A separate
[release workflow](.github/workflows/release.yml) can publish the package
when a release PR merges. See [CONTRIBUTING.md](CONTRIBUTING.md) for setup
and review. Neither workflow deploys the PEARL docs hub.

## Assets

The [local GLightbox files](src/pearl_theme/assets/pearl/glightbox/)
include the unmodified minified JS and CSS from
[GLightbox 3.3.1](https://www.npmjs.com/package/glightbox/v/3.3.1) and its
[MIT license](src/pearl_theme/assets/pearl/glightbox/LICENSE.txt). Keep PEARL
customizations in the adjacent `pearl.js` and `pearl.css` files.

The [bundled fonts](src/pearl_theme/assets/pearl/fonts/) are Latin WOFF2
files from Fontsource: Geist variable 5.3.1 and IBM Plex Mono 5.3.2.
Both include their SIL Open Font License notices. Lucide icons come from
Zensical's template library; the [icon notice](src/pearl_theme/assets/pearl/lucide-LICENSE.txt)
is included. The theme code is [MIT-licensed](LICENSE). The MIT logo and
three-line lockup are included with permission from the rights holder;
that permission does not extend the code license to MIT trademarks.
