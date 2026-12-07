# -*- coding: utf-8 -*-
"""Aviso dos exercicios juntados x resumo da semana (v11.46.1): um nunca apaga o outro; o aviso volta
pra quem ja tinha visto (ou perdido) na 11.46.0 e aparece em ate 3 aberturas, ou ate "Entendi"."""
from base import Ambiente, semente, cfg_base, treino, serie, espera, toca

NOME = 'Aviso dos exercicios juntados e resumo da semana'
VELHO = 'inferiores__agachamento-hack-machine'      # "Agachamento hack na maquina" (saiu)
NOVO = 'pernas__agachamento-na-maquina-hack'        # "Agachamento na maquina hack" (ficou)
PUXADA = 'costas__puxada-alta'                      # ficou; "Pulley pegada aberta" foi juntado nela
AVISO = "(()=>{ const f=document.getElementById('folha'); return f.classList.contains('on') && /Exercícios repetidos juntados/.test(f.textContent); })()"
RESUMO = "(()=>{ const f=document.getElementById('folha'); return f.classList.contains('on') && /Resumo da semana/.test(document.getElementById('folha-titulo').textContent); })()"
TEXTO = "document.getElementById('folha').textContent"
ENTENDI = "[...document.querySelectorAll('#folha button')].find(b=>b.textContent.trim()==='Entendi')"
NOTIF = "navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{tipo:'notifClick', data:{tipo:'resumo', url:'./#resumo'}}}))"
LIGADO = {'treino': {'on': False, 'dias': [1], 'hora': '18:00'}, 'resumo': {'on': True}}
DESLIGADO = {'treino': {'on': False, 'dias': [1], 'hora': '18:00'}, 'resumo': {'on': False}}


def _hist(*itens):
    # 7 dias atras cai sempre na semana passada (o resumo tem o que mostrar)
    return {'t%d' % i: treino('t%d' % i, d, 'Treino', [(ex, [serie(kg, 8)])]) for i, (d, ex, kg) in enumerate(itens, 1)}


def rodar(pw, R):
    A = Ambiente(pw)
    try:
        # segunda-feira: resumo da semana e aviso querem aparecer na mesma abertura -> os dois aparecem, um depois do outro
        p = A.celular(semente('RAFA', 'rafa', tg_cfg=cfg_base(unifV=0, prFantasma2=1, lemb=LIGADO), tg_treinos=_hist((7, VELHO, 100), (12, VELHO, 110))))
        espera(p, "%s || %s" % (AVISO, RESUMO), 10)
        primeiro = 'aviso' if p.evaluate(AVISO) else ('resumo' if p.evaluate(RESUMO) else None)
        p.wait_for_timeout(700)
        if primeiro == 'aviso':
            toca(p, ENTENDI, 300)
            segundo = espera(p, RESUMO, 5)
        else:
            p.evaluate("UI.fechaFolha()")
            segundo = espera(p, AVISO, 5)
        R.ok('aviso e resumo da semana na mesma abertura: os dois aparecem, um depois do outro', primeiro is not None and segundo, primeiro)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    A = Ambiente(pw)
    try:
        # o resumo chega pela notificacao com o aviso na tela: o aviso nao se perde nem conta como visto
        q = A.celular(semente('MARI', 'mari', tg_cfg=cfg_base(unifV=0, prFantasma2=1, lemb=DESLIGADO), tg_treinos=_hist((7, VELHO, 100))))
        R.ok('o aviso aparece', espera(q, AVISO, 10)); q.wait_for_timeout(700)
        q.evaluate(NOTIF)
        R.ok('notificacao do resumo com o app aberto: o resumo abre por cima', espera(q, RESUMO, 3))
        q.wait_for_timeout(300)
        R.ok('...sem contar o aviso como visto', q.evaluate("[UNIFICA.vezes(), UNIFICA.feito()]") == [0, False])
        q.evaluate("UI.fechaFolha()")
        R.ok('fechou o resumo: o aviso volta', espera(q, AVISO, 4))
        q.wait_for_timeout(700)
        q.evaluate("location.hash='#resumo'")                 # app aberto pelo link da notificacao (fecha e abre o resumo)
        R.ok('resumo aberto pelo link: fecha o aviso e abre o resumo', espera(q, RESUMO, 3))
        q.wait_for_timeout(300)
        R.ok('...de novo sem contar o aviso', q.evaluate("[UNIFICA.vezes(), UNIFICA.feito()]") == [0, False])
        q.evaluate("UI.fechaFolha()")
        R.ok('...e o aviso volta de novo', espera(q, AVISO, 4))
        q.wait_for_timeout(700)
        toca(q, ENTENDI, 900)
        R.ok('"Entendi" encerra', q.evaluate("UNIFICA.feito()") and not espera(q, AVISO, 2))
        R.ok('sem erros de JavaScript', not q.erros, q.erros[:2])
    finally:
        A.fecha()

    A = Ambiente(pw)
    try:
        # ja tinha visto (ou perdido) na 11.46.0, que apagava a lista: mostra os grupos dos exercicios que usa
        s = A.celular(semente('CHRIS', 'chris', tg_cfg=cfg_base(unifV=2, prFantasma2=1), tg_treinos=_hist((3, NOVO, 100), (4, PUXADA, 60))))
        R.ok('quem ja tinha visto na 11.46.0 ve de novo', espera(s, AVISO, 10))
        txt = s.evaluate(TEXTO)
        R.ok('...com os exercicios que usa e os nomes juntados neles',
             all(x in txt for x in ('Agachamento hack na máquina', 'Agachamento na máquina hack', 'Pulley pegada aberta', 'Puxada alta')), txt[:400])
        # fechar sem "Entendi": volta em outra abertura (inclusive voltar ao app depois de 30 min), ate 3 vezes
        s.wait_for_timeout(700); s.evaluate("UI.fechaFolha()"); s.wait_for_timeout(300)
        R.ok('fechou sem "Entendi": 1 de 3', s.evaluate("UNIFICA.vezes()") == 1)
        R.ok('...nao volta na mesma abertura', not espera(s, AVISO, 2))
        s.evaluate("UNIFICA._escondeu=Date.now()-31*60000; document.dispatchEvent(new Event('visibilitychange'))")
        R.ok('voltou ao app depois de 30 min: aparece de novo (2 de 3)', espera(s, AVISO, 5))
        s.wait_for_timeout(700); s.evaluate("UI.fechaFolha()"); s.wait_for_timeout(300)
        s.reload()
        R.ok('abriu de novo: 3a vez', espera(s, AVISO, 10))
        s.wait_for_timeout(700); s.evaluate("UI.fechaFolha()"); s.wait_for_timeout(300)
        R.ok('...e encerra depois da 3a', s.evaluate("[UNIFICA.vezes(), UNIFICA.feito(), S.cfg.unifV]") == [3, True, 3])
        nuvem = False
        for _ in range(20):
            if (A.fb.get('/usuarios/CHRIS/app/cfg') or {}).get('unifV') == 3:
                nuvem = True; break
            s.wait_for_timeout(250)
        R.ok('...tambem na nuvem (os outros aparelhos param junto)', nuvem)
        s.reload()
        R.ok('4a abertura: nao aparece mais', not espera(s, AVISO, 5))
        R.ok('sem erros de JavaScript', not s.erros, s.erros[:2])
    finally:
        A.fecha()
