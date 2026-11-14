"""Bounded, disposable preview segments. Export never reads this cache."""
from dataclasses import asdict
from pathlib import Path
import hashlib
import json
import os
import shutil
import tempfile


class PreviewCache:
    def __init__(self, root, limit=1024**3):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.limit = limit
        self.hits = 0

    def key(self, clip, width, height, fps, engine):
        source = Path(clip.path).resolve()
        stat = source.stat()
        data = [2, asdict(clip), str(source), stat.st_size, stat.st_mtime_ns, width, height, fps, engine]
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()

    def restore(self, key, target):
        source = self.root / f'{key}.mp4'
        if source.is_file() and not source.is_symlink():
            shutil.copyfile(source, target)
            os.utime(source, None)
            self.hits += 1
            return True
        return False

    def store(self, key, source):
        size = Path(source).stat().st_size
        if size > self.limit:
            return
        self.prune(self.limit-size)
        fd, temporary = tempfile.mkstemp(dir=self.root, suffix='.tmp')
        os.close(fd)
        try:
            shutil.copyfile(source, temporary)
            os.replace(temporary, self.root / f'{key}.mp4')
        finally:
            Path(temporary).unlink(missing_ok=True)

    def prune(self, budget):
        files = sorted((p for p in self.root.glob('*.mp4') if not p.is_symlink()), key=lambda p: p.stat().st_mtime_ns)
        total = sum(p.stat().st_size for p in files)
        for path in files:
            if total <= budget:
                break
            size = path.stat().st_size
            path.unlink()
            total -= size

    def clear(self):
        self.prune(0)
