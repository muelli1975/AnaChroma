"""Separate focus changes from concurrent drawing elsewhere in desktop captures."""
from pathlib import Path
import numpy as np
from PIL import Image


def delta(a,b):
    return np.max(np.abs(a-b),axis=2)>28


def describe(mask):
    rows, cols = np.where(mask)
    return [len(rows), [int(cols.min()),int(rows.min()),int(cols.max()),int(rows.max())] if len(rows) else []]


def load(folder, name):
    with Image.open(folder/(name+".png")) as image:
        return np.asarray(image.convert("RGB"),dtype=np.int16)


entries = ("first-control","second-control","previous-control")
cases = sorted(path.parent for path in Path("frames").rglob("first-control.png"))
assert cases
reference = {}
for case in cases:
    a,b,c = [load(case,k) for k in entries]
    moved = delta(a,b)
    focus = moved & ~delta(a,c) & delta(b,c)
    print("CHANGES",case.name,"forward",describe(moved),"reverse",describe(delta(b,c)),
          "focus",describe(focus),"residual",describe(delta(a,c)))
    for name,frame in zip(entries,(a,b,c)):
        base = reference.setdefault(name,frame)
        if base.shape == frame.shape:
            print("REFERENCE",case.name,name,describe(delta(base,frame)))
        else:
            print("SIZE",case.name,name,frame.shape)
        for region in (frame[:,:420],frame[:,420:]):
            print("AREA",case.name,name,region.shape,int(region.mean()),
                  int(region.std()),int((region.max(axis=2)<16).sum()))
