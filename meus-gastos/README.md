# Meus gastos

App pessoal de gastos no cartão, no Pix e nas contas: gasto do mês por categoria, parcelas das próximas faturas e lista de lançamentos com correção de categoria. Separa os gastos por pessoa, sem somar.

**Este repositório é público.** Aqui fica só o código. Faturas, extratos, lançamentos e a lista real de lojas não devem ser enviados; o `.gitignore` desta pasta bloqueia PDF, CSV e JSON.

## Onde funciona

`index.html` roda como artefato do Claude e lê os lançamentos do banco privado do artefato. Aberto fora do Claude (por exemplo, no GitHub Pages), mostra só o aviso de que os dados não estão disponíveis.

Mudar o código aqui não atualiza o artefato: é preciso publicá-lo de novo.

## Arquivos

| Arquivo | O que faz |
| --- | --- |
| `index.html` | O app inteiro |
| `ler_itau.py` | Lê a fatura do cartão Itaú em PDF |
| `ler_itau_conta.py` | Lê o extrato da conta corrente Itaú em PDF |
| `ler_nubank.py` | Lê o extrato da conta Nubank em PDF |
| `montar.py` | Aplica nomes e categorias e gera o documento do mês |
| `lojas.exemplo.json` | Modelo da lista de lojas, com dados fictícios |

Os leitores conferem as somas com o que está impresso no PDF e param com "NÃO CONFERE" se algo não bater.

## Uso

Precisa de Python 3, `pdfplumber` e `pdftotext` (pacote `poppler-utils`).

```sh
cp lojas.exemplo.json lojas.json   # complete com as suas lojas

python3 -I ler_itau.py fatura.pdf > l.json
python3 montar.py l.json lojas.json c.json

python3 -I ler_nubank.py extrato.pdf > n.json
python3 montar.py n.json lojas.json p.json

python3 -I ler_itau_conta.py extrato.pdf "NOME DO CARTAO" > ic.json
python3 montar.py ic.json lojas.json i.json   # gera i-AAAA-MM.json, um por mês
```

O nome do cartão é opcional: é o que já entra pela fatura, para o pagamento dele não ser contado duas vezes.

Cada item de `lojas.json` é `[início do nome na fatura, nome no app, categoria, conferir]`. Com `1` no último campo, o app pede para conferir a categoria. Lojas fora da lista entram em "outros".

## Banco do artefato

- `faturas/AAAA-MM`, `extratos/AAAA-MM` e `itau/AAAA-MM`: cartão, conta Nubank e conta Itaú, pelo mês do fechamento.
- `regras/<loja>` e `ajustes/<lançamento>`: correções feitas no app. Valem mais que a sugestão e não devem ser sobrescritas.
- `pessoas/<id>`: nome e ordem de cada pessoa. A primeira (`eu`) usa as coleções da raiz; as outras usam as mesmas coleções dentro de `pessoas/<id>/`.
