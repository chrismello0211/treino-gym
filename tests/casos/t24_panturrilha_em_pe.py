# -*- coding: utf-8 -*-
"""Panturrilha em pe de volta (v11.46.6, pedido do Chris): a juntada da v11.46 tinha deixado "Panturrilha em pe
na maquina"; agora fica a de antes ("Panturrilha em pe") e a da maquina vira apelido dela. Quem ja tinha migrado
(dados no codigo da maquina) migra de novo, sem perder historico, ficha, recordes, notas nem trocas. Quem nunca
migrou vai direto pra de antes."""
from base import Ambiente, semente, cfg_base, treino, serie, espera, AGORA, DIA

NOME = 'Panturrilha em pe de volta'
FICA = 'inferiores__panturrilha-em-pe'                               # "Panturrilha em pe" (a de antes)
SAI = 'panturrilha__elevacao-de-panturrilha-em-maquina-em-pe'        # "Panturrilha em pe na maquina" (v11.46)
MAQ = 'inferiores__panturrilha-maquina'                              # "Panturrilha na maquina"
NAMAQ = 'panturrilha__elevacao-de-panturrilha-na-maquina'            # "Elevacao de panturrilha na maquina"
SENTADO = 'panturrilha__elevacao-de-panturrilha-sentado-com-alavanca'
AVISO = "(()=>{ const f=document.getElementById('folha'); return f.classList.contains('on') && /Exercícios repetidos juntados/.test(f.textContent); })()"
SOBROU = "Object.values(S.treinos).some(t=>(t.ex||[]).some(e=>[%r,%r,%r].includes(e.exId)))" % (SAI, MAQ, NAMAQ)


def _ex0(A, caminho):
    """1o exercicio de um treino/ficha guardado no Firebase falso (o get dele nao entra em listas)."""
    v = A.fb.get(caminho) or {}
    l = v.get('ex') if isinstance(v, dict) else None
    return (l[0] if isinstance(l, list) and l else None) or {}


