import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch, Mock

from collect.pipeline import main as collect_pipeline

ROOT = Path(__file__).resolve().parents[1]


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OrchestrationTests(unittest.TestCase):
    def test_collection_failure_does_not_load(self):
        with patch("collect.pipeline.collect_main", return_value=1), patch("collect.pipeline.load_run") as load:
            self.assertEqual(collect_pipeline(), 1)
            load.assert_not_called()

    def test_freshness_failure_prevents_build(self):
        module = script("transform_pipeline")
        with patch.object(module.subprocess, "run", return_value=Mock(returncode=1)) as run:
            self.assertEqual(module.main(), 1)
            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.args[0][-2:], ["source", "freshness"])

    def test_build_context_excludes_private_and_generated_files(self):
        files = script("build_images").build_files(ROOT)
        paths = {path.relative_to(ROOT).as_posix() for path in files}
        self.assertIn("config/settings.yaml", paths)
        self.assertIn("collect/pipeline.py", paths)
        self.assertFalse(any(path.startswith(("data/", ".venv/", ".git/", "terraform/.terraform/")) for path in paths))
        self.assertFalse(any("/target/" in path or "/logs/" in path or path.endswith(".tfstate") for path in paths))
        self.assertNotIn(".env", paths)
        self.assertNotIn(".env.example", paths)
