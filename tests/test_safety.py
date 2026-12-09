"""Safety checks: a dry run moves nothing, apply + undo round-trips, collisions get " (2)"."""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "sortling.py"


def run(*args):
    import os
    env = dict(os.environ, XDG_CONFIG_HOME=str(Path(args[1]) / ".cfg"))
    env.pop("OPENAI_API_KEY", None)
    return subprocess.run([sys.executable, str(SCRIPT), *args, "--no-progress", "--no-face", "--no-banner"],
                          capture_output=True, text=True, env=env, check=True)


def snapshot(root: Path):
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in root.rglob("*") if p.is_file() and "_sortling" not in p.parts and ".cfg" not in p.parts}


def make_files(root: Path):
    (root / "a.zip").write_bytes(b"zip-a")
    (root / "b.mp3").write_bytes(b"mp3-b")
    (root / "setup.exe").write_bytes(b"exe")


def manifest(root: Path) -> Path:
    return sorted((root / "_sortling").glob("sortling_manifest_*.json"))[-1]


def test_dry_run_moves_nothing(tmp_path):
    make_files(tmp_path)
    before = snapshot(tmp_path)
    run("--root", str(tmp_path), "--disable-llm")
    assert snapshot(tmp_path) == before


def test_apply_then_undo_round_trips(tmp_path):
    make_files(tmp_path)
    before = snapshot(tmp_path)
    run("--root", str(tmp_path), "--disable-llm", "--apply")
    assert not (tmp_path / "a.zip").exists()
    run("--undo", str(manifest(tmp_path)))
    assert snapshot(tmp_path) == before


def test_collision_gets_suffix(tmp_path):
    (tmp_path / "a.zip").write_bytes(b"new")
    run("--root", str(tmp_path), "--disable-llm", "--apply")
    dest_dir = next(p.parent for p in tmp_path.rglob("a.zip"))
    (tmp_path / "a.zip").write_bytes(b"second")
    run("--root", str(tmp_path), "--disable-llm", "--apply")
    assert (dest_dir / "a.zip").read_bytes() == b"new"
    assert (dest_dir / "a (2).zip").read_bytes() == b"second"
