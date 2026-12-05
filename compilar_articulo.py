"""Compila la plantilla UNAL y comprueba el límite de seis páginas."""
import shutil
import subprocess
from pathlib import Path
from pypdf import PdfReader

root=Path(__file__).resolve().parent
for command in [['pdflatex','-interaction=nonstopmode','-halt-on-error','main.tex'],
                ['bibtex','main'],
                ['pdflatex','-interaction=nonstopmode','-halt-on-error','main.tex'],
                ['pdflatex','-interaction=nonstopmode','-halt-on-error','main.tex']]:
    result=subprocess.run(command,cwd=root/'articulo',capture_output=True,text=True,errors='replace')
    if result.returncode:
        print(result.stdout[-7000:])
        print(result.stderr)
        raise SystemExit(result.returncode)
pdf=root/'articulo/main.pdf'
pages=len(PdfReader(pdf).pages)
if pages>6:
    raise RuntimeError(f'El artículo tiene {pages} páginas; el máximo es seis')
target=root/'entrega/Articulo_PINN_Dengue_aclarado.pdf'
target.parent.mkdir(exist_ok=True)
shutil.copy2(pdf,target)
print(f'Artículo compilado: {pages} páginas. {target}')
