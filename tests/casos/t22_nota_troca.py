# -*- coding: utf-8 -*-
"""Trocar exercicio tira a nota do exercicio que saiu (v11.46.4; relato da Lais: a nota antiga ficava no
exercicio novo, que muitas vezes nao tinha nada a ver com ela). Vale no treino em andamento, no editor da
ficha e no duelo. Voltou pro exercicio de antes? A nota dele volta."""
import json
from base import Ambiente, semente, cfg_base, ex_de_peso, toca, espera, CATALOGO

TEMPO = next(x['id'] for x in CATALOGO if x.get('t') == 'tempo')

NOME = 'Trocar exercicio tira a nota do que saiu'
NOTA = '6–8 reps · 2 aquecimentos antes · pegada fechada'
NOTA_C = 'Última: drop set'


def _rotina(a, c):
    s = [{'tipo': 'N', 'kg': '', 'reps': '10'} for _ in range(3)]
    return {'r1': {'id': 'r1', 'titulo': 'Peito', 'pasta': 'P', 'ordem': 0, 'criado': 1, 'atualizado': 1,
                   'ex': [{'exId': a, 'descanso': 90, 'notas': NOTA, 'series': [dict(x) for x in s]},
                          {'exId': c, 'descanso': 90, 'notas': NOTA_C, 'series': [dict(x) for x in s]}]}}


def _botao_menu(nome):
    return "[...document.querySelectorAll('#main button')].find(b=>b.getAttribute('aria-label')===%s)" % json.dumps('Mais opções de ' + nome)


def _nota_na_tela(p, nome):
    return p.evaluate("(r)=>{ const t=[...document.querySelectorAll('#main textarea')].find(t=>t.getAttribute('aria-label')===r); return t? t.value : null; }", 'Notas de ' + nome)


def _troca(p, atual, novo):
    """Substitui pelo menu ⋯ > Substituir exercicio > busca > toca no exercicio (como a pessoa faz)."""
    toca(p, _botao_menu(atual), 600)
    toca(p, "[...document.querySelectorAll('#folha .menu-op')].find(b=>b.textContent.trim()==='Substituir exercício')", 700)
    p.evaluate("(n)=>{ const i=document.getElementById('pk-q'); i.value=n; i.dispatchEvent(new Event('input',{bubbles:true})); }", novo)
    p.wait_for_timeout(400)
    return toca(p, "[...document.querySelectorAll('#pk-lista .item')].find(it=>(it.querySelector('.b700')||{}).textContent===%s)" % json.dumps(novo), 900)


