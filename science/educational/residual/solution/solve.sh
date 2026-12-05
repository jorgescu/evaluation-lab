#!/bin/sh
set -eu
python3 - <<'PY' >/app/mass.json
import json
d = [max(x-y,0) for x,y in zip([38,24,6,32],[11,40,30,19])]
print(json.dumps([x/sum(d) for x in d]))
PY
