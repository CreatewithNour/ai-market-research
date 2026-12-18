"""Offline release acceptance test using the same entry point as the guide."""

import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

from market_research.reporting import verify
from market_research.skills import NAMES


def test_garment_bag_demo(tmp_path):
    script = Path("examples/garment_bag.py").resolve()
    subprocess.run([sys.executable, str(script)], cwd=tmp_path, check=True)
    folder = next(tmp_path.glob("private/*/garment-bag"))
    report = json.loads((folder / "run-summary.json").read_text())
    assert len(report["worklists"]) == 12 and set(report["worklists"]) == set(NAMES)
    assert report["queries"] and report["costs"]["requests"] == 0
    assert report["quality_status"] == "limited" and report["synthetic"]
    bank = json.loads((folder / "customers.json").read_text())
    assert bank["duplicate_fraction"] > 0
    assert any("PRIVATE_CANARY" in r["text"] for r in bank["bank"])
    assert all(
        r["saturation"]["decision"] == "continue or review gaps" for r in bank["strata"]
    )
    archive = folder / "research-package.zip"
    assert verify(archive)["package_id"] == report["package_id"]
    with ZipFile(archive) as z:
        assert all(b"PRIVATE_CANARY" not in z.read(name) for name in z.namelist())
        p = json.loads(z.read("research-package.v1.json"))
        assert len(p["sections"]) == 45
        assert p["coverage"]["community"] == 1
        assert len(p["evidence"]) == 11 and len(p["findings"]) == 24
        assert (
            z.read("research-brief.md") == (folder / "research-brief.md").read_bytes()
        )
        dispute, links = next(iter(p["contradictions"].items()))
        assert "48 cm" in p["findings"][dispute]["assessment"]
        assert any("52 cm" in p["findings"][i]["assessment"] for i in links)
        for finding in p["findings"].values():
            if "strap" in finding["assessment"]:
                assert p["evidence"][finding["evidence_id"]]["relation"] == "direct"
                assert finding["section"] == 12
