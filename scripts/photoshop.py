import sys
import json
from pathlib import Path

import win32com.client

root = Path(sys.argv[1] if len(sys.argv)>1 else 'outputs/final').resolve()
if not json.loads((root/'edges.json').read_text())['passed']:
    raise ValueError('Resolve edge warnings before assembly')
job = json.loads((root/'manifest.json').read_text())
job['out'] = root.as_posix() + '/'
script = Path('src/photoshop/assemble.jsx').read_text(encoding='utf8')
app = win32com.client.Dispatch('Photoshop.Application')
print(app.DoJavaScript('var job = '+json.dumps(job)+';\n'+script))
