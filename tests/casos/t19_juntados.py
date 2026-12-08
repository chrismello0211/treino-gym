# -*- coding: utf-8 -*-
"""Exercicios repetidos juntados (v11.46): historico, ficha e recordes vao pro exercicio que ficou;
o treino em andamento deixa de ser "estreia"; o aviso aparece so pra quem foi afetado ("Entendi" encerra)."""
from base import Ambiente, semente, cfg_base, treino, serie, espera, toca, AGORA, DIA

NOME = 'Exercicios repetidos juntados'
VELHO = 'inferiores__agachamento-hack-machine'      # "Agachamento hack na maquina" (saiu)
NOVO = 'pernas__agachamento-na-maquina-hack'        # "Agachamento na maquina hack" (ficou)
STIFF = 'inferiores__stiff'                         # "Stiff" -> "Stiff com barra" (so mudou o nome)
STIFF_SAIU = 'inferiores__stiff-com-barra'          # "Stiff com barra" (saiu, juntado ao de cima)
AVISO = "(()=>{ const f=document.getElementById('folha'); return f.classList.contains('on') && /Exercícios repetidos juntados/.test(f.textContent); })()"
AVISO_NOME = "(()=>{ const f=document.getElementById('folha'); return f.classList.contains('on') && /Exercícios com nome novo/.test(f.textContent); })()"
TEXTO = "document.getElementById('folha').textContent"
MIGROU = "!Object.values(S.treinos).some(t=>(t.ex||[]).some(e=>e.exId===%r))"


def _hist(ex, cargas):
    return {'t%d' % i: treino('t%d' % i, d, 'Pernas', [(ex, [serie(kg, r)])]) for i, (d, kg, r) in enumerate(cargas, 1)}