def rodar(pw, R):
    # ---------- conta que ja passou pela v11.46 (tudo no codigo da maquina) e ja viu o aviso
    hist = {'t1': treino('t1', 20, 'Pernas', [(SAI, [serie(100, 12)])]),
            't2': treino('t2', 10, 'Pernas', [(SAI, [serie(110, 12)])]),
            't3': treino('t3', 3, 'Pernas', [(SAI, [serie(120, 10)])])}
    prs = {SAI: {'kg': {'v': 120, 'tid': 't3', 'data': AGORA - 3 * DIA, 'r': 10}}}
    rot = {'r1': {'id': 'r1', 'titulo': 'Inferior A', 'atualizado': 1, 'ex': [{'exId': SAI, 'descanso': 75, 'notas': '12 reps', 'series': [serie(120, 12, ok=False)]}]}}
    A = Ambiente(pw)
    try:
        p = A.celular(semente('CHRIS', 'chris_mello', tg_cfg=cfg_base(unifV=3, prFantasma2=1),
                              tg_treinos=hist, tg_prs=prs, tg_rotinas=rot,
                              tg_exNotas={SAI: {'txt': 'Banco no furo 3', 'atualizado': 1}},
                              tg_trocas={SAI: {SENTADO: {'n': 2, 'ts': 1}}}))
        R.ok('o historico da "Panturrilha em pe na maquina" volta pra "Panturrilha em pe"',
             espera(p, "!(%s)" % SOBROU, 12) and p.evaluate("['t1','t2','t3'].every(k=>S.treinos[k].ex[0].exId===%r)" % FICA))
        R.ok('a ficha tambem (com a nota e o descanso dela)', p.evaluate("S.rotinas.r1.ex[0].exId===%r && S.rotinas.r1.ex[0].notas==='12 reps' && S.rotinas.r1.ex[0].descanso===75" % FICA))
        R.ok('o recorde de 120 kg continua, agora na de antes, e nada sobra no codigo da maquina',
             p.evaluate("!S.prs[%r] && CORE.marcasDe(S.prs[%r]).length>0 && S.prs[%r].kg.v===120" % (SAI, FICA, FICA)), p.evaluate("S.prs[%r]" % FICA))
        R.ok('a nota fixa do exercicio vai junto', p.evaluate("!(S.exNotas||{})[%r] && /Banco no furo 3/.test(((S.exNotas||{})[%r]||{}).txt||'')" % (SAI, FICA)))
        R.ok('a memoria de trocas tambem', p.evaluate("!!(S.trocas[%r]||{})[%r] && !S.trocas[%r]" % (FICA, SENTADO, SAI)))
        espera(p, "!(S.fila||[]).length", 8)
        R.ok('a nuvem recebe os treinos e a ficha ja com a de antes',
             _ex0(A, '/usuarios/CHRIS/treinos/t1').get('exId') == FICA and _ex0(A, '/usuarios/CHRIS/rotinas/r1').get('exId') == FICA,
             (_ex0(A, '/usuarios/CHRIS/treinos/t1').get('exId'), _ex0(A, '/usuarios/CHRIS/rotinas/r1').get('exId')))
        pub = _ex0(A, '/rotinasPub/CHRIS/r1')
        R.ok('a ficha publica (perfil) mostra a de antes', pub.get('exId') == FICA and pub.get('n') == 'Panturrilha em pé', pub)
        R.ok('no catalogo: "Panturrilha em pe" aparece e a da maquina fica escondida',
             p.evaluate("BIB.porId[%r].n==='Panturrilha em pé' && !BIB.porId[%r].oc && !!BIB.porId[%r].oc" % (FICA, FICA, SAI)))
        R.ok('o seletor mostra so a de antes', p.evaluate("(()=>{ const ids=BIB.busca('panturrilha em pe',{}).map(x=>x.id); return ids.includes(%r) && ![%r,%r,%r].some(i=>ids.includes(i)); })()" % (FICA, SAI, MAQ, NAMAQ)))
        R.ok('buscar "panturrilha em pe na maquina" acha a de antes', p.evaluate("BIB.busca('panturrilha em pe na maquina',{})[0].id") == FICA)
        R.ok('...e ela aparece no filtro de maquina', p.evaluate("BIB.busca('panturrilha',{e:'maquina'}).some(x=>x.id===%r)" % FICA))
        p.evaluate("UI.vai('exercicio',{id:%r})" % SAI); p.wait_for_timeout(500)
        R.ok('abrir o codigo antigo (link de amigo, feed) mostra a de antes', 'Panturrilha em pé' == p.evaluate("(document.querySelector('#topo-in .topo-tit')||{}).textContent"))
        R.ok('o assistente de fichas sorteia a de antes', p.evaluate("Object.values(ASSIST_POOLS).some(l=>(l.panturrilha||[]).includes(%r)) && !JSON.stringify(ASSIST_POOLS).includes(%r)" % (FICA, SAI)))
        p.evaluate("UI.pilha=[]; UI.vai('inicio')")
        R.ok('quem ja viu o aviso da juntada nao recebe outro', not espera(p, AVISO, 4))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---------- conta que nunca migrou (versao antiga): as tres "panturrilhas" vao direto pra de antes
    hist = {'t1': treino('t1', 30, 'Pernas', [(FICA, [serie(100, 12)])]),
            't2': treino('t2', 20, 'Pernas', [(MAQ, [serie(115, 10)])]),
            't3': treino('t3', 10, 'Pernas', [(NAMAQ, [serie(105, 12)])])}
    prs = {FICA: {'kg': {'v': 100, 'tid': 't1', 'data': AGORA - 30 * DIA, 'r': 12}}, MAQ: {'kg': {'v': 115, 'tid': 't2', 'data': AGORA - 20 * DIA, 'r': 10}}}
    A = Ambiente(pw)
    try:
        p = A.celular(semente('RAFA', 'rafa', tg_cfg=cfg_base(unifV=0, prFantasma2=1), tg_treinos=hist, tg_prs=prs))
        R.ok('versao antiga: tudo vai pra "Panturrilha em pe" (o que ja estava nela fica)', espera(p, "!(%s)" % SOBROU, 12)
             and p.evaluate("['t1','t2','t3'].every(k=>S.treinos[k].ex[0].exId===%r)" % FICA))
        R.ok('o recorde e o maior entre todas (115 kg)', p.evaluate("!S.prs[%r] && S.prs[%r].kg.v===115" % (MAQ, FICA)), p.evaluate("S.prs[%r]" % FICA))
        R.ok('o aviso da juntada aparece no Inicio', espera(p, AVISO, 12))
        p.wait_for_timeout(700)
        txt = p.evaluate("document.getElementById('folha').textContent")
        R.ok('...dizendo que os outros nomes viraram "Panturrilha em pe" (e nao a da maquina)',
             '→ Panturrilha em pé' in txt and 'Panturrilha na máquina' in txt and 'Panturrilha em pé na máquina' not in txt, txt[:400])
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
