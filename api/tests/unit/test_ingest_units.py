import hashlib
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.ingest.manifest import Manifest, load_manifest
from app.ingest.sources import LocalSourceStore, build_source_store
from app.rag.embedder import StubEmbedder

pytestmark = pytest.mark.unit
ROOT_MANIFEST = Path("/data/sources.toml")
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _copy_sources_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "copy_sources", "/scripts/copy_sources.py"
    )
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_manifest_excludes_compliance_report_and_medford_rules() -> None:
    files = {source.file for source in load_manifest(ROOT_MANIFEST).sources}
    assert "IECC:MA Stretch Code Compliance Report.pdf" not in files
    assert "ZONING BOA RULES REGS Amended.pdf" not in files
    assert "BostonMARedevelopmentAuthorityEXPORT20261008.csv" in files


def test_manifest_pins_every_real_source() -> None:
    sources = load_manifest(ROOT_MANIFEST).sources
    assert {source.corpus for source in sources} == {
        "ibc-2021",
        "irc-2021",
        "ma-225cmr22",
        "boston-zoning",
    }
    assert all(source.sha256 for source in sources)


def test_manifest_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        Manifest.model_validate({"sources": [{"corpus": "ibc-2021", "extra": 1}]})


async def test_local_store_refuses_paths_outside_root(tmp_path: Path) -> None:
    (tmp_path / "a.pdf").write_bytes(b"data")
    store = LocalSourceStore(tmp_path)
    assert await store.read("a.pdf") == b"data"
    with pytest.raises(ValueError, match="outside"):
        await store.read("../etc/passwd")


def test_build_source_store_defaults_to_local(tmp_path: Path) -> None:
    store = build_source_store(Settings(), tmp_path)
    assert isinstance(store, LocalSourceStore)


def test_copy_sources_rejects_hash_mismatch(tmp_path: Path) -> None:
    module = _copy_sources_module()
    good = tmp_path / "good.pdf"
    good.write_bytes(b"good")
    (tmp_path / "bad.pdf").write_bytes(b"bad")
    manifest = tmp_path / "sources.toml"
    manifest.write_text(
        f'[[sources]]\nfile = "good.pdf"\nsha256 = "{hashlib.sha256(b"good").hexdigest()}"\n'
        '[[sources]]\nfile = "bad.pdf"\nsha256 = "' + "0" * 64 + '"\n'
        '[[sources]]\nfile = "missing.pdf"\nsha256 = "' + "0" * 64 + '"\n'
    )
    target = tmp_path / "out"
    problems = module.copy_sources(tmp_path, manifest, target)
    assert (target / "good.pdf").read_bytes() == b"good"
    assert problems[0].startswith("sha256 mismatch: bad.pdf")
    assert problems[1].startswith("missing:")


async def test_stub_embedder_is_normalized_and_similar_for_shared_words() -> None:
    embedder = StubEmbedder()
    a, b, c = await embedder.embed_passages(
        ["ceiling height", "ceiling height rooms", "fire doors"]
    )

    def dot(x: list[float], y: list[float]) -> float:
        return sum(i * j for i, j in zip(x, y, strict=True))

    assert dot(a, a) == pytest.approx(1.0)
    assert dot(a, b) > dot(a, c)
    assert await embedder.embed_query("") == embedder.embed("")
