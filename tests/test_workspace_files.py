import tempfile
import unittest
from pathlib import Path

from core.workspace_files import WorkspaceFiles


class WorkspaceFilesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "workspace"
        self.files = WorkspaceFiles(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_write_read_and_list_text_file(self):
        saved = self.files.write("notes/idea.md", "Hello JARVIS")
        self.assertTrue(saved["saved"])
        self.assertEqual(self.files.read("notes/idea.md")["content"], "Hello JARVIS")
        listing = self.files.list("notes")
        self.assertEqual(listing["items"][0]["name"], "idea.md")

    def test_existing_file_requires_explicit_overwrite(self):
        self.files.write("todo.txt", "first")
        with self.assertRaises(FileExistsError):
            self.files.write("todo.txt", "second")
        self.files.write("todo.txt", "second", overwrite=True)
        self.assertEqual(self.files.read("todo.txt")["content"], "second")

    def test_path_traversal_and_absolute_paths_are_rejected(self):
        for path in ("../outside.txt", "/tmp/outside.txt", "a/../../outside.txt"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.files.write(path, "blocked")

    def test_hidden_paths_and_unsupported_extensions_are_rejected(self):
        with self.assertRaises(ValueError):
            self.files.write(".secret", "blocked")
        with self.assertRaises(ValueError):
            self.files.write("payload.bin", "blocked")

    def test_symlinks_are_rejected(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("private", encoding="utf-8")
        (self.root / "link").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.files.read("link/secret.txt")

    def test_large_files_are_rejected(self):
        with self.assertRaises(ValueError):
            self.files.write("large.txt", "x" * (self.files.MAX_FILE_BYTES + 1))


if __name__ == "__main__":
    unittest.main()
