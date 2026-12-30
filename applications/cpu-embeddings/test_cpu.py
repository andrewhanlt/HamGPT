"""Hardware-free regression tests. No Windows/Ollama or Docker actions."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"LOCALAPPDATA": tmp, "APPDATA": tmp}):
    spec = importlib.util.spec_from_file_location("cpu_embed", Path(__file__).with_name("HamGPT_CPU.py"))
    cpu = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cpu)

class CPU(unittest.TestCase):
    def test_memory_patch(self):
        source = b"def get(host, emb, text):\n    return post(host+'embed',dict(model=emb,input=text,keep_alive=0))\n"
        result = cpu.patch(source)
        self.assertIn(b"http://host.docker.internal:11435/api/embed", result)
        self.assertIn(b"keep_alive=-1", result)
        with self.assertRaises(RuntimeError):
            cpu.patch(result)

    def test_repo_memory_patch(self):
        original = (Path(__file__).resolve().parents[1] / "server.py").read_bytes()
        self.assertIn(b"http://host.docker.internal:11435/api/embed", cpu.patch(original))

    def test_verify_cpu_only(self):
        with patch.object(cpu, "api", side_effect=[{"embeddings": [[0]*768]}, {"models":[{"name":cpu.model,"size_vram":0}]}]):
            cpu.verify()
        with patch.object(cpu, "api", side_effect=[{"embeddings": [[0]*768]}, {"models":[{"name":cpu.model,"size_vram":1}]}]):
            with self.assertRaises(RuntimeError):
                cpu.verify()

    def test_stale_pid_refused(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cpu,"state",Path(tmp)), patch.object(cpu,"owned_listener",return_value=False), patch.object(cpu,"verify") as verify:
            (Path(tmp)/"pid").write_text("1234")
            with self.assertRaises(RuntimeError):
                cpu.verify_existing()
            verify.assert_not_called()

if __name__=="__main__":
    unittest.main()
