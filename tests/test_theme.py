"""Exercise a wheel installed in a consumer, not the editable checkout."""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from itertools import pairwise
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "/docs/data-feed/"


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def build(directory, executable):
    subprocess.run(
        [executable, "build", "--clean", "--strict"], cwd=directory, check=True
    )
    return directory / "site"


class ThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.tmp = Path(temp.name)
        # Use the project's locked dependencies, then install only the wheel.
        env = cls.tmp / "env"
        consumer_env = {**os.environ, "UV_PROJECT_ENVIRONMENT": str(env)}
        consumer_env.pop("VIRTUAL_ENV", None)
        subprocess.run(
            [
                "uv",
                "sync",
                "--locked",
                "--no-dev",
                "--no-install-project",
                "--python",
                sys.executable,
            ],
            env=consumer_env,
            cwd=ROOT,
            check=True,
        )
        (wheel,) = (ROOT / "dist").glob("pearl_zensical_theme-*.whl")
        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--python",
                env / "bin/python",
                "--no-deps",
                wheel,
            ],
            check=True,
        )
        cls.python = env / "bin/python"
        cls.executable = env / "bin/zensical"
        example = cls.tmp / "example"
        shutil.copytree(ROOT / "example/docs", example / "docs")
        shutil.copy(ROOT / "example/zensical.toml", example)
        cls.site = cls.tmp / "web" / PREFIX.strip("/")
        cls.site.parent.mkdir(parents=True)
        build(example, cls.executable).rename(cls.site)
        handler = partial(Handler, directory=str(cls.tmp / "web"))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.addClassCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.url = f"http://127.0.0.1:{server.server_port}{PREFIX}"

        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        # Exercise classic desktop scrollbars instead of masking layout shifts.
        cls.browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH"),
            ignore_default_args=["--hide-scrollbars"],
        )
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.errors = []
        self.new_page()

    def new_page(self, width=1440, **options):
        self.page = self.browser.new_page(
            viewport={"width": width, "height": 900}, **options
        )
        self.addCleanup(self.page.close)
        self.page.set_default_timeout(5000)
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("requestfailed", lambda r: self.errors.append((r.url, r.failure)))
        self.page.on(
            "response", lambda r: self.errors.append(r.url) if r.status >= 400 else None
        )
        self.page.route(
            "**/*",
            lambda route: (
                route.continue_()
                if route.request.url.startswith(self.url)
                else route.abort()
            ),
        )

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def open_page(self, path):
        self.page.goto(self.url + path)
        self.page.evaluate("document.fonts.ready")

    def bounds(self, locator):
        box = locator.bounding_box()
        if box is None:
            self.fail(f"Not visible: {locator}")
        return box

    def test_assets_and_composer_slots(self):
        self.assertTrue((self.site / "search.json").is_file())
        self.assertNotIn("data-pagefind-body", (self.site / "404.html").read_text())
        self.open_page("guides/read/")
        page = self.page
        expect(page.locator("link[rel=canonical]")).to_have_attribute(
            "href", "https://followpearl.mit.edu/docs/data-feed/guides/read/"
        )
        expect(page.locator("[data-pagefind-body] h1")).to_contain_text(
            "Read the data feed"
        )
        expect(page.locator("[data-pearl-project]")).to_have_text(
            ["Data feed", "Data feed"]
        )
        expect(page.locator("[data-pearl-project] :is(a,button,select)")).to_have_count(
            0
        )
        for selector in (".pearl-brand", ".pearl-path"):
            region = page.locator(selector)
            expect(region.locator("span[data-pearl-docs-root]")).to_have_text("Docs")
            expect(region.get_by_role("link", name="Docs", exact=True)).to_have_count(0)
        brand = page.locator(".pearl-brand")
        marks = brand.locator(".pearl-divider")
        boxes = [
            self.bounds(item)
            for item in (
                brand.locator("[data-md-component=logo]"),
                marks.nth(0),
                brand.locator("[data-pearl-docs-root]"),
                marks.nth(1),
                brand.locator("[data-pearl-project]"),
            )
        ]
        gaps = [
            right["x"] - left["x"] - left["width"] for left, right in pairwise(boxes)
        ]
        for gap in gaps[1:]:
            self.assertAlmostEqual(gap, gaps[0], delta=0.5)
        expect(page.locator(".pearl-path a")).to_have_js_property("href", self.url)
        expect(page.locator("[data-pearl-search]")).to_have_count(1)
        families = page.evaluate(
            "Array.from(document.fonts).filter(f=>f.status==='loaded').map(f=>f.family)"
        )
        self.assertIn("Geist", families)
        self.assertIn("IBM Plex Mono", families)

    def test_optional_typst_styles(self):
        resource = subprocess.check_output(
            [
                self.python,
                "-c",
                (
                    "from importlib.resources import files; "
                    "styles = files('pearl_typst'); "
                    "print(styles.joinpath('preamble.typ').read_text()); "
                    "print(styles.joinpath('illustrated.typ').read_text()); "
                    "print(styles.joinpath('architecture.typ').read_text())"
                ),
            ],
            text=True,
        )
        self.assertIn("pearl-node", resource)
        self.assertIn("service-row", resource)
        self.assertIn("legend-key", resource)
        self.assertIn("show-icons = true", resource)
        self.assertFalse(list(self.site.rglob("*.typ")))
        self.open_page("")
        self.page.set_viewport_size({"width": 390, "height": 844})
        article = self.page.locator("[data-pagefind-body]")
        article.evaluate("""el => el.insertAdjacentHTML('beforeend',
            '<figure class="typst"><img width="1200" src="assets/pearl/mit.svg">' +
            '<figcaption>System</figcaption></figure>')""")
        image = article.locator("figure.typst img")
        expect(image).to_be_visible()
        self.assertLessEqual(self.bounds(image)["width"], self.bounds(article)["width"])

    def test_wheel_bundles(self):
        assets = self.site / "assets/pearl"
        for ext, count in [("css", 1), ("js", 2)]:
            files = list(assets.glob(f"*.{ext}"))
            self.assertEqual(len(files), count)
            for file in files:
                digest = hashlib.sha256(file.read_bytes()).hexdigest()[:12]
                self.assertEqual(file.name, f"pearl.{digest}.min.{ext}")

        lightbox = assets / "glightbox"
        self.assertIn("Biati Digital", (lightbox / "LICENSE.txt").read_text())
        for ext in ("js", "css"):
            (asset,) = lightbox.glob(f"*.{ext}")
            digest = hashlib.sha256(asset.read_bytes()).hexdigest()[:12]
            self.assertEqual(asset.name, f"pearl.{digest}.min.{ext}")
        self.open_page("guides/read/")
        styles = self.page.locator('link[rel=stylesheet][href*="assets/pearl/"]')
        scripts = self.page.locator('script[src*="assets/pearl/"]')
        expect(styles).to_have_count(1)
        expect(scripts).to_have_count(1)
        expect(scripts).to_have_attribute("data-pearl-prefetch-root", "../../")

    def test_editable_assets(self):
        project = self.tmp / "editable"
        (project / "docs").mkdir(parents=True)
        (project / "docs/index.md").write_text("# Test\n")
        (project / "zensical.toml").write_text(
            '[project]\nsite_name = "Test"\n[project.theme]\nname = "pearl"\n'
        )
        site = build(project, Path(sys.executable).with_name("zensical"))
        html = (site / "index.html").read_text()
        self.assertEqual(
            re.findall(r'assets/pearl/([^"/]+\.(?:css|js))"', html),
            [
                "reading.css",
                "footer.css",
                "theme.css",
                "figures.css",
                "theme.js",
                "figures.js",
                "prefetch.js",
            ],
        )
        self.assertFalse(list((site / "assets/pearl").glob("*.min.*")))

    def figure_site(self, mode=None, lightbox=True):
        """Match the renderer's HTML without making it a theme dependency."""
        name = f"figures-{mode}-{lightbox}"
        root = self.tmp / name
        if not root.exists():
            docs = root / "docs"
            docs.mkdir(parents=True)
            (root / "zensical.toml").write_text(
                '[project]\nsite_name = "Figures"\n[project.theme]\nname = "pearl"\n'
                + ("[project.plugins.glightbox]\n" if lightbox else "")
                + (
                    f'[project.extra.pearl]\nfigure_downloads = "{mode}"\n'
                    if mode
                    else ""
                )
            )
            (docs / "diagram.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="680">'
                '<rect width="1200" height="680" fill="#eee"/></svg>'
            )
            (docs / "diagram.pdf").write_bytes(b"%PDF-1.4")
            (docs / "index.md").write_text(
                '# Test\n\n<figure class="typst"><img src="diagram.svg" alt="Network">'
                '<figcaption>Real caption. <a href="diagram.svg" download>Download Editable SVG</a> '
                '<a href="diagram.pdf" download>Download PDF</a></figcaption></figure>\n\n'
                '<figure class="typst"><a href="diagram.pdf" download>Manual (PDF)</a></figure>\n\n'
                "![Plain Markdown](diagram.svg)\n"
            )
            (docs / "captions.md").write_text(
                '# Figures\n\n<figure class="typst"><img src="diagram.svg" alt="First">'
                "<figcaption>Network layout.</figcaption></figure>\n\n"
                '<figure class="typst"><img src="diagram.svg" alt="Download only">'
                '<div class="typst-downloads"><a href="diagram.pdf" download>'
                "Download PDF</a></div></figure>\n\n"
                '<figure><img src="diagram.svg" alt="Second">'
                "<figcaption>Signal flow.</figcaption></figure>\n"
            )
            build(root, self.executable).rename(self.site / name)
        return name + "/"

    def test_caption_numbering(self):
        for mode in ("overlay", "inline", "hidden", "no-js"):
            if mode == "no-js":
                self.new_page(java_script_enabled=False)
            self.open_page(
                self.figure_site(None if mode == "no-js" else mode) + "captions/"
            )
            caption = self.page.locator("figcaption").first
            expect(caption).to_have_css("margin-top", "12px")
            expect(caption).to_have_css("font-style", "normal")
            body_color = self.page.locator("article.md-typeset").evaluate(
                "el => getComputedStyle(el).color"
            )
            expect(caption).to_have_css("color", body_color)
            label = caption.evaluate("""el => {
                const s = getComputedStyle(el, '::before');
                return [s.fontWeight, s.fontStyle, s.whiteSpace, s.content];
            }""")
            self.assertEqual(label[:3], ["700", "normal", "pre"])
            self.assertTrue(label[3].endswith('".  "'))
            # Computed CSS returns the counter expression; the accessibility
            # tree contains the actual numbers readers encounter.
            session = self.page.context.new_cdp_session(self.page)
            nodes = session.send("Accessibility.getFullAXTree")["nodes"]
            session.detach()
            text = "".join(
                node["name"]["value"]
                for node in nodes
                if node["role"]["value"] == "StaticText"
            )
            self.assertEqual(re.findall(r"Figure (\d+)\.", text), ["1", "2"])
            figure = self.page.locator("figure").nth(1)
            if mode == "overlay":
                expect(figure.locator(".pearl-download")).to_be_attached()
            else:
                self.assertEqual(
                    figure.locator("a[download]").is_visible(), mode != "hidden"
                )

    def test_download_disclosure(self):
        self.open_page(self.figure_site())
        page = self.page
        button = page.get_by_role("button", name="Download diagram")
        fig = page.locator("figure.typst").first
        links = fig.locator("a[download]")
        expect(fig.locator("figcaption")).to_have_text("Real caption.")
        expect(button).to_have_css("opacity", "0")
        fig.locator("img").hover()
        expect(button).to_have_css("opacity", "1")
        button.click()
        expect(links).to_have_text(["Editable SVG", "PDF"])
        expect(button).to_have_attribute("aria-expanded", "true")
        page.keyboard.press("Tab")
        expect(links.first).to_be_focused()
        page.keyboard.press("Escape")
        expect(button).to_be_focused()
        expect(links.first).to_be_hidden()
        page.mouse.move(0, 0)
        expect(button).to_have_css("opacity", "1")
        page.keyboard.press("Enter")
        with page.expect_download() as download:
            links.last.click()
        self.assertEqual(download.value.path().read_bytes(), b"%PDF-1.4")
        expect(page.locator("#glightbox-body")).to_have_count(0)
        expect(links.last).to_be_hidden()
        button.click()
        page.locator("h1").click()
        expect(button).to_have_attribute("aria-expanded", "false")
        expect(page.locator(".pearl-download")).to_have_count(1)
        expect(page.locator(".pearl-expand")).to_have_count(2)

    def test_figure_modes_and_no_js(self):
        for mode in ("inline", "hidden"):
            self.open_page(self.figure_site(mode))
            link = self.page.locator("figure.typst figcaption a").first
            self.assertEqual(link.is_visible(), mode == "inline")
            expect(self.page.locator(".pearl-download")).to_have_count(0)
            expect(self.page.get_by_text("Real caption.")).to_be_visible()
            expect(self.page.get_by_text("Manual (PDF)")).to_be_visible()
            expect(self.page.locator(".pearl-expand")).to_have_count(2)
        self.open_page(self.figure_site(lightbox=False))
        expect(self.page.locator(".pearl-download")).to_have_count(1)
        expect(
            self.page.locator(".pearl-expand, script[src*='/glightbox/']")
        ).to_have_count(0)
        self.new_page(java_script_enabled=False)
        self.open_page(self.figure_site())
        expect(self.page.locator("figcaption a[download]").first).to_be_visible()
        expect(self.page.locator("a.glightbox").first).to_have_attribute(
            "href", "diagram.svg"
        )

    def test_figure_controls_reserve_space(self):
        path = self.figure_site()
        for touch in (False, True):
            self.new_page(390 if touch else 1440, has_touch=touch, is_mobile=touch)
            page = self.page
            held = []
            page.route("**/assets/pearl/pearl.*.min.js", held.append)
            page.goto(self.url + path, wait_until="commit")
            page.wait_for_function("document.querySelector('figure img')?.naturalWidth")
            page.evaluate("document.fonts.ready")
            figure = page.locator("figure.typst").first
            before = self.bounds(figure)
            image = self.bounds(figure.locator("img"))
            (script,) = held
            script.continue_()
            expect(figure.locator(".pearl-download")).to_be_attached()
            self.assertEqual(before, self.bounds(figure))
            self.assertEqual(image, self.bounds(figure.locator("img")))

    def test_shared_overlay_motion(self):
        self.open_page(self.figure_site())
        page = self.page
        page.locator('input[name="search"]').wait_for(state="attached")
        page.evaluate("""() => {
            const search = [...document.body.children].find(
                el => el.shadowRoot?.querySelector('dialog input[name="search"]')
            ).shadowRoot;
            window.motion = {search: [], viewer: []};
            for (const [key, root] of Object.entries({search, viewer: document})) {
                root.addEventListener("animationstart", event => {
                    if (event.animationName.startsWith("pearl-")) {
                        motion[key].push(event.animationName);
                    }
                });
            }
        }""")
        for preference in ("no-preference", "reduce"):
            page.emulate_media(reduced_motion=preference)
            page.evaluate("motion.search = []; motion.viewer = []")
            page.keyboard.press("/")
            search = page.locator('input[name="search"]')
            expect(search).to_be_visible()
            if preference == "no-preference":
                page.wait_for_function("motion.search.length >= 2")
            page.keyboard.press("Escape")
            expect(search).to_be_hidden()
            page.locator("figure a.glightbox").click()
            expect(page.locator(".current img")).to_be_visible()
            if preference == "no-preference":
                page.wait_for_function("motion.viewer.length >= 2")
            page.keyboard.press("Escape")
            expect(page.locator("#glightbox-body")).to_have_count(0)
            expected = (
                ["pearl-fade-in", "pearl-fade-out", "pearl-panel-in", "pearl-panel-out"]
                if preference == "no-preference"
                else []
            )
            for events in page.evaluate("Object.values(motion)"):
                self.assertCountEqual(events, expected)

    def test_offline_lightbox(self):
        self.open_page(self.figure_site())
        page = self.page
        modal = page.locator("#glightbox-body")
        link = page.locator("figure a.glightbox")
        link.focus()
        page.evaluate("window.scrollTo(0, 160)")
        menu = page.locator(".pearl-menu")
        pinned = self.bounds(menu)
        self.assertEqual(pinned["y"], 0)
        page.keyboard.press("Enter")
        close = modal.locator(".gclose")
        expect(close).to_be_focused()
        backdrop = modal.locator(".goverlay")
        expect(backdrop).to_have_css("background-color", "rgba(3, 19, 28, 0.91)")
        expect(backdrop).to_have_css("backdrop-filter", "blur(2px)")
        self.assertEqual(self.bounds(menu), pinned)
        self.assertEqual(page.evaluate("window.scrollY"), 160)
        expect(modal.locator(".current img")).to_have_attribute("alt", "Network")
        frame = modal.locator(".current .gslide-image")
        expect(frame).to_have_css("padding", "24px")
        expect(frame).to_have_css(
            "background-color",
            page.evaluate("getComputedStyle(document.body).backgroundColor"),
        )
        page.keyboard.press("Shift+Tab")
        expect(modal.get_by_role("button", name="Zoom in")).to_be_focused()
        page.keyboard.press("Enter")
        enlarged = modal.locator(".pearl-enlarged")
        expect(enlarged).to_be_visible()
        left = enlarged.evaluate("el => el.scrollLeft")
        page.keyboard.press("ArrowRight")
        self.assertGreater(enlarged.evaluate("el => el.scrollLeft"), left)
        modal.locator(".gnext").click()
        expect(modal.locator(".current img")).to_have_attribute("alt", "Plain Markdown")
        expect(enlarged).to_have_count(0)
        expect(modal.locator(".pearl-zoom")).to_have_attribute("aria-label", "Zoom in")
        page.keyboard.press("Escape")
        expect(modal).to_have_count(0)
        expect(link).to_be_focused()
        self.assertEqual(self.bounds(menu), pinned)
        self.assertEqual(page.evaluate("window.scrollY"), 160)
        page.locator(".pearl-expand").last.click()
        expect(modal).to_be_visible()
        page.mouse.click(6, 6)
        expect(modal).to_have_count(0)

    def test_touch_figure_actions_and_pan(self):
        self.new_page(390, has_touch=True, is_mobile=True)
        self.open_page(self.figure_site())
        page = self.page
        image = page.locator("figure img")
        button = page.locator(".pearl-download")
        expect(button).to_have_css("opacity", "1")
        box = self.bounds(button)
        self.assertLessEqual(box["y"] + box["height"], self.bounds(image)["y"])
        button.tap()
        expect(page.locator(".pearl-downloads")).to_be_visible()
        page.locator("h1").tap()
        image.tap()
        expect(page.locator(".current .gslide-image")).to_have_css("padding", "12px")
        page.locator(".pearl-zoom").tap()
        enlarged = page.locator(".pearl-enlarged")
        # Wait for the gallery's opening animation before swiping; otherwise
        # the starting point can hit the backdrop instead of the image.
        page.wait_for_function(
            "() => document.elementFromPoint(270, 445).matches('.pearl-enlarged img')"
        )
        start = enlarged.evaluate("el => el.scrollLeft")
        self.assertGreater(start, 0)
        session = page.context.new_cdp_session(page)
        for x in (270, 240, 205, 165):
            session.send(
                "Input.dispatchTouchEvent",
                {
                    "type": "touchStart" if x == 270 else "touchMove",
                    "touchPoints": [{"x": x, "y": 445}],
                },
            )
        # Hold the final position before lifting. Chromium interprets the
        # rapid CDP moves as a fling and suppresses the next tap otherwise.
        page.wait_for_timeout(180)
        session.send(
            "Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}
        )
        page.wait_for_function(
            "x => document.querySelector('.pearl-enlarged')?.scrollLeft > x", arg=start
        )
        page.locator(".gclose").tap()
        expect(page.locator("#glightbox-body")).to_have_count(0)

    def test_inline_link_keeps_body_typography(self):
        self.open_page("")
        paragraph = self.page.locator("[data-pagefind-body] h2 + p").first
        paragraph.evaluate("""p => p.insertAdjacentHTML(
            'beforeend', ' See <a href="instruments/">instruments</a> for details.'
        )""")
        for width, size in [(1440, "18px"), (390, "17px")]:
            self.page.set_viewport_size({"width": width, "height": 900})
            expect(paragraph).to_have_css("font-size", size)
            expect(paragraph).to_have_css("font-weight", "400")
            expect(paragraph.locator("a")).to_have_css("font-size", size)

    def test_stable_scrollbar_across_page_lengths(self):
        page = self.page
        page.set_viewport_size({"width": 1440, "height": 1640})
        page.goto(self.url)
        positions = []
        for tab, long_page in [(None, False), ("Guides", True), ("Overview", False)]:
            if tab:
                page.locator(".pearl-tabs").get_by_text(tab).click()
            page.evaluate("document.fonts.ready")
            expect(page.locator("html")).to_have_css("overflow-y", "scroll")
            self.assertEqual(
                page.evaluate("document.documentElement.scrollHeight > innerHeight"),
                long_page,
            )
            positions.append(
                (
                    page.evaluate("document.documentElement.clientWidth"),
                    self.bounds(page.locator(".md-content"))["x"],
                    self.bounds(page.locator(".md-search__button"))["x"],
                )
            )
        self.assertEqual(len(set(positions)), 1)

    def test_late_fonts_do_not_move_navigation(self):
        page = self.page
        held = []
        page.route(
            self.url + "assets/pearl/fonts/*.woff2", lambda route: held.append(route)
        )
        page.goto(self.url + "guides/read/", wait_until="domcontentloaded")
        page.wait_for_function(
            "performance.getEntriesByName('first-contentful-paint').length > 0"
        )
        self.assertTrue(held)
        expect(
            page.locator('head link[rel="preload"][as="font"][crossorigin]')
        ).to_have_count(3)
        tabs = page.locator(".pearl-tabs")
        before = self.bounds(tabs)
        for route in held:
            route.continue_()
        page.evaluate("document.fonts.ready")
        self.assertEqual(self.bounds(tabs), before)

    def test_prefetch_on_intent(self):
        page = self.page
        self.open_page("guides/read/")
        hints = page.locator('head script[type="speculationrules"]')
        expect(hints).to_have_count(0)
        page.locator(".pearl-left a").last.hover()
        expect(hints).to_have_count(1)
        page.locator(".pearl-tabs").get_by_text("Platform").focus()
        expect(hints).to_have_count(2)
        # The next card points to the same page as the chapter link.
        page.locator('.pearl-pager [rel="next"]').dispatch_event(
            "pointerdown", {"pointerType": "touch", "isPrimary": True}
        )
        self.assertEqual(
            hints.evaluate_all("nodes => nodes.map(n => JSON.parse(n.textContent))"),
            [
                {"prefetch": [{"urls": [self.url + "guides/time/"]}]},
                {"prefetch": [{"urls": [self.url + "instruments/"]}]},
            ],
        )
        expect(page).to_have_url(self.url + "guides/read/")

    def test_prefetch_fallback_and_exclusions(self):
        page = self.page
        page.add_init_script("HTMLScriptElement.supports = () => false")
        self.open_page("")
        hints = page.locator('head link[rel="prefetch"]')
        page.evaluate("""() => {
            const body = document.querySelector("[data-pagefind-body]");
            const touch = link => link.dispatchEvent(new PointerEvent("pointerdown", {
                pointerType: "touch", isPrimary: true, bubbles: true
            }));
            for (const href of ["#about", "index.html", "../elsewhere/", "/docs/data-feed-other/",
                                "https://example.org/", "mailto:lab@example.org",
                                "api/status/", "export.json", "instruments/?preview=1"]) {
                const a = body.appendChild(document.createElement("a"));
                a.href = href;
                touch(a);
            }
            const a = body.appendChild(document.createElement("a"));
            a.href = "instruments/";
            for (const key of ["download", "data-no-prefetch"]) {
                a.setAttribute(key, "");
                touch(a);
                a.removeAttribute(key);
            }
            Object.defineProperty(navigator, "connection", {value: {saveData: true}});
            touch(a);
            navigator.connection.saveData = false;
            a.dispatchEvent(new PointerEvent("pointerover", {bubbles: true}));
            a.dispatchEvent(new PointerEvent("pointerleave"));
        }""")
        # Wait for a deliberate hover, which also outlasts the cancelled timer.
        page.locator(".pearl-tabs").get_by_text("Guides").hover()
        expect(hints).to_have_count(1)
        expect(hints).to_have_attribute("href", self.url + "guides/read/")
        article = page.locator("[data-pagefind-body]")
        article.get_by_text("Onboard instruments", exact=True).dispatch_event(
            "pointerdown", {"pointerType": "touch", "isPrimary": True}
        )
        expect(hints).to_have_count(2)
        expect(hints.last).to_have_attribute("href", self.url + "instruments/")

    def test_prefetch_configuration(self):
        project = self.tmp / "prefetch"
        (project / "docs").mkdir(parents=True)
        (project / "docs/index.md").write_text("# Test\n")
        for config, enabled in [
            ('features = ["navigation.tabs", "navigation.prefetch"]', True),
            ('features = ["navigation.tabs"]', False),
            ("[project.extra.pearl]\nprefetch = false", False),
            ('features = ["navigation.instant", "navigation.prefetch"]', False),
        ]:
            with self.subTest(config=config):
                (project / "zensical.toml").write_text(
                    '[project]\nsite_name = "Test"\n[project.theme]\nname = "pearl"\n'
                    + config
                    + "\n"
                )
                site = build(project, self.executable)
                html = (site / "index.html").read_text()
                self.assertEqual("data-pearl-prefetch-root" in html, enabled)
                (script,) = re.findall(r'src="\./assets/pearl/([^"/]+\.js)"', html)
                code = (site / "assets/pearl" / script).read_text()
                self.assertEqual("speculationrules" in code, enabled)

    def test_top_level_page_has_no_chapter_list(self):
        self.open_page("")
        page = self.page
        expect(page.locator(".pearl-tabs a")).to_have_text(
            ["Overview", "Platform", "Guides", "Reference"]
        )
        expect(page.locator(".pearl-left, .pearl-index")).to_have_count(0)
        for width in (960, 1170, 1171, 1440, 1920):
            page.set_viewport_size({"width": width, "height": 900})
            article = self.bounds(page.locator(".md-content"))
            self.assertAlmostEqual(
                article["x"] + article["width"] / 2,
                page.evaluate("document.documentElement.clientWidth") / 2,
                delta=1,
            )
            expect(page.locator(".pearl-right .pearl-outline")).to_be_visible()
        page.set_viewport_size({"width": 390, "height": 844})
        page.locator(".pearl-open").click()
        expect(page.locator("#pearl-drawer .pearl-outline")).to_be_visible()
        expect(page.locator("#pearl-drawer .pearl-website")).to_be_visible()

    def test_chapters_follow_the_active_tab(self):
        self.open_page("guides/time/")
        page = self.page
        trail = page.get_by_role("navigation", name="Breadcrumb")
        expect(trail).to_have_text("Docs › Data feed › Guides")
        section = trail.get_by_role("link", name="Guides")
        tab = page.locator(".pearl-tabs").get_by_text("Guides")
        expect(section).to_have_attribute("href", tab.get_attribute("href"))
        expect(section).to_have_js_property("href", self.url + "guides/read/")
        expect(page.locator(".pearl-left .pearl-label")).to_have_text("Guides")
        expect(page.locator(".pearl-left a")).to_have_text(
            ["Read the data feed", "Check sample times"]
        )
        page.locator(".pearl-tabs").get_by_text("Platform").click()
        expect(page.locator(".pearl-left .pearl-label")).to_have_text("Platform")
        expect(page.locator(".pearl-left a")).to_have_text(["Onboard instruments"])
        page.locator(".pearl-tabs").get_by_text("Overview").click()
        expect(page.locator(".pearl-left")).to_have_count(0)

    def test_nested_section_breadcrumbs(self):
        root = self.tmp / "breadcrumbs"
        docs = root / "docs"
        (docs / "api").mkdir(parents=True)
        for name in ("index", "api/client", "api/index", "reference", "direct"):
            (docs / f"{name}.md").write_text(f"# {name}\n")
        (root / "zensical.toml").write_text("""
[project]
site_name = "Node"
nav = [
  { "Home" = "index.md" },
  { "Reference" = [
    { "Overview" = "reference.md" },
    { "API" = [{ "Client" = "api/client.md" }, { "Start" = "api/index.md" }] },
  ] },
  { "Direct" = "direct.md" },
]
[project.theme]
name = "pearl"
features = ["navigation.tabs", "navigation.path", "navigation.indexes"]
""")
        build(root, self.executable).rename(self.site / "breadcrumbs")
        self.new_page(width=390, java_script_enabled=False)
        trail = self.page.get_by_role("navigation", name="Breadcrumb")
        self.open_page("breadcrumbs/api/client/")
        expect(trail).to_have_text("Docs › Node › Reference › API")
        trail.get_by_role("link", name="API").click()
        expect(self.page).to_have_url(self.url + "breadcrumbs/api/")
        expect(trail).to_have_text("Docs › Node › Reference")
        trail.get_by_role("link", name="Reference").click()
        expect(self.page).to_have_url(self.url + "breadcrumbs/reference/")
        expect(trail).to_have_text("Docs › Node")
        self.open_page("breadcrumbs/direct/")
        expect(trail).to_have_text("Docs › Node")

    def test_desktop_navigation_and_scroll(self):
        self.open_page("")
        page = self.page
        expect(page.locator(".pearl-pager a")).to_have_count(1)
        page.locator(".pearl-tabs").get_by_text("Guides").click()
        expect(page).to_have_url(self.url + "guides/read/")
        expect(page.locator(".pearl-left [aria-current=page]")).to_have_text(
            "Read the data feed"
        )
        expect(page.locator(".pearl-pager a")).to_have_count(2)
        expect(page.locator(".md-content")).to_have_css("width", "704px")
        page.locator(".pearl-right a").nth(1).click()
        page.wait_for_function(
            "Math.abs(document.querySelector('#read-it-in-python').getBoundingClientRect().y - 80) < 2"
        )
        expect(page.locator(".pearl-menu")).to_be_in_viewport()
        expect(page.locator(".pearl-head")).not_to_be_in_viewport()
        rails = page.locator(".pearl-left nav, .pearl-right nav").all()
        self.assertEqual(len(rails), 2)
        for rail in rails:
            expect(rail).to_be_in_viewport()
            self.assertAlmostEqual(self.bounds(rail)["y"], 80, delta=1)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        expect(page.locator(".pearl-footer")).to_be_in_viewport()
        expect(page.locator(".pearl-menu")).to_be_in_viewport()
        footer_top = self.bounds(page.locator(".pearl-footer"))["y"]
        for rail in rails:
            box = self.bounds(rail)
            self.assertLessEqual(box["y"] + box["height"], footer_top)
        page.locator(".pearl-top").click()
        expect(page.locator(".pearl-head")).to_be_in_viewport()
        page.locator(".pearl-pager [rel=next]").click()
        expect(page).to_have_url(self.url + "guides/time/")

    def test_header_and_chapter_markers(self):
        self.open_page("guides/read/")
        page = self.page
        search = self.bounds(page.locator(".md-search__button"))
        self.assertEqual((search["width"], search["height"]), (496, 42))
        site_link = self.bounds(page.locator(".pearl-menu .pearl-website"))
        self.assertAlmostEqual(
            search["x"] + search["width"], site_link["x"] + site_link["width"], delta=1
        )
        expect(page.locator(".pearl-menu .pearl-website")).to_be_visible()
        expect(page.locator(".pearl-head .pearl-website")).to_have_count(0)
        expect(page.locator(".pearl-path")).to_have_text("Docs › Data feed")
        active = page.locator(".md-tabs__item--active")
        expect(active).to_have_css("border-bottom-width", "0px")
        self.assertEqual(self.bounds(active.locator("a"))["height"], 52)
        chapter = page.locator(".pearl-left [aria-current=page]")
        self.assertEqual(
            chapter.evaluate("""a => {
                const marker = getComputedStyle(a, '::before');
                return [marker.width, marker.height, marker.top];
            }"""),
            ["3px", "26px", "7px"],
        )
        expect(page.get_by_text("Public data feed")).to_have_count(0)

    def test_chapter_background_reaches_viewport_edge(self):
        self.open_page("guides/read/")
        page = self.page
        for width in (1440, 1920, 2560, 4320):
            page.set_viewport_size({"width": width, "height": 900})
            left = page.locator(".pearl-left")
            available = page.evaluate("document.documentElement.clientWidth")
            self.assertEqual(self.bounds(left)["x"], max(0, available - 1440) / 2)
            self.assertTrue(
                left.evaluate("""aside => {
                const edge = document.elementFromPoint(0, 260);
                const fill = getComputedStyle(aside, "::before").backgroundColor;
                return edge === aside && fill === getComputedStyle(aside).backgroundColor;
            }""")
            )
            self.assertEqual(self.bounds(page.locator(".md-content"))["width"], 704)
        page.set_viewport_size({"width": 390, "height": 844})
        expect(page.locator(".pearl-left")).not_to_be_visible()

    def test_footer_links_and_svg_marks(self):
        self.open_page("guides/read/")
        page = self.page
        footer = page.locator(".pearl-footer")
        self.assertEqual(
            page.locator(".pearl-brand img, .pearl-mit img").evaluate_all(
                "images => images.filter(i => i.naturalWidth).map(i => i.src.split('/').pop())"
            ),
            ["mit.svg", "mit-wordmark.svg"],
        )
        expect(footer.get_by_text("Engineering Systems Laboratory")).to_have_attribute(
            "href", "https://systems.mit.edu/"
        )
        expect(
            footer.get_by_text("Department of Aeronautics and Astronautics")
        ).to_have_attribute("href", "https://aeroastro.mit.edu/")
        self.assertEqual(
            footer.locator("address").inner_text().splitlines(),
            ["77 Massachusetts Avenue, 33-407", "Cambridge, MA 02139 USA"],
        )
        nav = footer.get_by_role("navigation", name="Explore PEARL")
        links = nav.get_by_role("link")
        expect(links).to_have_text(
            ["PEARL homepage", "News", "Publications", "Data Feed", "Partner with us"]
        )
        for link, path in zip(
            links.all(),
            ["", "field-notes/", "research/#selected-work", "live", "partners/"],
            strict=True,
        ):
            expect(link).to_have_attribute(
                "href", "https://followpearl.mit.edu/" + path
            )
            expect(link.locator("svg")).to_have_css("color", "rgb(192, 250, 105)")
        expect(footer.locator(".pearl-top svg")).to_have_css(
            "color", "rgb(255, 255, 255)"
        )
        utilities = footer.locator(".pearl-legal")
        year = page.evaluate("new Date().getFullYear()")
        expect(utilities.locator("small")).to_have_text(
            f"© 2020–{year} Massachusetts Institute of Technology"
        )
        expect(utilities.locator("a")).to_have_text(["Zensical", "Accessibility"])
        credit = utilities.locator(":scope > span")
        expect(credit).to_have_text("Built with Zensical")
        expect(credit).to_have_css("color", "rgb(167, 190, 199)")
        expect(
            utilities.get_by_role("link", name="Zensical", exact=True)
        ).to_have_attribute("href", "https://zensical.org/")
        expect(utilities.locator("svg")).to_have_count(0)

    def test_disabled_generator_credit(self):
        root = self.tmp / "no-credit"
        (root / "docs").mkdir(parents=True)
        (root / "docs/index.md").write_text("# Test\n")
        (root / "zensical.toml").write_text(
            '[project]\nsite_name = "Example"\n[project.theme]\nname = "pearl"\n'
            "[project.extra]\ngenerator = false\n"
        )
        build(root, self.executable).rename(self.site / "no-credit")
        self.new_page(java_script_enabled=False)
        self.open_page("no-credit/")
        legal = self.page.locator(".pearl-legal")
        expect(legal).not_to_contain_text("Built with")
        expect(legal.locator("a")).to_have_text(["Accessibility"])
        expect(legal.locator("small")).to_contain_text(
            "Massachusetts Institute of Technology"
        )
        for width in (390, 1440):
            self.page.set_viewport_size({"width": width, "height": 900})
            row = self.bounds(legal)
            link = self.bounds(legal.locator("a"))
            self.assertAlmostEqual(
                row["x"] + row["width"], link["x"] + link["width"], delta=1
            )

    def test_copyright_range_and_license(self):
        root = self.tmp / "licensed"
        (root / "docs").mkdir(parents=True)
        (root / "docs/index.md").write_text("# Test\n")
        license_url = "https://creativecommons.org/licenses/by/4.0/"
        (root / "zensical.toml").write_text(
            '[project]\nsite_name = "Example"\n[project.theme]\nname = "pearl"\n'
            '[project.extra.pearl]\ncopyright_holder = "Ocean & Lab"\n'
            'copyright_start_year = 2024\nlicense = "CC BY 4.0"\n'
            f'license_url = "{license_url}"\n'
        )
        build(root, self.executable).rename(self.site / "licensed")
        notice = self.page.locator(".pearl-legal small")
        for year, years in [(2024, "2024"), (2031, "2024–2031")]:
            self.page.clock.set_fixed_time(f"{year}-06-01T12:00:00Z")
            self.open_page("licensed/")
            expect(notice).to_have_text(f"© {years} Ocean & Lab · CC BY 4.0")
        link = notice.get_by_role("link", name="CC BY 4.0")
        expect(link).to_have_attribute("rel", "license")
        expect(link).to_have_attribute("href", license_url)
        link.hover()
        expect(link).to_have_css("text-decoration-color", "rgb(255, 255, 255)")

        self.new_page(width=320, java_script_enabled=False)
        self.open_page("licensed/")
        expect(self.page.locator(".pearl-legal small")).to_have_text(
            "© 2024–present Ocean & Lab · CC BY 4.0"
        )
        expect(self.page.locator("a[rel=license]")).to_be_visible()
        self.open_page("")
        expect(self.page.locator(".pearl-legal small")).to_have_text(
            "© 2020–present Massachusetts Institute of Technology"
        )

    def test_custom_copyright_and_unlinked_license(self):
        root = self.tmp / "custom-notice"
        (root / "docs").mkdir(parents=True)
        (root / "docs/index.md").write_text("# Test\n")
        (root / "zensical.toml").write_text(
            '[project]\nsite_name = "Example"\ncopyright = "© 2021 Contributors"\n'
            '[project.theme]\nname = "pearl"\n[project.extra.pearl]\n'
            'copyright_holder = "Ignored"\nlicense = "CC BY 4.0"\n'
        )
        build(root, self.executable).rename(self.site / "custom-notice")
        self.open_page("custom-notice/")
        notice = self.page.locator(".pearl-legal small")
        expect(notice).to_have_text("© 2021 Contributors · CC BY 4.0")
        expect(notice.locator("a, [data-pearl-years]")).to_have_count(0)

    def test_website_and_footer_link_hover(self):
        self.open_page("guides/read/")
        text_links = self.page.locator(
            ".pearl-menu .pearl-website, .pearl-lab a, .pearl-contact a, .pearl-legal a"
        )
        for link in text_links.all():
            expect(link).to_have_css("text-decoration-line", "none")
            link.hover()
            expect(link).to_have_css("text-decoration-line", "underline")
            color = (
                "rgb(192, 250, 105)"
                if link.locator("svg").count()
                else "rgb(255, 255, 255)"
            )
            expect(link).to_have_css("text-decoration-color", color)
            expect(link).to_have_css("text-decoration-thickness", "1px")
            expect(link).to_have_css("text-underline-offset", "3px")

    def test_arrows_on_dark_backgrounds(self):
        self.open_page("")
        page = self.page
        white, lime = "rgb(255, 255, 255)", "rgb(192, 250, 105)"
        for link in page.locator(".pearl-menu .pearl-website, .pearl-contact a").all():
            arrow = link.locator("svg")
            expect(arrow).to_have_css("color", lime)
            link.hover()
            expect(arrow).to_have_css("color", lime)
            expect(link).to_have_css("color", white)
            page.mouse.move(0, 0)
            expect(arrow).to_have_css("color", lime)
            expect(link).to_have_css("text-decoration-line", "none")
        top = page.locator(".pearl-top")
        top.hover()
        expect(top.locator("svg")).to_have_css("color", lime)
        expect(top).to_have_css("border-color", lime)
        page.mouse.move(0, 0)
        page.locator(".pearl-contact a").last.focus()
        page.keyboard.press("Tab")
        expect(top).to_be_focused()
        expect(top.locator("svg")).to_have_css("color", lime)
        page.keyboard.press("Shift+Tab")
        contact = page.locator(".pearl-contact a").last
        expect(contact.locator("svg")).to_have_css("color", lime)
        expect(contact).to_have_css("text-decoration-line", "underline")
        expect(contact).to_have_css("text-decoration-color", lime)

    def test_responsive_footer(self):
        self.open_page("guides/read/")
        page = self.page
        footer = page.locator(".pearl-footer")
        for width in (320, 390, 700, 701, 941, 1440, 1487, 1488, 1920, 4320):
            with self.subTest(width=width):
                page.set_viewport_size({"width": width, "height": 900})
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                compact = width <= 940
                inset = width >= 1488
                available = self.bounds(page.locator("body"))["width"]
                panel = self.bounds(footer)
                self.assertEqual(panel["width"], 1440 if inset else available)
                self.assertEqual(panel["x"], (available - panel["width"]) / 2)
                credit = footer.locator(".pearl-legal small")
                expect(credit).to_be_visible()
                if width <= 700:
                    self.assertGreater(panel["height"], 546)
                    self.assertLess(
                        self.bounds(credit)["y"],
                        self.bounds(footer.get_by_text("Zensical", exact=True))["y"],
                    )
                else:
                    self.assertEqual(panel["height"], 546 if compact else 338)
                address = self.bounds(footer.locator("address"))
                department = self.bounds(footer.locator(".pearl-lab a").last)
                self.assertEqual(address["y"], department["y"] + department["height"])
                self.assertEqual(address["height"], 48 if compact else 52)
                main = self.bounds(page.locator(".md-main"))
                space_above = panel["y"] - (main["y"] + main["height"])
                space_below = 900 - panel["y"] - panel["height"]
                self.assertEqual(space_above, 30 if inset else 0)
                self.assertEqual(space_below, 20 if inset else 0)
                expect(footer).to_have_css("border-radius", "12px" if inset else "0px")
                top = self.bounds(footer.locator(".pearl-top"))
                self.assertEqual(top["y"] - panel["y"], 29 if compact else 41)
                column = self.bounds(footer.locator(".pearl-contact"))
                for link in footer.locator(".pearl-contact a").all():
                    box = self.bounds(link)
                    self.assertEqual(box["width"], column["width"])
                    self.assertEqual(box["height"], 44 if compact else 36)
                end = self.bounds(footer.get_by_text("Accessibility"))
                self.assertAlmostEqual(
                    end["x"] + end["width"], top["x"] + top["width"], delta=1
                )

    def test_compact_menu_and_pagination(self):
        page = self.page
        page.set_viewport_size({"width": 390, "height": 844})
        self.open_page("guides/read/")
        available = page.evaluate("document.documentElement.clientWidth")
        self.assertEqual(
            self.bounds(page.locator(".md-content"))["width"], available - 48
        )
        prev, nxt = page.locator(".pearl-pager a").all()
        self.assertGreater(
            nxt.evaluate("a => a.offsetTop"), prev.evaluate("a => a.offsetTop")
        )
        page.locator(".pearl-open").click()
        expect(page.locator("#pearl-drawer")).to_be_visible()
        expect(page.locator(".pearl-menu .pearl-website")).not_to_be_visible()
        expect(page.locator("#pearl-drawer .pearl-website")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator("#pearl-drawer")).not_to_be_visible()
        page.locator(".pearl-open").click()
        chapters = page.locator("#pearl-drawer .pearl-index a")
        expect(chapters).to_have_text(["Read the data feed", "Check sample times"])
        chapters.last.click()
        expect(page).to_have_url(self.url + "guides/time/")
        page.locator(".pearl-tabs").get_by_text("Reference").click()
        expect(page).to_have_url(self.url + "reference/fields/")
        expect(page.locator(".pearl-pager a")).to_have_count(1)
        for width in (320, 390, 768, 960, 1280, 1920):
            page.set_viewport_size({"width": width, "height": 844})
            self.assertEqual(
                page.evaluate("document.documentElement.scrollWidth"),
                page.evaluate("document.documentElement.clientWidth"),
            )

    def test_desktop_search_offline(self):
        self.open_page("")
        self.page.keyboard.press("/")
        self.follow_search_result()

    def test_mobile_search_offline(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.open_page("")
        self.page.locator(".md-search__button").click()
        self.follow_search_result()

    def follow_search_result(self):
        search = self.page.locator('input[name="search"]')
        expect(search).to_be_visible()
        backdrop = self.page.locator('[part~="pearl-search-backdrop"]')
        expect(backdrop).to_have_css("background-color", "rgba(3, 19, 28, 0.91)")
        expect(backdrop).to_have_css("backdrop-filter", "blur(2px)")
        panel = self.page.locator('[part~="pearl-search-panel"]')
        expect(panel).to_have_css("background-color", "rgb(255, 255, 255)")
        expect(panel).to_have_css("backdrop-filter", "none")
        search.fill("submerged")
        result = self.page.locator("a:visible").filter(has_text="submerged").first
        expect(result).to_be_visible()
        result.click()
        self.page.wait_for_url(self.url + "instruments/**")
        expect(self.page.locator("h1")).to_contain_text("Onboard instruments")

    def test_heading_permalink_follows_text(self):
        self.open_page("instruments/")
        heading = self.page.get_by_role("heading", name="GPS receiver", exact=False)
        permalink = heading.locator(".headerlink")
        expect(permalink).to_have_css("opacity", "0")
        heading.hover()
        expect(permalink).to_have_css("opacity", "0.5")
        text_end = heading.evaluate("""heading => {
            const range = document.createRange();
            range.selectNode(heading.firstChild);
            return range.getBoundingClientRect().right;
        }""")
        self.assertAlmostEqual(self.bounds(permalink)["x"] - text_end, 4, delta=0.5)
        expect(permalink).to_have_css("color", "rgb(100, 118, 128)")
        expect(permalink).to_have_css("font-weight", "400")
        expect(permalink).to_have_css(
            "font-size", heading.evaluate("el => getComputedStyle(el).fontSize")
        )
        permalink.hover()
        expect(permalink).to_have_css("color", "rgb(80, 105, 117)")
        expect(permalink).to_have_css("text-decoration-line", "none")
        permalink.click()
        expect(self.page).to_have_url(self.url + "instruments/#gps-receiver")
        self.page.mouse.move(0, 0)
        expect(permalink).to_have_css("opacity", "0")

    def test_two_tone_admonitions(self):
        for path, kind, band, body in [
            ("", "note", "rgb(213, 238, 235)", "rgb(234, 246, 245)"),
            ("guides/read/", "warning", "rgb(255, 234, 194)", "rgb(255, 245, 227)"),
        ]:
            self.open_page(path)
            box = self.page.locator(f".admonition.{kind}")
            title = box.locator(".admonition-title")
            text = box.locator("p").last
            expect(box).to_have_css("border-left-width", "0px")
            expect(box).to_have_css("border-radius", "9px")
            expect(box).to_have_css("background-color", body)
            expect(title).to_have_css("background-color", band)
            for width, inset in [(1440, 20), (390, 16), (320, 16)]:
                with self.subTest(kind=kind, width=width):
                    self.page.set_viewport_size({"width": width, "height": 900})
                    frame, heading, copy = map(self.bounds, (box, title, text))
                    self.assertEqual(heading["x"], frame["x"])
                    self.assertEqual(heading["width"], frame["width"])
                    self.assertEqual(copy["x"] - frame["x"], inset)
                    self.assertEqual(copy["y"] - heading["y"] - heading["height"], 12)
                    self.assertGreaterEqual(heading["height"], 45)
                    self.assertTrue(box.evaluate("e => e.scrollWidth <= e.clientWidth"))

    def test_collapsible_admonition(self):
        self.open_page("")
        note = self.page.locator(".admonition.note")
        note.evaluate("""note => note.insertAdjacentHTML(
            'afterend', '<details class="note"><summary>Example data</summary>' +
            '<p>These readings are illustrative.</p></details>'
        )""")
        box = self.page.locator("details.note")
        title = box.locator("summary")
        for width in (1440, 390):
            self.page.set_viewport_size({"width": width, "height": 900})
            self.assertEqual(self.bounds(box), self.bounds(title))
            expect(title).to_have_css("border-radius", "9px")
            title.press("Enter")
            expect(box.locator("p")).to_be_visible()
            expect(title).to_have_css("border-bottom-left-radius", "0px")
            expect(title).to_have_css("background-color", "rgb(213, 238, 235)")
            expect(box).to_have_css("background-color", "rgb(234, 246, 245)")
            title.press("Space")
            expect(box.locator("p")).to_be_hidden()

    def test_native_copy_button(self):
        self.open_page("guides/read/")
        self.page.context.grant_permissions(["clipboard-read", "clipboard-write"])
        button = self.page.locator("button[data-md-type=copy]").first
        button.click()
        self.assertIn(
            '"value": 84', self.page.evaluate("navigator.clipboard.readText()")
        )

    def test_independent_project(self):
        other = self.tmp / "other"
        docs = other / "docs"
        docs.mkdir(parents=True)
        (other / "zensical.toml").write_text(
            '[project]\nsite_name = "Node"\n'
            'nav = [{"Home" = "index.md"}, {"Runtime" = [{"SDK" = [{"Client" = "client.md"}]}]}]\n'
            '[project.theme]\nname = "pearl"\n'
            '[project.extra.pearl]\nbrand = "DREAM"\nfeed = false\nshow_mit = false\n'
            'contact = "mailto:lab@example.org"\naddress = false\n'
        )
        (docs / "index.md").write_text("# Node\n")
        (docs / "client.md").write_text("# Client\n\n## A method\n")
        site = build(other, self.executable)
        html = (site / "client/index.html").read_text()
        self.assertIn("DREAM", html)
        (style,) = (site / "assets/pearl").glob("*.css")
        self.assertIn(f'href="../assets/pearl/{style.name}"', html)
        self.assertIn('aria-current="page">Client', html)
        self.assertIn('class="pearl-label">Runtime', html)
        self.assertIn('class="pearl-label">SDK', html)
        self.assertNotIn("mit-wordmark.svg", html)
        self.assertNotIn("Massachusetts Institute of Technology", html)
        self.assertRegex(html, r"<small>\s*Node\s*</small>")
        self.assertNotIn("assets/pearl/mit.svg", html)
        self.assertIn('href="mailto:lab@example.org"', html)
        self.assertNotIn("<address>", html)
        self.assertIn("DREAM homepage", html)
        self.assertIn("DREAM website", html)
        self.assertNotIn("Data Feed", html)
