"""Lê o extrato da conta Nubank em PDF. Confere total de cada dia, entradas, saídas e saldo; falha se algo não bater.
Uso: python3 -I ler_nubank.py extrato.pdf > extrato.json"""
import sys,re,json,subprocess
t=subprocess.run(['pdftotext','-layout',sys.argv[1],'-'],capture_output=True,text=True,check=True).stdout
val=lambda s:int(re.sub(r'\D','',s))
MS=dict(zip('JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ'.split(),range(1,13)))
L=t.split('\n');tit=next(l.strip() for l in L if l.strip())
per=re.search(r'(\d\d) DE \S+ DE \d{4} a (\d\d) DE (\S+) DE (\d{4})',t)
ini=val(re.search(r'Saldo inicial\s+(-?[\d.,]+)',t).group(1))
te=val(re.search(r'Total de entradas\s+\+([\d.,]+)',t).group(1));ts=val(re.search(r'Total de saídas\s+-([\d.,]+)',t).group(1))
fim=val(re.search(r'Saldo final do período\s+([\d.,]+)\s*$',t,re.M).group(1));ren=val(re.search(r'Rendimento líquido\s+\+?([\d.,]+)',t).group(1))
TIPO=r'(Transferência enviada pelo Pix(?: via)?|Transferência recebida pelo Pix|Transferência Recebida|Transferência enviada|Pagamento de fatura|Pagamento de boleto efetuado|Aplicação RDB|Resgate RDB|Débito em conta|Compra no débito|\S.*?)'
it=[];dia=None;sen=None;tot={};on=False;ult=None
for l in L[next(i for i,x in enumerate(L) if x.strip()=='Movimentações')+1:]:
    s=l.strip()
    if s.startswith('O saldo líquido corresponde'):break
    if not s:continue
    if s.startswith('Tem alguma dúvida'):on=False;continue
    if 'VALORES EM R$' in s:on=True;continue
    m=re.match(r'(\d\d) ([A-Z]{3}) (\d{4})\s+(.*)',s)
    if m:dia=(m[1],MS[m[2]],m[3]);s=m[4];on=True
    if not on and dia and it:continue
    m=re.match(r'Total de (entradas|saídas)\s+[+-] ([\d.,]+)$',s)
    if m:sen=1 if m[1]=='entradas' else -1;tot[(dia,sen)]=val(m[2]);ult=None;continue
    m=re.match(TIPO+r'(?:\s{2,}(\S.*?))?\s{2,}([\d.]+,\d\d)$',s)
    if m:ult={'dia':dia,'s':sen,'t':m[1],'desc':m[2] or '','v':val(m[3])};it.append(ult)
    elif ult:ult['desc']+=' '+re.sub(r'^Open Banking\s+','',s)
bad=[]
for k,v in tot.items():
    x=sum(i['v'] for i in it if (i['dia'],i['s'])==k)
    if x!=v:bad.append((k,x,v))
e=sum(i['v'] for i in it if i['s']>0);sa=sum(i['v'] for i in it if i['s']<0)
if (e,sa)!=(te,ts):bad.append(('totais',e,te,sa,ts))
if ini+e-sa+ren!=fim:bad.append(('saldo',ini+e-sa+ren,fim))
if bad:sys.exit(f'NÃO CONFERE: {bad}')
print('confere',len(it),'entradas',e,'saídas',sa,file=sys.stderr)
n=tit.upper().split()
def proprio(d):
    u=d.upper().split();return u[:2]==n[:2] and n[-1] in u
out=[]
for i in it:
    tp='rdb' if 'RDB' in i['t'] else 'proprio' if proprio(i['desc']) else 'entrada' if i['s']>0 else 'gasto'
    out.append({'d':f"{i['dia'][0]}/{i['dia'][1]:02d}",'tipo':i['t'],'raw':(i['desc'] or i['t']).strip(),'v':i['v'],'s':i['s'],'cl':tp})
json.dump({'mes':f'{per[4]}-{dia[1]:02d}','de':per[1]+f'/{dia[1]:02d}','ate':per[2]+f'/{dia[1]:02d}','itens':out},sys.stdout,ensure_ascii=False,indent=0)
