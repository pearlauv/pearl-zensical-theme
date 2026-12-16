"""The preview must distinguish a reload race from a real startup failure."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

from pearl_preview import main

SERVING = "Serving site on http://localhost:8080\n"
BUSY = "Error: Address already in use (os error 98)\n"


def process(output, status):
    child = MagicMock(stdout=io.StringIO(output), returncode=status)
    child.__enter__.return_value = child
    return child


class PreviewTests(unittest.TestCase):
    def test_reload_keeps_address_and_opens_browser_only_once(self):
        args = ["-f", "example/zensical.toml", "-a", "localhost:8080"]
        with (
            patch("sys.argv", ["pearl-serve", *args, "--open"]),
            patch("subprocess.Popen") as launch,
            redirect_stdout(io.StringIO()),
        ):
            launch.side_effect = [process(SERVING + BUSY, 1), process(SERVING, 0)]
            self.assertEqual(main(), 0)
            first, second = launch.call_args_list
            self.assertEqual(first.args[0][4:], [*args, "--open"])
            self.assertEqual(second.args[0][4:], args)

    def test_startup_conflict_and_unrelated_errors_are_reported_once(self):
        for output in (BUSY, SERVING + "Error: invalid configuration\n"):
            with (
                self.subTest(output=output),
                patch("subprocess.Popen", side_effect=[process(output, 1)]) as launch,
                redirect_stdout(io.StringIO()) as log,
            ):
                self.assertEqual(main(), 1)
                launch.assert_called_once()
                self.assertEqual(log.getvalue(), output)