def rodar(pw, R):
    hist = _hist(VELHO, [(20, 100, 8), (10, 110, 8), (5, 120, 6)])
    prs = {VELHO: {'kg': {'v': 120, 'tid': 't3', 'data': AGORA - 5 * DIA, 'r': 6}}}
    rot = {'r1': {'id': 'r1', 'titulo': 'Pernas', 'atualizado': 1, 'ex': [{'exId': VELHO, 'descanso': 90, 'series': [serie(100, 8, ok=False)]}]}}
    # o treino de hoje (o duelo da Lais): ficha com o codigo que ficou; a 1a serie virou "estreia" (sem medalha)
    ativo = {'id': 'a1', 'titulo': 'Duelo', 'inicio': AGORA - 900000, '_estr': {NOVO: True},
             'ex': [{'exId': NOVO, 'descanso': 90, 'notas': '', 'series': [serie(115, 8), serie('', '', ok=False)]}]}
    A = Ambiente(pw)
    try:
        p = A.celular(semente('LAIS', 'lais', tg_cfg=cfg_base(unifV=0, prFantasma2=1), tg_treinos=hist, tg_prs=prs, tg_rotinas=rot, tg_ativo=ativo))
        R.ok('o historico do exercicio repetido vai pro que ficou', espera(p, MIGROU % VELHO, 12)
             and p.evaluate("['t1','t2','t3'].every(k=>S.treinos[k].ex[0].exId===%r)" % NOVO))
        R.ok('a ficha tambem', p.evaluate("S.rotinas.r1.ex[0].exId") == NOVO)
        R.ok('os recordes ficam no que ficou (120 kg) e nada sobra no antigo',
             p.evaluate("!S.prs[%r] && S.prs[%r].kg.v===120" % (VELHO, NOVO)))
        R.ok('o treino de hoje deixa de ser "primeira vez"', p.evaluate("S.ativo._estr[%r]" % NOVO) is False)
        R.ok('a serie que ja tinha sido feita hoje (115 x 8) ganha a medalha que merecia',
             len(p.evaluate("S.ativo.ex[0].series[0].pr||[]")) > 0, p.evaluate("S.ativo.ex[0].series[0].pr"))
        p.evaluate("UI.vai('ativo',null,false)"); p.wait_for_timeout(500)
        p.evaluate("(()=>{ const e=S.ativo.ex[0], s=e.series[1]; s.kg=125; s.reps=6; ATIVO.marca(e, s); })()"); p.wait_for_timeout(900)
        R.ok('a proxima serie que bate o recorde (125 kg) ganha medalha de carga',
             'kg' in (p.evaluate("S.ativo.ex[0].series[1].pr||[]")), p.evaluate("S.ativo.ex[0].series[1].pr"))
        p.evaluate("UI.vai('inicio')"); p.wait_for_timeout(1800)
        R.ok('com treino em andamento o aviso espera', not p.evaluate(AVISO))
        p.evaluate("ATIVO.paraCron(false); S.ativo=null; salva('ativo'); CORE.reconciliaPRs({incluiAtivo:false}); UI.pilha=[]; UI.vai('inicio')")
        R.ok('treino encerrado: o aviso aparece no Inicio', espera(p, AVISO, 5))
        p.wait_for_timeout(700)                      # a janela termina de subir
        txt = p.evaluate(TEXTO)
        R.ok('...com o nome antigo e o que ficou', 'Agachamento hack na máquina' in txt and 'Agachamento na máquina hack' in txt, txt[:300])
        toca(p, "[...document.querySelectorAll('#folha button')].find(b=>b.textContent.trim()==='Entendi')", 900)
        R.ok('"Entendi" fecha e encerra o aviso', not p.evaluate(AVISO) and p.evaluate("S.cfg.unifV") == 3)
        R.ok('...tambem na nuvem (outro aparelho nao repete)', _nuvem_viu(A, 'LAIS', p))
        p.reload()
        R.ok('reabrir o app nao mostra de novo', not espera(p, AVISO, 5))
        R.ok('o seletor nao mostra o repetido', p.evaluate("(()=>{ const ids=BIB.busca('hack',{}).map(x=>x.id); return ids.includes(%r) && !ids.includes(%r); })()" % (NOVO, VELHO)))
        R.ok('buscar pelo nome antigo acha o que ficou', p.evaluate("BIB.busca('agachamento hack na maquina',{})[0].id") == NOVO)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # outro aparelho da mesma pessoa, depois do "Entendi": migra, mas nao avisa de novo
    A = Ambiente(pw, {'usuarios': {'LAIS': {'app': {'cfg': cfg_base(unifV=3, atualizado=AGORA + 10 ** 7)}}}})
    try:
        q = A.celular(semente('LAIS', 'lais', tg_cfg=cfg_base(unifV=0, prFantasma2=1), tg_treinos=_hist(VELHO, [(9, 100, 8)])))
        R.ok('outro aparelho: migra o que tinha la', espera(q, MIGROU % VELHO, 12))
        R.ok('...e nao repete o aviso ja encerrado', q.evaluate("UI.telaAtual") == 'inicio' and not espera(q, AVISO, 4))
    finally:
        A.fecha()

    A = Ambiente(pw)
    try:
        # so mudou o nome: quem usava "Stiff" fica sabendo do nome novo
        s = A.celular(semente('RAFA', 'rafa', tg_cfg=cfg_base(unifV=0, prFantasma2=1), tg_treinos=_hist(STIFF, [(4, 80, 10)])))
        R.ok('nome novo: quem usava avisado uma vez (o app abre no Inicio)', espera(s, AVISO_NOME, 8))
        txt = s.evaluate(TEXTO)
        R.ok('..."Stiff" agora se chama "Stiff com barra"', 'Stiff' in txt and 'agora se chama Stiff com barra' in txt, txt[:300])
        R.ok('...e a busca pelo nome antigo acha o exercicio', s.evaluate("BIB.busca('stiff',{})[0].id") == STIFF and s.evaluate("BIB.busca('abdominal com carga',{})[0].id") == 'abdomen__abdominal-com-carga')
        s.wait_for_timeout(1500); s.evaluate("UI.fechaFolha()"); s.wait_for_timeout(300)
        R.ok('fechar sem "Entendi" conta 1 das 3 vezes', s.evaluate("[S.cfg.unifN, UNIFICA.vezes(), UNIFICA.feito()]") == [31, 1, False], s.evaluate("[S.cfg.unifN, S.cfg.unifV]"))
        # quem ja conhecia pelo nome que ficou ("Stiff com barra", de outro codigo): junta sem aviso nenhum
        u = A.celular(semente('MARI', 'mari', tg_cfg=cfg_base(unifV=0, prFantasma2=1), tg_treinos=_hist(STIFF_SAIU, [(3, 60, 10)])))
        R.ok('mesmo nome dos dois lados: junta o historico', espera(u, MIGROU % STIFF_SAIU, 12) and u.evaluate("S.treinos.t1.ex[0].exId") == STIFF)
        R.ok('...sem aviso (nada mudou pra ela)', u.evaluate("UI.telaAtual") == 'inicio' and not espera(u, AVISO, 4) and not u.evaluate(AVISO_NOME))
        # quem nao tinha nada dos repetidos: nada aparece
        n = A.celular(semente('NOVO', 'novo', tg_cfg=cfg_base(unifV=0, prFantasma2=1), tg_treinos=_hist(NOVO, [(2, 90, 8)])))
        R.ok('quem nao foi afetado nao ve aviso', n.evaluate("UI.telaAtual") == 'inicio' and not espera(n, AVISO, 5))
        # duelo em andamento com codigo antigo: a ficha e' da sala; migra depois que o duelo terminar
        r = n.evaluate("""(()=>{ const V=%r, d=Date.now()-5*86400000;
          S.treinos.x9={id:'x9', titulo:'T', inicio:d, fim:d+3600000, atualizado:1, ex:[{exId:V, series:[{tipo:'N',kg:50,reps:10,ok:true}]}]};
          S.ativo={id:'d9', titulo:'Duelo', inicio:Date.now()-60000, duelo:'D9', ex:[{exId:V, series:[{tipo:'N',kg:'',reps:'',ok:false}]}]};
          const volta=migraAlias(), igual=S.treinos.x9.ex[0].exId===V && S.ativo.ex[0].exId===V;
          delete S.treinos.x9; S.ativo=null; return [volta, igual]; })()""" % VELHO)
        R.ok('duelo em andamento com codigo antigo: espera o duelo acabar', r == [False, True], r)
        R.ok('sem erros de JavaScript', not s.erros and not u.erros and not n.erros, (s.erros[:1], u.erros[:1], n.erros[:1]))
    finally:
        A.fecha()


def _nuvem_viu(A, uid, p):
    for _ in range(20):
        c = A.fb.get('/usuarios/%s/app/cfg' % uid) or {}
        if c.get('unifV') == 3:
            return True
        p.wait_for_timeout(250)
    return False
