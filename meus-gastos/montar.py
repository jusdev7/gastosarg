"""Fatura (ler_itau) -> doc faturas/AAAA-MM; extrato (ler_nubank) -> doc extratos/AAAA-MM; extrato (ler_itau_conta) -> itau/AAAA-MM, um arquivo por mês. O mês é o do fechamento.
Uso: python3 montar.py entrada.json lojas.json saida.json"""
import sys,json,re,unicodedata
d=json.load(open(sys.argv[1]));L=json.load(open(sys.argv[2]))
nz=lambda s:re.sub(r'\s+','',s).upper()
key=lambda s:re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFD',s).encode('ascii','ignore').decode().lower()).strip('-')
PIX='de' in d
if not PIX:dd,mm,aa=d['vencimento'].split('/')
def loja(raw):
    c=[l for l in L if nz(raw).startswith(nz(l[0]))]
    return max(c,key=lambda l:len(l[0])) if c else [raw,raw,'outros',1]
def nome(raw):
    r=re.sub(r'\s*\(Transferência enviada\)','',raw);r=re.sub(r'\s+-\s+[•\d].*','',r);r=re.sub(r'^[\d.]{8,}\s+','',r)
    return r.title() if r.isupper() else r
def item(x):
    _,n,c,r=loja(x['raw']);o={'d':x['d'],'n':n,'k':key(n),'c':c,'v':x['v']}
    if x['p']:o['p']=x['p']
    if r:o['r']=1
    return o
if d.get('conta')=='itau':
    B=lambda s:'/'.join(s.split('/')[:2])
    for m in sorted({i['dia'][3:] for i in d['itens']}):
        X=[i for i in d['itens'] if i['dia'][3:]==m];it=[]
        for x in reversed([i for i in X if i['cl']=='gasto']):
            l=loja(x['raw'])
            if l not in L:l=[0,nome(x['raw']),'outros',1]
            o={'d':B(x['dia']),'n':l[1],'k':key(l[1]),'c':l[2],'v':-x['v'],'t':'Boleto' if 'BOLETO' in x['tipo'] else 'Pagamento de fatura' if 'FATURA' in x['tipo'] else 'Pix'}
            if l[3]:o['r']=1
            it.append(o)
        S=lambda c:-sum(x['v'] for x in X if x['cl']==c and x['v']<0)
        mm,aa=m.split('/');import calendar
        ini,fim='01/'+mm,f'{calendar.monthrange(int(aa),int(mm))[1]}/{mm}'
        if d['ate'][3:]==m:fim=B(d['ate'])
        if d['de'][3:]==m:ini=B(d['de'])
        out={'mes':f'{aa}-{mm}','de':ini,'ate':fim,'total':sum(i['v'] for i in it),'itens':it,'fora':[{'n':n,'v':v} for n,v in (('Transferências para contas suas',S('proprio')),('Aplicações',S('invest')),('Pagamento da fatura do cartão Itaú',S('fatura'))) if v]}
        assert out['total']+sum(f['v'] for f in out['fora'])+S('anulado')==-sum(x['v'] for x in X if x['v']<0)
        fn=sys.argv[3].replace('.json',f"-{out['mes']}.json");json.dump(out,open(fn,'w'),ensure_ascii=False);print(fn,out)
    sys.exit()
if PIX:
    G=[x for x in d['itens'] if x['cl']=='gasto'];it=[]
    for x in G:
        l=loja(x['raw'])
        if l not in L:l=[0,nome(x['raw']),'outros',1]
        o={'d':x['d'],'n':l[1],'k':key(l[1]),'c':l[2],'v':x['v']}
        if l[3]:o['r']=1
        if 'Pix' not in x['tipo']:o['t']=x['tipo']
        it.append(o)
    S=lambda c,s:sum(x['v'] for x in d['itens'] if x['cl']==c and x['s']==s)
    out={'mes':d['mes'],'de':d['de'],'ate':d['ate'],'total':sum(i['v'] for i in it),'itens':it,'fora':[{'n':n,'v':v} for n,v in (('Transferências para contas suas',S('proprio',-1)),('Aplicações',S('rdb',-1))) if v]}
    assert out['total']+sum(f['v'] for f in out['fora'])==sum(x['v'] for x in d['itens'] if x['s']<0)
    json.dump(out,open(sys.argv[3],'w'),ensure_ascii=False);print(out['mes'],out['total'],len(it),out['fora'],[(i['n'],i['c'],i.get('r')) for i in it]);sys.exit()
em=d['emissao'].split('/');mes=f'{em[2]}-{em[1]}'
it=[item(x) for x in d['itens']]
# compra contestada: crédito provisório igual à soma de uma loja
cont=None
for x in d['itens']:
    if 'CONTESTACA' in x['raw']:
        for k in {i['k'] for i in it}:
            g=[i for i in it if i['k']==k and i['v']>0]
            if g and sum(i['v'] for i in g)==-x['v']:
                cont={'v':-x['v'],'n':g[0]['n'],'q':len(g)}
                for i in g:i['x']=1
prox=f'{int(aa)+(mm=="12")}-{int(mm)%12+1:02d}'
out={'mes':mes,'vencimento':f'{aa}-{mm}-{dd}','total':d['total'],'anterior':d['anterior'],'itens':it,'proxima':{'mes':prox,'v':d['proxima'],'itens':[item(x) for x in d['futuras']]},'demais':sum(x['v'] for x in d['futuras'])-d['proxima']}
if cont:out['contestado']=cont
assert sum(i['v'] for i in it)==d['total']
json.dump(out,open(sys.argv[3],'w'),ensure_ascii=False)
from collections import Counter
c=Counter()
for i in it:c[i['c']]+=i['v']
print(mes,len(it),'a conferir',sum('r' in i for i in it),c.most_common(),cont,[i['n'] for i in it if i['c']=='outros'])
