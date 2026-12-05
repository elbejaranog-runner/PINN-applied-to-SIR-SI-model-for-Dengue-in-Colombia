"""Empaqueta el proyecto reproducible y la fuente autónoma para Overleaf."""
from pathlib import Path
import hashlib
import json
import zipfile

root=Path(__file__).resolve().parent
output=root/'entrega'
output.mkdir(exist_ok=True)
extensions={'.py','.ps1','.md','.txt','.csv','.json','.pt','.tex','.bib','.cls','.pdf','.png','.eps'}


def article_files():
    for path in (root/'articulo').rglob('*'):
        if not path.is_file() or path.suffix not in {'.tex','.bib','.cls','.pdf','.png','.eps'}:
            continue
        if path.name.startswith('test') or path.name=='main.pdf':
            continue
        yield path


with zipfile.ZipFile(output/'Articulo_PINN_Dengue_LaTeX.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for path in article_files():
        archive.write(path,path.relative_to(root/'articulo'))

files=[root/name for name in ['README.md','requirements.txt','reproducir.ps1','compilar_articulo.py','compilar_poster.py','empaquetar.py','.gitignore']]
for folder in ['src','tests','datos','resultados','poster']:
    files.extend(p for p in (root/folder).rglob('*') if p.is_file() and p.suffix in extensions and '__pycache__' not in p.parts)
files.extend(article_files())
files.extend(output.glob('*.pdf'))
with zipfile.ZipFile(output/'PINN_Dengue_Proyecto.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for path in files:
        archive.write(path,path.relative_to(root))
manifest={}
for path in sorted(output.iterdir()):
    if path.suffix in ['.zip','.pdf']:
        if path.suffix=='.zip':
            with zipfile.ZipFile(path) as archive:
                assert archive.testzip() is None
        manifest[path.name]={'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
(output/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps(manifest,indent=2))
