"""Lê o extrato da conta corrente Itaú em PDF (pode cobrir vários meses). Confere o saldo de cada dia; falha se não bater.
Uso: python3 -I ler_itau_conta.py extrato.pdf ["NOME DO CARTAO"] > ic.json
O nome é o do cartão cuja fatura já entra pelo ler_itau, como aparece no extrato: o pagamento dela não conta como gasto de novo."""
import sys,re,json,subprocess
t=subprocess.run(['pdftotext','-layout',sys.argv[1],'-'],capture_output=True,text=True,check=True).stdout
cartao=sys.argv[2].upper() if len(sys.argv)>2 else None
L=t.split('\n');tit=next(l.strip() for l in L if l.strip()).upper().split()
val=lambda s:int(re.sub(r'\D','',s))*(-1 if s.startswith('-') else 1)
de,ate=re.search(r'visualização: (\S+) até (\S+)',t).groups()
it=[];sal=[];ult=None;N=r'(-?[\d.]+,\d\d)'
for l in L[next(i for i,x in enumerate(L) if x.strip()=='Lançamentos')+1:]:
    s=l.strip()
    if s.startswith('Posição consolidada'):break
    if not s or s.startswith('Data '):continue
    m=re.match(r'(\d\d/\d\d/\d{4})\s+(.*)',s)
    if m:
        r=m[2]
        if re.fullmatch(N,r):sal.append((m[1],val(r)));ult=None;continue
        p=re.match(r'(.+?)\s{2,}(.+?)\s{2,}'+N+'$',r)
        if not p:sys.exit('linha não lida: '+s)
        ult={'dia':m[1],'tipo':p[1],'raw':p[2],'v':val(p[3])};it.append(ult)
    elif ult:
        for c in re.split(r'\s{2,}',s):ult['tipo' if c in('CODE',) else 'raw']+=' '+c
bad=[]
for (d,x),(_,y) in zip(sal,sal[1:]):
    q=sum(i['v'] for i in it if i['dia']==d)
    if x-y!=q:bad.append((d,x-y,q))
if bad or {i['dia'] for i in it}-{d for d,_ in sal[:-1]}:sys.exit(f'NÃO CONFERE: {bad}')
def cl(i):
    u=i['raw'].upper().split()
    if u[:2]==tit[:2]:return 'proprio'
    if 'APLICACAO' in i['raw'] or 'CDB' in i['raw'] or i['tipo'].startswith(('RENDIMENTOS','RESGATE')):return 'invest'
    if cartao and 'FATURA' in i['tipo'] and cartao in i['raw'].upper():return 'fatura'   # o cartão que já entra pela fatura
    return 'gasto' if i['v']<0 else 'entrada'
for i in it:i['cl']=cl(i)
# pagamento devolvido no mesmo valor: os dois se anulam
for e in [i for i in it if 'DEVOLVIDO' in i['tipo']]:
    g=next((i for i in it if i['cl']=='gasto' and i['v']==-e['v'] and i['raw']==e['raw']),None)
    if g:g['cl']=e['cl']='anulado'
print('confere',len(it),'lançamentos',len(sal)-1,'dias',file=sys.stderr)
json.dump({'conta':'itau','de':de,'ate':ate,'itens':it},sys.stdout,ensure_ascii=False,indent=0)
