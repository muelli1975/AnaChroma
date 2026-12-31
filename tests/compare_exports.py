"""Run each version's job queue on the same SBS files and its own CIELab binary."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Event

import numpy as np
from PIL import Image


def render(root, portable, work):
    sys.path.insert(0, str(root/"src"))
    from anachroma import export, worker, inputs, matrices, resources, settings
    for module in (export, worker, inputs, matrices, resources, settings):
        assert Path(module.__file__).resolve().is_relative_to(root), module.__file__
    resources.app_dir = lambda: portable
    native = resources.find_tool("cielab")
    assert native and native.resolve().is_relative_to(portable/"tools"), native
    methods = tuple(m for m in matrices.BUILTINS if m.mode == "cielab" or "Cosima" in m.name)
    assert len(methods) >= 3
    folder = work/"source"
    # Test persistent values and legacy configuration separately from image output.
    path = work / "settings.json"
    defaults = settings.load_settings(path)
    expected = dict(last_input="", output="", recursive=False, language="de", use_program_output=True)
    assert vars(defaults) == expected
    legacy = dict(last_input="Bilder/Überblick", output="Ausgabe/Été", language="en", recursive=True)
    path.write_text(json.dumps(legacy), encoding="utf-8")
    loaded = settings.load_settings(path)
    assert vars(loaded) == dict(legacy, use_program_output=False)
    settings.save_settings(path, loaded)
    persisted = json.loads(path.read_text(encoding="utf-8"))
    assert persisted == vars(loaded) == vars(settings.load_settings(path))
    path.write_text("{", encoding="utf-8")
    assert vars(settings.load_settings(path)) == expected
    assert path.read_text(encoding="utf-8") == "{"
    result = {"settings": [expected, persisted]}
    for mode, path, size, dims in (
        ("one", folder/"lr.png", export.SizeSpec(), (96,64)),
        ("both", folder, export.SizeSpec("Benutzerdefiniert","long",72), (72,48)),
    ):
        listing = inputs.discover(path)
        files = (listing.files[listing.selected],) if path.is_file() else listing.files
        jobs = export.export_jobs(listing,files,work/"output"/mode,methods)
        assert len(jobs) == (1 if mode == "one" else 2)*len(methods)
        events = []
        batch = worker.run_jobs(jobs,size,95,Event(),events.append)
        assert batch.processed == len(jobs) and not batch.errors and not batch.cancelled, batch
        for job in jobs:
            with Image.open(job.target) as jpg:
                assert jpg.format == "JPEG" and jpg.size == dims, (jpg.size, job.target)
                result[mode+"/"+job.target.name] = (dims,hashlib.sha256(jpg.convert("RGB").tobytes()).hexdigest())
    for method in methods:
        assert result["both/lr_"+method.suffix+".jpg"] != result["both/rl_"+method.suffix+".jpg"]
    return result


if __name__ == "__main__":
    if sys.argv[1] == "--render":
        print(json.dumps(render(*[Path(x).resolve() for x in sys.argv[2:]])))
    else:
        def collect(root, portable):
            with tempfile.TemporaryDirectory() as name:
                source = Path(name)/"source"
                source.mkdir()
                y,x = np.indices((64,96))
                left = np.stack((2*x,3*y,20+x),axis=2).astype("uint8")
                right = np.stack((255-2*x,2*y,x+y),axis=2).astype("uint8")
                for file, pair in [("lr",(left,right)),("rl",(right,left))]:
                    Image.fromarray(np.concatenate(pair,axis=1)).save(source/(file+".png"))
                return json.loads(subprocess.check_output([sys.executable,"-IB",__file__,"--render",
                                                           str(root),str(portable),name],text=True))
        before, now = Path(sys.argv[1]).resolve(), Path(__file__).resolve().parents[1]
        a = collect(before,before.parent)
        b = collect(now,now)
        print("ANACHROMA_EXPORT", b)
        assert a == b, (a,b)
