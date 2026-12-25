"""Run one saved project. Outputs are local to its directory."""
import json
import sys
import time
from pathlib import Path
from processors.led_strip.run import run


def process(folder):
    state = json.loads((folder/'project.json').read_text())
    start = time.perf_counter()
    run(Path(state['source']), state.get('config','config/led_strip.yaml'),folder,state)
    (folder/'render_seconds.txt').write_text(str(round(time.perf_counter()-start,2)))


if __name__ == '__main__':
    for path in sys.argv[1:]:
        process(Path(path))
