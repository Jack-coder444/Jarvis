"""Safe text-file workspace for JARVIS; all paths are confined to ./workspace."""
from __future__ import annotations

from pathlib import Path, PurePosixPath


class WorkspaceFiles:
    MAX_FILE_BYTES = 1_000_000
    MAX_ITEMS = 250
    TEXT_SUFFIXES = {
        ".txt", ".md", ".json", ".csv", ".py", ".html", ".css", ".js",
        ".yaml", ".yml", ".toml", ".xml", ".log",
    }

    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or Path(__file__).resolve().parents[1] / "workspace").resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, relative: str, *, allow_root: bool = False) -> Path:
        if not isinstance(relative, str) or len(relative) > 500:
            raise ValueError("Invalid workspace path.")
        candidate = PurePosixPath(relative)
        if candidate.is_absolute() or any(part in {"..", "."} for part in candidate.parts):
            raise ValueError("Absolute paths and traversal are not allowed.")
        if any(part.startswith(".") for part in candidate.parts if part):
            raise ValueError("Hidden files and directories are not accessible.")
        if not candidate.parts:
            if allow_root:
                return self.root
            raise ValueError("A file path is required.")
        current = self.root
        for part in candidate.parts:
            current = current / part
            if current.is_symlink():
                raise ValueError("Symbolic links are not accessible.")
        resolved = current.resolve()
        if resolved != self.root and self.root not in resolved.parents:
            raise ValueError("Path escapes the workspace.")
        return resolved

    def list(self, directory: str = "") -> dict:
        target = self._safe_path(directory, allow_root=True)
        if not target.exists() or not target.is_dir():
            raise ValueError("Directory not found.")
        items = []
        for child in sorted(target.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower())):
            if child.name.startswith(".") or child.is_symlink():
                continue
            if child.is_dir():
                kind = "directory"
            elif child.is_file() and child.suffix.lower() in self.TEXT_SUFFIXES:
                kind = "file"
            else:
                continue
            items.append({"name": child.name, "path": child.relative_to(self.root).as_posix(),
                          "type": kind, "size": child.stat().st_size if kind == "file" else None})
            if len(items) >= self.MAX_ITEMS:
                break
        return {"path": directory, "items": items}

    def read(self, relative: str) -> dict:
        target = self._safe_path(relative)
        if not target.is_file() or target.suffix.lower() not in self.TEXT_SUFFIXES:
            raise ValueError("Only workspace text files can be opened.")
        if target.stat().st_size > self.MAX_FILE_BYTES:
            raise ValueError("File exceeds the 1 MB workspace limit.")
        try:
            content = target.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("File is not valid UTF-8 text.") from exc
        return {"path": relative, "content": content, "size": target.stat().st_size}

    def write(self, relative: str, content: str, *, overwrite: bool = False) -> dict:
        if not isinstance(content, str) or len(content.encode("utf-8")) > self.MAX_FILE_BYTES:
            raise ValueError("Workspace files are limited to 1 MB of UTF-8 text.")
        target = self._safe_path(relative)
        if target.suffix.lower() not in self.TEXT_SUFFIXES:
            raise ValueError("This file type is not allowed in the workspace.")
        if target.exists() and not overwrite:
            raise FileExistsError("File already exists; enable overwrite to replace it.")
        target.parent.mkdir(parents=True, exist_ok=True)
        # Re-check after directory creation to avoid writing through a symlink.
        target = self._safe_path(relative)
        target.write_text(content, encoding="utf-8")
        return {"saved": True, "path": relative, "size": target.stat().st_size}


workspace_files = WorkspaceFiles()
