# -*- coding: utf-8 -*-
"""Resumo da semana: abre pela notificacao (app aberto ou fechado), sozinho uma vez por semana e pelo Perfil."""
from base import Ambiente, semente, cfg_base, ex_de_peso, toca, AGORA

NOME = 'Resumo da semana no app'
ABERTO = "(()=>{ const f=document.getElementById('folha'); return f.classList.contains('on') && /Resumo da semana/.test(f.textContent); })()"
CRIA = """(ex)=>{ const D=86400000, u=RESUMO.ultima(), p=u-7*D;
  const t=(id,ini,vol,rec)=>({id, titulo:'Treino', inicio:ini, fim:ini+3600000, atualizado:1, volume:vol, recordes:rec, series:3,
    ex:[{exId:ex, series:[{tipo:'N',kg:50,reps:10,ok:true},{tipo:'N',kg:50,reps:10,ok:true}]}]});
  S.treinos={ a:t('a', u+D+10*3600000, 3000, 1), b:t('b', u+3*D+10*3600000, 2000, 0), c:t('c', p+2*D+10*3600000, 4000, 0) };
  salva('treinos'); return true; }"""


def rodar(pw, R):
    ex = ex_de_peso(1)[0]
    cfg = cfg_base(lemb={'treino': {'on': False, 'dias': [1], 'hora': '18:00'}, 'resumo': {'on': True}})
    A = Ambiente(pw)
    try:
        p = A.celular(semente('CHRIS', tg_cfg=cfg))
        p.evaluate(CRIA, ex); p.reload(); p.wait_for_timeout(4800)
        R.ok('primeira abertura da semana: o resumo aparece sozinho', p.evaluate(ABERTO))
        txt = p.evaluate("document.getElementById('folha').textContent")
        R.ok('...com os numeros da semana passada (2 treinos, 5.000 kg) e a comparacao com a anterior', 'Treinos2' in txt.replace(' ', '') and '5.000 kg' in txt and '↑ 100% vs semana anterior' in txt and '↑ 25% vs semana anterior' in txt, txt[:220])
        R.ok('...e os dias treinados marcados', p.evaluate("document.querySelectorAll('#folha .rs-dia.on').length") == 2)
        p.evaluate("UI.fechaFolha()")
        # ajustes mais novos na nuvem, de um aparelho que ainda nao tinha visto o resumo
        A.fb.put('/usuarios/CHRIS/app/cfg', dict(cfg, atualizado=AGORA + 10 ** 7, resumoVisto=''))
        p.reload(); p.wait_for_timeout(4800)
        R.ok('reabrir o app nao mostra de novo (nem com ajustes antigos da nuvem)', not p.evaluate(ABERTO))
        # notificacao tocada com o app aberto
        p.evaluate("navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{tipo:'notifClick', data:{tipo:'resumo', url:'./#resumo'}}}))"); p.wait_for_timeout(700)
        R.ok('tocar na notificacao com o app aberto abre o resumo', p.evaluate(ABERTO))
        p.evaluate("UI.fechaFolha()"); p.wait_for_timeout(300)
        # notificacao tocada com o app fechado: o app abre com #resumo
        p.goto('about:blank'); p.goto(A.srv.url + '/index.html#resumo'); p.wait_for_timeout(4800)   # app fechado: carrega do zero
        R.ok('tocar na notificacao com o app fechado abre o resumo', p.evaluate(ABERTO) and p.evaluate("location.hash") == '')
        p.evaluate("UI.fechaFolha(); UI.vai('perfil')"); p.wait_for_timeout(600)
        toca(p, "[...document.querySelectorAll('#main button')].find(b=>/Resumo da semana/.test(b.textContent))", 700)
        R.ok('o Perfil tem o botao do resumo', p.evaluate(ABERTO))
        R.ok('a seta pra frente fica desligada na ultima semana fechada', p.evaluate("document.querySelector('#folha button[aria-label=\"Semana seguinte\"]').disabled"))
        toca(p, "document.querySelector('#folha button[aria-label=\"Semana anterior\"]')", 500)
        R.ok('a seta pra tras mostra a semana anterior (1 treino, 4.000 kg)', '4.000 kg' in p.evaluate("document.getElementById('folha').textContent"))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
    A = Ambiente(pw)
    try:
        q = A.celular(semente('NOVO', tg_cfg=cfg_base()))
        q.evaluate(CRIA, ex); q.reload(); q.wait_for_timeout(4800)
        R.ok('quem nao ligou o resumo semanal nao ve nada sozinho', not q.evaluate(ABERTO))
    finally:
        A.fecha()
