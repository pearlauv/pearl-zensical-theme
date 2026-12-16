"""Bundle a staged copy of the theme into regular wheels only."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

# Installed in the isolated build environment, not the development environment.
from hatchling.builders.hooks.plugin.interface import (  # pyright: ignore[reportMissingImports]
    BuildHookInterface,
)


def bundle(assets: Path, group: str, sources: list[str]) -> str:
    """Use a virtual entry point so the editable and packaged load order agree."""
    ext = Path(sources[0]).suffix
    if ext == ".css":
        entry = "".join(f'@import "./{name}";\n' for name in sources)
        options = ["--loader=css", "--external:./fonts/*"]
    elif group == "lightbox_scripts":
        # Zensical checks for the GLightbox global before loading its CDN copy.
        library, *extensions = sources
        entry = f'window.GLightbox = require("./{library}");\n'
        entry += "".join(f'require("./{name}");\n' for name in extensions)
        options = ["--format=iife"]
    else:
        entry = "".join(f'import "./{name}";\n' for name in sources)
        options = ["--format=esm"]

    data = subprocess.run(
        ["esbuild", "--bundle", "--minify", *options],
        cwd=assets,
        input=entry.encode(),
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    digest = hashlib.sha256(data).hexdigest()[:12]
    filename = Path(sources[0]).with_name(f"pearl.{digest}.min{ext}")
    (assets / filename).write_bytes(data)
    return filename.as_posix()


def bundle_theme(theme: Path) -> None:
    from jinja2 import Template

    manifest = theme / "pearl/assets.html"
    groups = Template(manifest.read_text(encoding="utf-8")).module.assets
    assets = theme / "assets/pearl"
    bundles = {key: [bundle(assets, key, sources)] for key, sources in groups.items()}
    manifest.write_text(
        "{% set assets = " + json.dumps(bundles) + " %}\n", encoding="utf-8"
    )
    originals = {name for sources in groups.values() for name in sources}
    for name in originals:
        (assets / name).unlink()


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version, build_data):
        self.stage = None
        if version != "standard":
            return

        # Never overwrite files being used by a live editable preview.
        self.stage = TemporaryDirectory()
        theme = Path(self.stage.name) / "pearl_theme"
        try:
            shutil.copytree(
                Path(self.root) / "src/pearl_theme",
                theme,
                ignore=shutil.ignore_patterns("__pycache__", "*.py[cod]"),
            )
            bundle_theme(theme)
        except Exception:
            self.stage.cleanup()
            raise
        build_data["force_include"][str(theme)] = "pearl_theme"

    def finalize(self, version, build_data, artifact_path):
        if self.stage is not None:
            self.stage.cleanup()
