S=build; cd "$(dirname "$0")/.."
V=${1:-q}; shift; W="${@:-emile jeanne mathieu}"
for w in $W; do .venv/bin/python src/test_face.py $w $V $S/$w.png 2>&1 | grep -vE "INFO|WARN|^Fra|Saved|OBJ" | tail -8; done; .venv/bin/python - $W <<'P'
import sys
from PIL import Image
S='build'; n=sys.argv[1:]; W=Image.new('RGB',(700*len(n),700))
for i,x in enumerate(n): W.paste(Image.open(f'{S}/{x}.png').convert('RGB').resize((700,700)),(i*700,0))
W.save(S+'/faces.png')
P
