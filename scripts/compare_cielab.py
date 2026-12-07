"""Compare the native CIELab tool with archived output from the Batch 1.0 executable."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "cielab_reference.json"


def main():
    work = ROOT / "build" / "cielab-comparison"
    work.mkdir(parents=True, exist_ok=True)
    executable = "cielab.exe" if sys.platform == "win32" else "cielab"
    current = ROOT / "tools" / "cielab" / executable
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    results = []
    for name, case in fixture["cases"].items():
        paths = {}
        for role, record in case.items():
            png = base64.b64decode(record["png_base64"], validate=True)
            if hashlib.sha256(png).hexdigest() != record["sha256"]:
                raise RuntimeError(f"Corrupt CIELab fixture: {name}/{role}")
            paths[role] = work / f"{name}-{role}.png"
            paths[role].write_bytes(png)
        target = work / f"{name}-new.png"
        subprocess.run(
            [str(current), str(paths["left"]), str(paths["right"]), "-o", str(target)],
            check=True, timeout=180,
        )
        with Image.open(paths["reference"]) as reference, Image.open(target) as actual:
            if reference.size != actual.size:
                raise RuntimeError(f"CIELab output size changed: {name}")
            difference = np.abs(
                np.asarray(reference.convert("RGB"), dtype=np.int16)
                - np.asarray(actual.convert("RGB"), dtype=np.int16)
            )
        results.append({
            "case": name,
            "pixels": difference.shape[0] * difference.shape[1],
            "max_channel_difference": int(difference.max()),
            "mean_channel_difference": float(difference.mean()),
            "changed_pixels": int(np.any(difference, axis=2).sum()),
        })
    report = {
        "reference": fixture["reference"],
        "reference_archive_sha256": fixture["reference_archive_sha256"],
        "capture_run": fixture["capture_run"],
        "results": results,
    }
    (work / "comparison.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if any(result["max_channel_difference"] > 2 for result in results):
        raise RuntimeError("CIELab differs by more than 2/255 from the recorded Batch 1.0 output.")


if __name__ == "__main__":
    main()
