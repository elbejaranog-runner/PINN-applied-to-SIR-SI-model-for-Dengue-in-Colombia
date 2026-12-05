"""Compila el póster de 90 x 120 cm y empaqueta su fuente editable."""
from pathlib import Path
import shutil
import subprocess
import zipfile
from pypdf import PdfReader

root=Path(__file__).resolve().parent
for _ in range(2):
    result=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','poster_ia.tex'],
                          cwd=root/'poster',capture_output=True,text=True,errors='replace')
    if result.returncode:
        raise RuntimeError(result.stdout[-5000:])
pdf=root/'poster/poster_ia.pdf'
reader=PdfReader(pdf)
assert len(reader.pages)==1
page=reader.pages[0]
assert abs(float(page.mediabox.width)*2.54/72-90)<.05
assert abs(float(page.mediabox.height)*2.54/72-120)<.05
text=page.extract_text()
assert 'Inteligencia Artificial' in text
assert 'TRF' not in text and 'Seminario de Estadística' not in text
out=root/'entrega'
shutil.copy2(pdf,out/'Poster_PINN_Dengue.pdf')
with zipfile.ZipFile(out/'Poster_PINN_Dengue_LaTeX.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for p in (root/'poster').rglob('*'):
        if p.is_file() and p.suffix in {'.tex','.pdf','.png'} and p.name!='poster_ia.pdf':
            archive.write(p,p.relative_to(root/'poster'))
print('Póster compilado: una página, 90 × 120 cm.')
