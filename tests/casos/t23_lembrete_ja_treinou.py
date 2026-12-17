# -*- coding: utf-8 -*-
"""Lembrete de treino nao toca em quem ja treinou no dia (v11.46.4; relato da Mari: concluiu o treino as 9h35,
fechou o app logo depois e o lembrete das 15h tocou). O "ja treinou hoje" agora vale desde o COMECO do treino,
sai na hora (sem esperar) e passa na frente da fila; descartar o treino devolve o lembrete."""
import json, subprocess, time
from base import Ambiente, semente, cfg_base, treino, serie, ex_de_peso, toca, espera, RAIZ, AGORA, DIA

NOME = 'Lembrete nao toca em quem ja treinou no dia'
DECIDE = r"""
const {decide}=require(process.argv[1]);
process.stdout.write(JSON.stringify(decide(Number(process.argv[3]), JSON.parse(process.argv[2])).map(m=>m.tipo)));
"""


def _decide(estado, ms):
    r = subprocess.run(['node', '-e', DECIDE, str(RAIZ / 'functions' / 'lembretes-logica.js'), json.dumps(estado), str(ms)],
                       capture_output=True, text=True, timeout=60)
    return json.loads(r.stdout) if r.returncode == 0 else ['erro: ' + r.stderr[:160]]


def _espera_fb(p, A, caminho, valor, seg=6):
    # espera pelo navegador (wait_for_timeout): com time.sleep o Playwright nao atende o Firebase falso
    t0 = time.time()
    while time.time() - t0 < seg:
        if A.fb.get(caminho) == valor:
            return round(time.time() - t0, 2)
        p.wait_for_timeout(100)
    return None


def _puts(A, caminho):
    return sum(1 for g in A.fb.gravacoes if g[0] == 'PUT' and g[1] == caminho and g[2] == 200)


def rodar(pw, R):
    ids = ex_de_peso(1)
    lemb = {'treino': {'on': True, 'dias': [0, 1, 2, 3, 4, 5, 6], 'hora': '20:00'}, 'resumo': {'on': True}}
    tr = {'t1': treino('t1', 1, 'Pernas', [(ids[0], [serie(40, 10)])], volume=400, recordes=0),
          # relogio errado / data digitada errada: um treino "no futuro" nao pode prender o ultimo dia
          'tf': treino('tf', -3, 'Futuro', [(ids[0], [serie(40, 10)])], volume=400, recordes=0)}
    rot = {'r1': {'id': 'r1', 'titulo': 'Peito', 'pasta': 'P', 'ordem': 0, 'criado': 1, 'atualizado': 1,
                  'ex': [{'exId': ids[0], 'descanso': 60, 'notas': '', 'series': [{'tipo': 'N', 'kg': '', 'reps': '10'} for _ in range(3)]}]}}
    A = Ambiente(pw)
    try:
        p = A.celular(semente('MARI', 'mari', tg_cfg=cfg_base(prFantasma2=1, lemb=lemb), tg_treinos=tr, tg_rotinas=rot,
                              tg_pastas={'P': {'id': 'P', 'nome': 'Treinos', 'ordem': 0}}))
        ontem = p.evaluate("(ms)=>LEMB.dia(ms)", tr['t1']['inicio'])
        hoje = p.evaluate("LEMB.dia(Date.now())")
        alvo = p.evaluate("(()=>{ const d=new Date(); d.setHours(20,0,0,0); return d.getTime(); })()")
        t = _espera_fb(p, A, '/lembretes/MARI/ultimoDia', ontem, 8)
        R.ok('abertura: o servidor recebe o dia do ultimo treino (o treino com data no futuro nao conta)', t is not None, A.fb.get('/lembretes/MARI'))
        R.ok('...e, sem treino hoje, o lembrete das 20h tocaria', _decide(A.fb.get('/lembretes/MARI'), alvo) == ['lembrete'])

        cfg0 = _puts(A, '/lembretes/MARI/treino')
        p.evaluate("ATIVO.comeca('r1')")
        t = _espera_fb(p, A, '/lembretes/MARI/ultimoDia', hoje, 6)
        R.ok('comecou o treino: o servidor ja sabe que hoje teve treino, sem esperar concluir', t is not None and t < 2.5, t)
        R.ok('...manda so o "ultimo dia" (nao reenvia a configuracao)', _puts(A, '/lembretes/MARI/treino') == cfg0)
        R.ok('...e o servidor nao manda o lembrete de hoje', _decide(A.fb.get('/lembretes/MARI'), alvo) == [], _decide(A.fb.get('/lembretes/MARI'), alvo))

        p.evaluate("ATIVO.descarta()"); p.wait_for_timeout(500)
        toca(p, "[...document.querySelectorAll('#folha button')].find(b=>b.textContent.trim()==='Descartar treino')", 600)
        t = _espera_fb(p, A, '/lembretes/MARI/ultimoDia', ontem, 6)
        R.ok('descartou o treino: o lembrete volta a valer (ainda nao treinou hoje)', t is not None and _decide(A.fb.get('/lembretes/MARI'), alvo) == ['lembrete'], A.fb.get('/lembretes/MARI/ultimoDia'))

        p.evaluate("ATIVO.comeca('r1')")
        R.ok('comecou de novo: hoje outra vez', _espera_fb(p, A, '/lembretes/MARI/ultimoDia', hoje, 6) is not None)
        p.evaluate("(()=>{ const e=S.ativo.ex[0], s=e.series[0]; s.kg=40; s.reps=10; ATIVO.marca(e, s); })()"); p.wait_for_timeout(400)
        p.evaluate("DESC.para()")
        tid = p.evaluate("S.ativo.id")
        ini = len(A.fb.gravacoes)
        p.evaluate("ATIVO.concluir()"); p.wait_for_timeout(600)
        toca(p, "[...document.querySelectorAll('#folha button')].find(b=>b.textContent.trim()==='Concluir e salvar')", 900)
        n = p.evaluate("LEMB.payload().semana.n")
        espera(p, "!(S.fila||[]).length", 8)
        sem = (A.fb.get('/lembretes/MARI/semana') or {}).get('n')
        gs = [g[1] for g in A.fb.gravacoes[ini:] if g[0] == 'PUT' and g[2] == 200]
        i_sem = gs.index('/lembretes/MARI/semana') if '/lembretes/MARI/semana' in gs else None
        i_tr = gs.index('/usuarios/MARI/treinos/' + tid) if ('/usuarios/MARI/treinos/' + tid) in gs else None
        R.ok('concluiu: os numeros da semana chegam na hora', sem == n, (sem, n))
        R.ok('...e o cantinho do lembrete passa na frente do treino na fila (sao poucos bytes)', i_sem is not None and i_tr is not None and i_sem < i_tr, gs[:8])
        R.ok('...e o dia continua hoje (o servidor nao avisa mais hoje)', A.fb.get('/lembretes/MARI/ultimoDia') == hoje and _decide(A.fb.get('/lembretes/MARI'), alvo) == [])
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
