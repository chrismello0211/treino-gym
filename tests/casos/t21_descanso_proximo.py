# -*- coding: utf-8 -*-
"""Aviso do fim do descanso (v11.46.3): depois da ultima serie de um aparelho ele chama o PROXIMO
exercicio (nao "proxima serie"); depois da ultima serie do treino nao ha descanso pra chamar nada."""
from base import Ambiente, semente, cfg_base, serie, ex_de_peso, AGORA

NOME = 'Descanso chama o proximo exercicio depois da ultima serie'
MARCA = "(([i,j,kg])=>{ const e=S.ativo.ex[i], s=e.series[j]; s.kg=kg; s.reps=8; ATIVO.marca(e, s); })"
ESTADO = "(()=>({on:document.getElementById('timerbar').classList.contains('on'), prox:DESC.prox, msg:DESC.msg()}))()"


def _ativo(ids, ss=None):
    ex = []
    for k, (e, n) in enumerate(zip(ids, (2, 2, 1))):
        item = {'exId': e, 'descanso': 90, 'notas': '', 'series': [serie('', '', ok=False) for _ in range(n)]}
        if ss and k < 2:
            item['ss'] = ss
        ex.append(item)
    return {'id': 'a1', 'titulo': 'Treino', 'inicio': AGORA - 900000, 'ex': ex}


def rodar(pw, R):
    ids = ex_de_peso(3)
    A = Ambiente(pw)
    try:
        p = A.celular(semente('ESPOSA', 'esposa', tg_cfg=cfg_base(prFantasma2=1), tg_ativo=_ativo(ids)))
        nomes = p.evaluate("(ids)=>ids.map(i=>BIB.porId[i].n)", ids)
        p.evaluate("UI.vai('ativo',null,false)"); p.wait_for_timeout(500)

        p.evaluate(MARCA, [0, 0, 40]); p.wait_for_timeout(300)
        st = p.evaluate(ESTADO)
        R.ok('serie no meio do aparelho: o descanso chama a proxima serie',
             st['on'] and st['prox']['tipo'] == 'serie' and st['msg'] == nomes[0] + ' — Bora pra próxima série!', st)

        p.evaluate(MARCA, [0, 1, 40]); p.wait_for_timeout(300)
        st = p.evaluate(ESTADO)
        R.ok('ultima serie do aparelho: o descanso chama o proximo exercicio',
             st['on'] and st['prox']['tipo'] == 'exercicio' and st['msg'] == 'Próximo exercício: ' + nomes[1], st)
        pl = p.evaluate("DESC.payload('x')")
        R.ok('...e o servidor recebe o texto pronto (e o "ex" que o servidor antigo usa)',
             pl['msg'] == 'Próximo exercício: ' + nomes[1] and pl['ex'] == ('Próximo: ' + nomes[1])[:80], pl)
        p.evaluate("DESC.fim=Date.now()-1000; DESC.tic()")
        R.ok('fim do descanso na tela tambem fala do proximo exercicio',
             p.evaluate("document.getElementById('toast').textContent") == 'Descanso concluído · próximo: ' + nomes[1])

        # pulou um aparelho: depois do ultimo, o descanso lembra do que ficou pra tras
        p.evaluate(MARCA, [2, 0, 40]); p.wait_for_timeout(300)
        st = p.evaluate(ESTADO)
        R.ok('aparelho pulado: o descanso chama o que ficou pra tras', st['on'] and st['msg'] == 'Próximo exercício: ' + nomes[1], st)

        p.evaluate(MARCA, [1, 0, 40]); p.evaluate(MARCA, [1, 1, 40]); p.wait_for_timeout(300)
        st = p.evaluate(ESTADO)
        R.ok('ultima serie do treino: sem descanso (nao ha proximo)', not st['on'], st)
        espera_toast = False
        for _ in range(30):
            if 'Última série do treino' in p.evaluate("document.getElementById('toast').textContent"):
                espera_toast = True; break
            p.wait_for_timeout(200)
        R.ok('...e avisa que e so finalizar (depois dos avisos de recorde)', espera_toast)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    A = Ambiente(pw)
    try:
        # supersérie (os 2 primeiros juntos): descanso so depois do 2o; a rodada seguinte volta pro 1o
        p = A.celular(semente('ESPOSA', 'esposa', tg_cfg=cfg_base(prFantasma2=1), tg_ativo=_ativo(ids, ss='g1')))
        nomes = p.evaluate("(ids)=>ids.map(i=>BIB.porId[i].n)", ids)
        p.evaluate("UI.vai('ativo',null,false)"); p.wait_for_timeout(500)
        p.evaluate(MARCA, [0, 0, 40]); p.wait_for_timeout(300)
        R.ok('supersérie: depois do 1o nao descansa', not p.evaluate(ESTADO)['on'])
        p.evaluate(MARCA, [1, 0, 40]); p.wait_for_timeout(300)
        st = p.evaluate(ESTADO)
        R.ok('...depois do 2o descansa e chama o 1o (proxima rodada)', st['on'] and st['msg'] == 'Próximo exercício: ' + nomes[0], st)
        p.evaluate(MARCA, [0, 1, 40]); p.evaluate(MARCA, [1, 1, 40]); p.wait_for_timeout(300)
        st = p.evaluate(ESTADO)
        R.ok('...e depois da ultima rodada chama o exercicio seguinte', st['on'] and st['msg'] == 'Próximo exercício: ' + nomes[2], st)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
