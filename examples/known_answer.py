#!/usr/bin/env python3
"""A first job with a known answer: the area under sin(x) from 0 to pi is exactly 2.

    fleet sweep first --vary n=10,100,1000 -- python3 examples/known_answer.py {n}

It shows the three things that every job of a sweep should do: take its case from the command line,
write its result into $FLEET_OUT, and end with an error when the result is doubtful.
"""
import json
import math
import os
from pathlib import Path
import sys

n = int(sys.argv[1])
step = math.pi / n
area = step * sum(math.sin((k + 0.5) * step) for k in range(n))
error = abs(area - 2)
Path(os.environ.get("FLEET_OUT", "."), "area.json").write_text(json.dumps({"n": n, "area": area, "error": error}) + "\n")
print(f"n = {n}: area {area:.9f}, off by {error:.1e}")
if error > 1.0 / n ** 2:                 # what this method may be off by; more means that something is broken
    sys.exit("The result is not within the error of the method.")
