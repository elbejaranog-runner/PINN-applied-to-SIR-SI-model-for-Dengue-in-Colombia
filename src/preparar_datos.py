"""Filtra el evento 210 por ocurrencia y produce una serie sin microdatos."""
import argparse
import hashlib
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
import numpy as np
import pandas as pd


def week_start(year):
    jan4 = date(year,1,4)
    return jan4-timedelta(days=(jan4.weekday()+1)%7)


def prepare(path, output='datos'):
    output=Path(output)
    output.mkdir(exist_ok=True,parents=True)
    cols=['ano','semana','cod_dpto_o','cod_eve','ajuste','tip_cas','consecutive','confirmados']
    audit={'source_file':Path(path).name,'source':'INS-SIVIGILA; archivo suministrado por el autor',
           'raw_rows':0,'valle_event_rows':0,'excluded_status':0}
    counts=Counter()
    confirmed=Counter()
    seen=set()
    duplicates=0
    for df in pd.read_csv(path,sep=';',usecols=cols,dtype=str,chunksize=100000):
        audit['raw_rows']+=len(df)
        v=df[df.cod_dpto_o.isin(['76','76.0']) & df.cod_eve.isin(['210','210.0'])].copy()
        audit['valle_event_rows']+=len(v)
        keep=(~v.ajuste.str.upper().isin(['6','6.0','D'])) & v.tip_cas.isin(['2','3','4','5','2.0','3.0','4.0','5.0'])
        audit['excluded_status']+=int((~keep).sum())
        v=v[keep]
        for row in v.itertuples(index=False):
            values=dict(zip(v.columns,row))
            year=int(float(values['ano']))
            week=int(float(values['semana']))
            max_week=(week_start(year+1)-week_start(year)).days//7
            if not 1<=week<=max_week:
                raise ValueError(f'Semana incompatible con calendario: {year}-{week}')
            identity=(year,values['consecutive'])
            if identity in seen:
                duplicates+=1
                continue
            if pd.isna(identity[1]):
                raise ValueError('Identificador de registro ausente')
            seen.add(identity)
            counts[year,week]+=1
            confirmed[year,week]+=int(values['confirmados'] in ('1','1.0'))
    rows=[]
    years=sorted({y for y,w in counts})
    if years != list(range(min(years),max(years)+1)):
        raise ValueError('Hay años sin cobertura en la fuente')
    for year in years:
        n=(week_start(year+1)-week_start(year)).days//7
        for week in range(1,n+1):
            start=week_start(year)+timedelta(weeks=week-1)
            rows.append({'ano':year,'semana':week,'inicio':str(start),'casos':counts[year,week],
                         'confirmados':confirmed[year,week],
                         'particion':'entrenamiento' if year<=years[-3] else 'validacion' if year==years[-2] else 'prueba'})
    series=pd.DataFrame(rows)
    series['dia']=7*np.arange(len(series))
    series.to_csv(output/'serie_semanal.csv',index=False)
    desc=series.groupby('ano').casos.agg(['count','sum','mean','median','std','min','max'])
    desc.to_csv(output/'descriptivos.csv')
    audit.update({'duplicates_removed':duplicates,'years':years,'weeks':len(series),
                  'cases':int(series.casos.sum()),'zero_weeks':int((series.casos==0).sum()),
                  'weekly_time':'Campos ano y semana del archivo; sin reasignar por ini_sin',
                  'territory':'cod_dpto_o=76; ocurrencia; incluye Cali y Buenaventura',
                  'case_definition':'Evento 210; probables y confirmados; excluye ajustes 6 y D',
                  'population_reference':4658811,'rho_assumed':0.2,
                  'population_interpretation':'Población de referencia constante tomada de la monografía (2022); no serie demográfica anual',
                  'annual_cases':{str(k):int(v) for k,v in series.groupby('ano').casos.sum().items()}})
    with open(path,'rb') as stream:
        audit['raw_sha256']=hashlib.file_digest(stream,'sha256').hexdigest()
    audit['weekly_sha256']=hashlib.sha256((output/'serie_semanal.csv').read_bytes()).hexdigest()
    (output/'auditoria.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(audit,indent=2,ensure_ascii=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--csv',required=True)
    parser.add_argument('--salida',default='datos')
    args=parser.parse_args()
    prepare(args.csv,args.salida)
