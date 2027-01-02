import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from SyncHamGPT import sync

class SyncTests(unittest.TestCase):
    def test_public_docs_only_and_conflict_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            vault=root/"vault"
            (vault/"Engineering").mkdir(parents=True)
            state=root/"state"
            files={"README.md":b"First","docs/Guide.md":b"Guide",
                   "benchmarks/test.csv":b"x,y\n1,2","app.py":b"# synthetic",
                   "config.env":b"placeholder"}
            def fake_git(repo,*args):
                op=args[0]
                if op=="init":
                    (repo/"HEAD").touch()
                    return b""
                if op=="fetch":return b""
                if op=="rev-parse":return b"synthetic-revision\n"
                if op=="ls-tree":
                    return b"".join(("100644 blob "+str(i)+"\t"+n+"\0").encode() for i,n in enumerate(files))
                if op=="cat-file":return list(files.values())[int(args[-1])]
                raise AssertionError(args)
            with patch("SyncHamGPT.git",side_effect=fake_git):
                sync(vault,state)
                base=vault/"Engineering"/"GitHub"/"HamGPT"
                self.assertEqual((base/"README.md").read_text(),"First")
                self.assertTrue((base/"benchmarks/test.csv.md").is_file())
                self.assertFalse((base/"app.py").exists())
                self.assertFalse((base/"config.env").exists())
                (base/"README.md").write_text("Local edit")
                files["README.md"]=b"Second"
                files["docs/Guide.md"]=b"Revised"
                sync(vault,state)
                self.assertEqual((base/"README.md").read_text(),"Local edit")
                self.assertEqual((base/"docs/Guide.md").read_text(),"Revised")

if __name__=="__main__":
    unittest.main()