def rodar(pw, R):
    a, b, c = ex_de_peso(3)
    pastas = {'P': {'id': 'P', 'nome': 'Treinos', 'ordem': 0}}

    # ---------- treino em andamento
    A = Ambiente(pw)
    try:
        p = A.celular(semente('LAIS', 'lais', tg_cfg=cfg_base(prFantasma2=1), tg_rotinas=_rotina(a, c), tg_pastas=pastas))
        na, nb, nc = p.evaluate("(ids)=>ids.map(i=>BIB.porId[i].n)", [a, b, c])
        p.evaluate("ATIVO.comeca('r1')"); p.wait_for_timeout(700)
        R.ok('treino da ficha: o exercicio vem com a nota da ficha', _nota_na_tela(p, na) == NOTA, _nota_na_tela(p, na))
        ok = _troca(p, na, nb)
        st = p.evaluate("({id:S.ativo.ex[0].exId, nota:S.ativo.ex[0].notas})")
        R.ok('substituiu no treino: a nota do exercicio que saiu nao fica no novo', ok and st['id'] == b and st['nota'] == '', st)
        R.ok('...e a caixa de notas do novo aparece vazia', _nota_na_tela(p, nb) == '', _nota_na_tela(p, nb))
        _troca(p, nb, na)
        R.ok('voltou pro exercicio de antes: a nota dele volta', p.evaluate("S.ativo.ex[0].exId===%s && S.ativo.ex[0].notas===%s" % (json.dumps(a), json.dumps(NOTA))) and _nota_na_tela(p, na) == NOTA)
        # trocar rapido (aparelho ocupado) usa a mesma troca
        p.evaluate("(id)=>{ substituiExAtivo(S.ativo.ex[1], id); UI.refaz(); }", b); p.wait_for_timeout(300)
        R.ok('troca rapida tambem tira a nota (o segundo exercicio perde o "drop set" do outro)', p.evaluate("S.ativo.ex[1].exId===%s && S.ativo.ex[1].notas===''" % json.dumps(b)))
        p.evaluate("(id)=>{ substituiExAtivo(S.ativo.ex[1], id); UI.refaz(); }", c); p.wait_for_timeout(300)
        R.ok('...e devolve a nota quando volta', p.evaluate("S.ativo.ex[1].notas===%s" % json.dumps(NOTA_C)))
        # ja fez series: o exercicio se divide; o pedaco novo comeca sem nota e o feito continua com a dele
        p.evaluate("(()=>{ const e=S.ativo.ex[0], s=e.series[0]; s.kg=40; s.reps=10; ATIVO.marca(e, s); })()"); p.wait_for_timeout(400)
        _troca(p, na, nb)
        st = p.evaluate("S.ativo.ex.map(e=>({id:e.exId, nota:e.notas, feitas:e.series.filter(s=>s.ok).length}))")
        R.ok('com series feitas: o que foi feito fica com a nota e o pedaco novo comeca sem nota',
             st[0]['id'] == a and st[0]['nota'] == NOTA and st[0]['feitas'] == 1 and st[1]['id'] == b and st[1]['nota'] == '', st)
        # concluir e atualizar a ficha: o exercicio novo entra na ficha sem a nota do outro
        p.evaluate("(()=>{ const e=S.ativo.ex[1], s=e.series[0]; s.kg=30; s.reps=10; ATIVO.marca(e, s); })()"); p.wait_for_timeout(400)
        p.evaluate("DESC.para()"); p.wait_for_timeout(200)
        p.evaluate("ATIVO.concluir()"); p.wait_for_timeout(600)
        toca(p, "[...document.querySelectorAll('#folha button')].find(b=>b.textContent.trim()==='Concluir e salvar')", 1600)
        espera(p, "[...document.querySelectorAll('#folha button')].some(b=>b.textContent.trim()==='Atualizar ficha')", 4)
        toca(p, "[...document.querySelectorAll('#folha button')].find(b=>b.textContent.trim()==='Atualizar ficha')", 900)
        ficha = p.evaluate("S.rotinas.r1.ex.map(e=>({id:e.exId, nota:e.notas||''}))")
        salvo = p.evaluate("(()=>{ const t=Object.values(S.treinos).sort((x,y)=>y.inicio-x.inicio)[0]; return t.ex.map(e=>({id:e.exId, nota:e.notas||''})); })()")
        R.ok('ficha atualizada pelo treino: o exercicio novo entra sem a nota do outro (e o antigo mantem a dele)',
             any(x['id'] == b and x['nota'] == '' for x in ficha) and any(x['id'] == a and x['nota'] == NOTA for x in ficha), ficha)
        R.ok('no historico, o exercicio novo nao aparece com a nota do antigo', any(x['id'] == b and x['nota'] == '' for x in salvo), salvo)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---------- editor da ficha: sai a nota e a carga alvo; ficam series, tipos, reps e descanso
    A = Ambiente(pw)
    try:
        rot = _rotina(a, c)
        rot['r1']['ex'][0]['series'] = [{'tipo': 'W', 'kg': '20', 'reps': '12'}, {'tipo': 'N', 'kg': '60', 'reps': '10'}, {'tipo': 'D', 'kg': '50', 'reps': '8'}]
        rot['r1']['ex'][0]['un'] = 'lb'
        p = A.celular(semente('LAIS', 'lais', tg_cfg=cfg_base(prFantasma2=1), tg_rotinas=rot, tg_pastas=pastas))
        na, nb, nt = p.evaluate("(ids)=>ids.map(i=>BIB.porId[i].n)", [a, b, TEMPO])
        SER = "ROT.rasc.ex[0].series.map(s=>[s.tipo, String(s.kg), String(s.reps)])"
        p.evaluate("ROT.editor('r1')"); p.wait_for_timeout(800)
        R.ok('editor da ficha mostra a nota do exercicio', _nota_na_tela(p, na) == NOTA, _nota_na_tela(p, na))
        _troca(p, na, nb)
        R.ok('substituiu na ficha: o novo vem sem a nota do outro', p.evaluate("ROT.rasc.ex[0].exId===%s && ROT.rasc.ex[0].notas===''" % json.dumps(b)) and _nota_na_tela(p, nb) == '', _nota_na_tela(p, nb))
        st = p.evaluate(SER)
        R.ok('...sem a carga alvo do outro, mantendo series, tipos (aquecimento, drop) e repeticoes', st == [['W', '', '12'], ['N', '', '10'], ['D', '', '8']], st)
        R.ok('...e mantem o descanso, sem a unidade (lb) do outro aparelho', p.evaluate("ROT.rasc.ex[0].descanso===90 && !ROT.rasc.ex[0].un"))
        _troca(p, nb, na)
        R.ok('trocou de volta antes de salvar: a nota volta', p.evaluate("ROT.rasc.ex[0].exId===%s && ROT.rasc.ex[0].notas===%s" % (json.dumps(a), json.dumps(NOTA))) and _nota_na_tela(p, na) == NOTA)
        st = p.evaluate(SER)
        R.ok('...e a carga e a unidade dele tambem', st == [['W', '20', '12'], ['N', '60', '10'], ['D', '50', '8']] and p.evaluate("ROT.rasc.ex[0].un==='lb'"), st)
        _troca(p, na, nt)
        st = p.evaluate(SER)
        R.ok('trocou por exercicio de tempo: as repeticoes viram o tempo padrao (10 reps nao viram 10 segundos)', st == [['W', '', '40'], ['N', '', '40'], ['D', '', '40']], st)
        _troca(p, nt, na)
        st = p.evaluate(SER)
        R.ok('...e voltando, as repeticoes e a carga de antes voltam', st == [['W', '20', '12'], ['N', '60', '10'], ['D', '50', '8']], st)
        _troca(p, na, nb)
        toca(p, "[...document.querySelectorAll('#topo-in button')].find(b=>b.textContent.trim()==='Salvar')", 900)
        R.ok('ficha salva com o exercicio novo, sem a nota e sem a carga do outro', p.evaluate("S.rotinas.r1.ex[0].exId===%s && S.rotinas.r1.ex[0].notas==='' && S.rotinas.r1.ex[0].series.every(s=>s.kg==='') && S.rotinas.r1.ex[0].series.map(s=>s.reps).join()==='12,10,8'" % json.dumps(b)))
        espera(p, "!(S.fila||[]).some(f=>/rotinas\\/r1/.test(f.path))", 6)
        nuvem = A.fb.get('/usuarios/LAIS/rotinas/r1') or {}
        e0 = (nuvem.get('ex') or [{}])[0]
        R.ok('...e a nuvem recebe a ficha assim', e0.get('notas', '') == '' and e0.get('exId') == b and all(x.get('kg', '') == '' for x in e0.get('series', [])), e0)
        R.ok('a outra nota da ficha continua la', p.evaluate("S.rotinas.r1.ex[1].notas===%s" % json.dumps(NOTA_C)))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---------- duelo: a nota da ficha so volta pro exercicio dela
    A = Ambiente(pw)
    try:
        # d1: formato novo (texto em m, de que exercicio e' cada nota em mx); d2: duelo de antes da v11.46.4 (so o texto)
        notas = {'d1': {'m': {'k1': NOTA, 'k2': NOTA_C}, 'mx': {'k1': a, 'k2': c}, 'ts': 1},
                 'd2': {'m': {'k1': 'nota antiga', 'k2': 'outra antiga'}, 'ts': 1}}
        p = A.celular(semente('LAIS', 'lais', tg_cfg=cfg_base(prFantasma2=1), tg_dueloNotas=notas))
        d1 = {'id': 'd1', 'por': 'LAIS', 'titulo': 'Peito', 'j': {},
              'ex': {'k1': {'exId': a, 'n': 2, 'o': 0}, 'k2': {'exId': b, 'n': 2, 'o': 1, 'trPor': 'OUTRA'}}}
        p.evaluate("(d)=>DUELO.comeca(d)", d1); p.wait_for_timeout(600)
        st = p.evaluate("S.ativo.ex.map(e=>({id:e.exId, nota:e.notas}))")
        R.ok('duelo: o exercicio da ficha recebe a nota dele', st[0] == {'id': a, 'nota': NOTA}, st)
        R.ok('duelo: exercicio que alguem ja trocou na sala nao recebe a nota do antigo', st[1] == {'id': b, 'nota': ''}, st)
        p.evaluate("S.ativo=null; salva('ativo')")
        d2 = {'id': 'd2', 'por': 'LAIS', 'titulo': 'Peito', 'j': {},
              'ex': {'k1': {'exId': a, 'n': 2, 'o': 0}, 'k2': {'exId': b, 'n': 2, 'o': 1, 'trPor': 'OUTRA'}}}
        p.evaluate("(d)=>DUELO.comeca(d)", d2); p.wait_for_timeout(600)
        st = p.evaluate("S.ativo.ex.map(e=>({id:e.exId, nota:e.notas}))")
        R.ok('duelo criado antes desta versao: a nota so vai pra quem ninguem trocou', st[0]['nota'] == 'nota antiga' and st[1]['nota'] == '', st)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
