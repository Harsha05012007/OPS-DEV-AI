import getpass
import os
from pathlib import Path
import re
import tempfile
import subprocess
import sys
root=Path(__file__).resolve().parent
path=root/'.env'
if path.exists() and any(line.partition('=')[2].strip() for line in path.read_text().splitlines()):
    if input('Replace the existing OpsDNA .env file with new keys? Type REPLACE: ')!='REPLACE':
        sys.exit('Unchanged.')
values=[]
for name in ('HINDSIGHT_API_KEY','OPENAI_API_KEY'):
    optional=name=='OPENAI_API_KEY'
    key=getpass.getpass(name+(' (optional, press Return to skip): ' if optional else ' (hidden): ')).strip()
    if optional and not key:
        break
    if not re.fullmatch('[a-zA-Z0-9_.-]{12,300}',key):
        sys.exit('Missing or unexpected key format. Nothing saved.')
    values.append(name+'='+key)
with tempfile.NamedTemporaryFile('w',dir=root,prefix='.env.',delete=False) as f:
    f.write('\n'.join(values)+'\n')
os.replace(f.name,path)
print('Saved locally. The optional live test stores synthetic data and may use credits.')
if input('Run one live test? Type TEST to proceed: ')=='TEST':
    mode='--verify-live' if len(values)==2 else '--verify-hindsight'
    subprocess.run([sys.executable,str(root/'app.py'),mode],check=False)
    input('Press Return to close.')
