"""Lê a fatura Itaú em PDF e devolve lançamentos em centavos. Falha se alguma soma não bater com o impresso.
Uso: python3 -I ler_itau.py fatura.pdf > lancamentos.json"""
import sys, re, json, pdfplumber
val=lambda s:int(re.sub(r'[^\d]','',s))*(-1 if s.strip().startswith('-') else 1)
V=r'(-?\s?[\d.]+,\d{2})'
lin=[]; full=[]
with pdfplumber.open(sys.argv[1]) as pdf:
    for n,p in enumerate(pdf.pages):
        full.append(p.extract_text(x_tolerance=1.5) or '')
        if n==0: continue
        hd=[w for w in p.extract_words() if w['text']=='ESTABELECIMENTO']
        xs=sorted(w['x0'] for w in hd)
        if not xs: continue
        esq=min(xs); dir_=max(xs)
        corte=(dir_-45) if dir_-esq>100 else p.width
        for a,b in ((0,corte),(corte,p.width)):
            if b-a<20: continue
            for l in p.crop((a,0,b,p.height)).extract_text_lines(x_tolerance=1.0): lin.append(l['text'].strip())
t='\n'.join(full)
total=val(re.search(r'Total desta fatura\s+'+V,t).group(1))
venc=re.search(r'Vencimento:\s*(\d\d/\d\d/\d{4})',t).group(1)
emi=re.search(r'Emissão:\s*(\d\d/\d\d/\d{4})',t).group(1)
ant=val(re.search(r'Total da fatura anterior\s+'+V,t).group(1))
sec=None; it=[]; fut=[]; tot={}
for l in lin:
    if l.startswith('Pagamentos efetuados'): sec='pag'
    elif l.startswith('Lançamentos: compras'): sec='nac'
    elif l.startswith('Lançamentos internacionais'): sec='int'
    elif l.startswith('Lançamentos: produtos'): sec='prod'
    elif l.startswith('Compras parceladas'): sec='fut'
    elif l.startswith('Limites de crédito') or l.startswith('Encargos cobrados'): sec=None
    for k,r in (('nac','Lançamentos no cartão'),('int','Total transações inter'),('iof','Repasse de IOF'),('prod','Lançamentos produtos e serviços'),('atual','Total dos lançamentos atuais'),('fut','Total para próximas faturas'),('prox','Próxima fatura')):
        if r in l and re.search(V+'$',l): tot[k]=tot.get(k,0)+val(re.search(V+'$',l).group(1))
    m=re.match(r'(\d\d/\d\d)\s+(.+?)\s+'+V+'$',l)
    if m and sec and sec!='pag':
        n=m.group(2); p=re.search(r'\s(\d\d)/(\d\d)$',n)
        d={'d':m.group(1),'raw':n[:p.start()] if p else n,'v':val(m.group(3)),'p':[int(p.group(1)),int(p.group(2))] if p else None,'sec':sec,'banco':None}
        (fut if sec=='fut' else it).append(d); ult=d
    elif sec in('nac','fut') and re.match(r'[A-Za-zçãáéíóúê]+ \S',l) and (it or fut) and ult['banco'] is None: ult['banco']=l.split()[0].lower()
s=lambda k:sum(i['v'] for i in it if i['sec']==k)
if tot.get('iof'): it.append({'d':None,'raw':'Repasse de IOF','v':tot['iof'],'p':None,'sec':'iof','banco':None})
chk={'nac':(s('nac'),tot.get('nac',0)),'int':(s('int'),tot.get('int',0)),'prod':(s('prod'),tot.get('prod',0)),'futuras':(sum(i['v'] for i in fut),tot.get('fut',0)),'total':(sum(i['v'] for i in it),total),'atual':(tot.get('atual'),total)}
print(json.dumps(chk),len(it),file=sys.stderr)
bad={k:v for k,v in chk.items() if v[0]!=v[1]}
if bad: sys.exit(f'NÃO CONFERE: {bad}')
json.dump({'vencimento':venc,'emissao':emi,'total':total,'anterior':ant,'itens':it,'futuras':fut,'proxima':tot.get('prox',0)},sys.stdout,ensure_ascii=False,indent=0)
