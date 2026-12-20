# -*- coding: utf-8 -*-
"""Assistente de ficha (v11.47): mesmo metodo das fichas feitas a mao (volume semanal por nivel, ate 2 prioridades,
~11 series por musculo no treino, compostos antes, 1 aquecimento, falha/drop nos isolados, cardio no fim), perguntas
com "por que isso importa" e estudos, relatorio completo, historico da pessoa (inclusive personalizados), lesoes,
troca de exercicio e gravacao. Respostas salvas no formato antigo continuam funcionando."""
import json
from base import Ambiente, semente, cfg_base, treino, serie, toca, espera

NOME = 'Assistente de ficha: metodo, explicacao e estudos'
CUSTOM = {'id': 'custom__mlateral1', 'n': 'Elevação lateral no MultiFlight', 'g': 'ombros', 'e': 'maquina', 't': 'peso_reps', 'custom': True}


def _bt(titulo):
    return ("[...document.querySelectorAll('#main button')].find(b=>{ const t=b.querySelector('.b700'); "
            "return t && t.textContent.trim().indexOf(%s)===0; })" % json.dumps(titulo))


def _txt(texto):
    return "[...document.querySelectorAll('#main button')].find(b=>b.textContent.trim()===%s)" % json.dumps(texto)


def _main(p):
    return p.evaluate("document.querySelector('#main').innerText")


def _invariantes(p, casos):
    """Roda o motor no app de verdade (catalogo carregado) e devolve os problemas duros."""
    return p.evaluate("""(casos)=>{ const out=[];
      casos.forEach((r,i)=>{ ASSIST.semente(100+i); let f; try{ f=ASSIST.monta(r); }catch(e){ out.push('erro '+e.message); return; }
        if(f.rotinas.length!==r.dias) out.push('treinos '+f.rotinas.length);
        f.rotinas.forEach(rot=>{ const ids=rot.ex.map(e=>e.exId); if(new Set(ids).size!==ids.length) out.push('repetido '+rot.titulo);
          if(rot.ex.filter(e=>!e.cardio).length<3) out.push('curto '+rot.titulo);
          rot.ex.forEach((e,j)=>{ const x=BIB.porId[e.exId]; if(!x||x.oc) out.push('invisivel '+e.exId); if(EX_ALIAS[e.exId]) out.push('alias '+e.exId);
            if(!e.notas || /undefined|null|NaN/.test(e.notas+rot.titulo)) out.push('texto '+e.notas);
            ASSIST.series(e).forEach((s,k)=>{ if(s.tipo==='W' && (j||k)) out.push('aquecimento fora do 1o '+rot.titulo); });
            if(e.cardio && (j!==rot.ex.length-1 || x.t!=='tempo')) out.push('cardio fora do fim');
            (r.lesoes||[]).forEach(l=>{ if((e.fl||'').indexOf(ASSIST_LES[l].evita)>=0) out.push('lesao '+l+' '+e.exId); }); }); });
        ASSIST.checa(f).forEach(c=>{ if(!c.ok && ['teto','aquec','repetido','tempo','lesao'].indexOf(c.k)>=0) out.push(c.k+': '+c.txt); });
      }); ASSIST.semente(null); return out; }""", casos)


def _na_nuvem(p, A, fim, seg=8):
    for _ in range(seg * 10):
        if any(g[1].endswith(fim) and g[2] == 200 for g in A.fb.gravacoes):
            return True
        p.wait_for_timeout(100)
    return False


def rodar(pw, R):
    puxada, supino = 'costas__puxada-alta', 'peito__supino'
    hist = {}
    for i in range(6):
        hist['h%d' % i] = treino('h%d' % i, 3 + i * 4, 'Treino', [(CUSTOM['id'], [serie(30, 12), serie(30, 12)]), (puxada, [serie(50, 10)])])
    rot = {'r0': {'id': 'r0', 'titulo': 'Antiga', 'pasta': 'P', 'ordem': 0, 'criado': 1, 'atualizado': 1,
                  'ex': [{'exId': supino, 'descanso': 90, 'notas': '', 'series': [{'tipo': 'N', 'kg': '', 'reps': '10'} for _ in range(3)]}]}}
    A = Ambiente(pw)
    try:
        p = A.celular(semente('LAIS', 'lais', tg_cfg=cfg_base(prFantasma2=1), tg_treinos=hist, tg_rotinas=rot,
                              tg_custom={CUSTOM['id']: CUSTOM}, tg_pastas={'P': {'id': 'P', 'nome': 'Treinos', 'ordem': 0}}))
        p.evaluate("ASSIST.abre()"); p.wait_for_timeout(500)
        R.ok('abertura explica o metodo (perguntas, estudos, revisao)', all(t in _main(p) for t in ['8 perguntas', 'Baseada em estudos', 'Revisada automaticamente']))
        toca(p, _txt('Começar'))
        # objetivo + por que isso importa + estudo
        R.ok('cada pergunta mostra "por que isso importa" com o estudo', 'Por que isso importa' in _main(p) and p.evaluate("!!document.querySelector('#main .ass-ref')"))
        toca(p, "document.querySelector('#main .ass-ref')", 600)
        folha = p.evaluate("(()=>{ const f=document.querySelector('#folha'); const a=f.querySelector('a[href^=\"https://doi.org/10.\"]'); return {on:f.classList.contains('on'), txt:f.innerText, link:a? a.href : null, alvo:a? a.target : null}; })()")
        R.ok('tocar no estudo abre a ficha dele: achado, como a ficha usa e link do DOI', folha['on'] and 'O que encontraram' in folha['txt'] and 'Como a ficha usa isso' in folha['txt'] and folha['link'] and folha['alvo'] == '_blank', folha)
        p.evaluate("UI.fechaFolha()"); p.wait_for_timeout(300)
        R.ok('sem escolher, nao avanca', p.evaluate("(()=>{ const b=%s; return b && b.getAttribute('aria-disabled')==='true'; })()" % _txt('Continuar')))
        toca(p, _bt('Ganhar músculo')); toca(p, _txt('Continuar'))
        R.ok('nivel mostra a faixa de series por semana', 'séries por músculo na semana' in _main(p))
        toca(p, _bt('Intermediário')); toca(p, _txt('Continuar'))
        R.ok('dias: 2 a 6, com a divisao de cada um', all(t in _main(p) for t in ['2 dias', '3 dias', '4 dias', '5 dias', '6 dias', 'Push, pull e legs']))
        toca(p, _bt('5 dias')); toca(p, _txt('Continuar'))
        toca(p, _bt('Glúteos')); toca(p, _bt('Costas')); toca(p, _bt('Peito'))
        R.ok('prioridades: ate 2 (a 3a nao entra)', p.evaluate("JSON.stringify(ASSIST.resp.prioridades)") == '["gluteos","costas"]', p.evaluate("ASSIST.resp.prioridades"))
        R.ok('...e avisa como fica a divisao de 5 dias', 'a ficha terá 3 treinos de perna e 2 de cima' in _main(p))
        toca(p, _txt('Continuar'))
        R.ok('tempo: marca a menor duracao que ja fecha o volume e mostra quantos exercicios cabem', 'Já fecha o volume' in _main(p) and 'exercícios' in _main(p) and 'já fecha a faixa' in _main(p))
        toca(p, _bt('60 minutos')); toca(p, _txt('Continuar'))
        R.ok('local: oferece priorizar o que a pessoa ja faz (com os personalizados)', 'Priorizar o que eu já faço' in _main(p) and 'personalizados' in _main(p))
        toca(p, _bt('Academia completa')); toca(p, _txt('Continuar'))
        toca(p, _bt('Ombro'))
        R.ok('lesao: diz quantos exercicios saem e lembra de procurar um profissional', 'fica' in _main(p) and 'de fora' in _main(p) and 'fisioterapeuta' in _main(p))
        toca(p, _txt('Continuar'))
        toca(p, _bt('Sim, no fim do treino')); toca(p, _txt('Variar (recomendado)')); toca(p, _txt('20 min'))
        R.ok('cardio: aparelho e minutos, com a explicacao de usar bike nos dias de perna', 'Bike nos dias de perna' in _main(p) and p.evaluate("ASSIST.resp.cardioMin")==20)
        toca(p, _txt('Gerar minha ficha ✨'), 400)
        g = _main(p)
        R.ok('tela "montando" mostra os passos de verdade (divisao, lesao, revisao)', 'Upper/Lower 5x' in g and 'Poupando ombro' in g and 'Revisão automática' in g, g[:300])
        espera(p, "!ASSIST.gerando && !!document.querySelector('#main .ass-vol')", 12)
        tela = _main(p)
        R.ok('relatorio: volume por musculo, checagem, como foi montada, previa e referencias',
             all(t in tela for t in ['Volume semanal por músculo', 'Checagem final', 'Como a ficha foi montada', 'Prévia dos treinos', 'Referências']))
        f = p.evaluate("""(()=>{ const f=ASSIST.ficha; return {div:f.div, nome:f.nome, n:f.rotinas.length,
            ombro:f.rotinas.some(r=>r.ex.some(e=>(e.fl||'').indexOf('O')>=0)),
            custom:f.rotinas.some(r=>r.ex.some(e=>e.exId===%s)),
            cardio:f.rotinas.map(r=>{ const c=r.ex[r.ex.length-1]; return c.cardio? c.ap+':'+c.min : null; }),
            chk:ASSIST.checa(f).map(c=>c.k+':'+c.ok), secoes:ASSIST.secoes(f).map(s=>s.t)}; })()""" % json.dumps(CUSTOM['id']))
        R.ok('gluteos + costas com 5 dias: 3 treinos de perna (Foco Inferior)', f['div'] == 'ul5i' and f['nome'] == 'Upper/Lower 5x · Foco Inferior' and f['n'] == 5, f)
        R.ok('lesao no ombro: nenhum exercicio que carrega o ombro', not f['ombro'])
        R.ok('o personalizado que a pessoa ja faz entrou na ficha', f['custom'], f)
        R.ok('...e aparece marcado na previa', 'VOCÊ JÁ FAZ' in tela)
        R.ok('cardio de 20 min no fim de todos: bike nos dias de perna, esteira ou escada nos de cima',
             all(c and c.endswith(':20') for c in f['cardio']) and f['cardio'][0].startswith('bike') and f['cardio'][1].split(':')[0] in ('esteira', 'escada'), f['cardio'])
        R.ok('checagem final toda ok (frequencia, ~11 por treino, faixa, aquecimento, tempo, repeticao, lesao)', all(c.endswith(':true') for c in f['chk']), f['chk'])
        R.ok('relatorio explica divisao, volume, series por treino, intensidade, descanso, cardio, lesoes, historico e progressao',
             all(any(s.startswith(t) for s in f['secoes']) for t in ['Divisão', 'Volume semanal', 'Séries por treino', 'Intensidade', 'Repetições', 'Descanso', 'Ordem', 'Cardio', 'Lesões', 'O que você já faz', 'Como progredir']), f['secoes'])
        # trocar exercicio: mesmo papel, sem repetir no treino, nota nova
        antes = p.evaluate("(()=>{ const e=ASSIST.ficha.rotinas[0].ex[1]; return {id:e.exId, papel:e.papel, nota:e.notas}; })()")
        toca(p, "[...document.querySelectorAll('#main .ass-rot')][0].querySelectorAll('.ass-ex')[1].querySelector('button')", 500)
        depois = p.evaluate("(()=>{ const r=ASSIST.ficha.rotinas[0], e=r.ex[1]; return {id:e.exId, papel:e.papel, nota:e.notas, ids:r.ex.map(x=>x.exId)}; })()")
        R.ok('⇄ troca por outro exercicio do mesmo papel, sem repetir no treino', depois['id'] != antes['id'] and depois['papel'] == antes['papel'] and len(set(depois['ids'])) == len(depois['ids']), (antes, depois))
        R.ok('...e a nota acompanha o exercicio novo (mesma faixa de reps, dica nova)', depois['nota'] != antes['nota'] and depois['nota'].split(' reps')[0] == antes['nota'].split(' reps')[0], (antes['nota'], depois['nota']))
        # salvar
        n0 = p.evaluate("Object.keys(S.rotinas).length")
        toca(p, _txt('Salvar ficha nas minhas rotinas'), 900)
        s = p.evaluate("""(()=>{ const ps=Object.values(S.pastas).filter(x=>x.nome==='Upper/Lower 5x · Foco Inferior'); const pa=ps[0]||{};
            const rs=Object.values(S.rotinas).filter(r=>r.pasta===pa.id).sort((a,b)=>a.ordem-b.ordem);
            return {pastas:ps.length, topo:pa.ordem<Math.min(...Object.values(S.pastas).filter(x=>x!==pa).map(x=>x.ordem||0)), aberta:pa.aberta,
              n:rs.length, ordens:rs.map(r=>r.ordem), titulos:rs.map(r=>r.titulo),
              w:rs.every(r=>r.ex.every((e,i)=>e.series.every((q,j)=>q.tipo!=='W' || (i===0 && j===0)))),
              cardio:rs.every(r=>{ const c=r.ex[r.ex.length-1]; return BIB.ex(c.exId).t==='tempo' && c.series.length===1 && c.series[0].reps==='1200'; }),
              notas:rs.every(r=>r.ex.every(e=>e.notas && e.notas.length<=300)),
              f:rs.some(r=>r.ex.some(e=>e.series.some(q=>q.tipo==='F'))), d:rs.some(r=>r.ex.some(e=>e.series.some(q=>q.tipo==='D'))),
              top:rs.some(r=>r.ex.some(e=>/série a mais pesada/.test(e.notas))),
              pid:pa.id, rids:rs.map(r=>r.id),
              folha:document.querySelector('#folha').classList.contains('on') && document.querySelector('#folha').innerText.indexOf('Como evoluir')>=0,
              resp:S.cfg.assistResp}; })()""")
        R.ok('salvar: 1 pasta no topo, aberta, com 5 rotinas em ordem', s['pastas'] == 1 and s['topo'] and s['aberta'] and s['n'] == 5 and s['ordens'] == [0, 1, 2, 3, 4], s)
        R.ok('...titulos numerados com os musculos do dia', all(t.startswith(str(i + 1) + ' · ') and ' — ' in t for i, t in enumerate(s['titulos'])), s['titulos'])
        R.ok('...aquecimento so no 1o exercicio, cardio de 20 min no fim, notas em tudo', s['w'] and s['cardio'] and s['notas'])
        R.ok('...intermediario: isolados com a ultima ate a falha, sem drop set nem serie mais pesada (instrucao simples)', s['f'] and not s['d'] and not s['top'], s)
        nuvem = espera(p, "true", 0.1) and all(_na_nuvem(p, A, c) for c in ['/pastas/' + s['pid']] + ['/rotinas/' + i for i in s['rids']])
        R.ok('...vai pra nuvem (pasta + 5 rotinas) e abre as dicas de progressao', nuvem and s['folha'], [g for g in A.fb.gravacoes if 'rotinas' in g[1] or 'pastas' in g[1]][:3])
        R.ok('...e guarda as respostas no formato novo', s['resp'] and s['resp'].get('prioridades') == ['gluteos', 'costas'] and s['resp'].get('lesoes') == ['ombro'] and s['resp'].get('cardio') is True, s['resp'])
        R.ok('as rotinas antigas continuam la', p.evaluate("Object.keys(S.rotinas).length") == n0 + 5 and p.evaluate("!!S.rotinas.r0"))
        p.evaluate("UI.fechaFolha()"); p.wait_for_timeout(300)
        # o motor no app de verdade: varias combinacoes sem erro duro
        casos = []
        for d in (2, 3, 4, 5, 6):
            for loc in ('academia', 'basica', 'casa', 'corpo'):
                casos.append({'objetivo': ['hipertrofia', 'gordura', 'forca', 'manter'][d % 4], 'nivel': ['iniciante', 'intermediario', 'avancado'][len(casos) % 3],
                              'dias': d, 'duracao': [30, 45, 60, 75][len(casos) % 4], 'local': loc, 'prioridades': [[], ['bracos'], ['pernas', 'ombros']][len(casos) % 3],
                              'lesoes': [[], ['joelho'], ['lombar', 'ombro']][len(casos) % 3], 'cardio': len(casos) % 2 == 0, 'cardioAp': 'variar', 'cardioMin': 15})
        ruins = _invariantes(p, casos)
        R.ok('%d combinacoes (2 a 6 dias, 4 locais, niveis, lesoes, prioridades) sem erro duro' % len(casos), not ruins, ruins[:4])
        faixa = p.evaluate("""(()=>{ const out=[]; [3,4,5,6].forEach(d=>['academia','basica'].forEach(l=>{ ASSIST.semente(d);
            const f=ASSIST.monta({objetivo:'hipertrofia', nivel:'intermediario', dias:d, duracao:60, local:l, prioridades:[], lesoes:[], cardio:false});
            ASSIST.checa(f).forEach(c=>{ if(!c.ok) out.push(d+'d '+l+': '+c.txt); }); })); ASSIST.semente(null); return out; })()""")
        R.ok('3 a 6 dias, 60 min, intermediario: volume de todos os musculos dentro da faixa', not faixa, faixa[:3])
        ui = p.evaluate("""(()=>{ ASSIST.semente(3); const f=ASSIST.monta({objetivo:'hipertrofia', nivel:'intermediario', dias:5, duracao:45, local:'academia', prioridades:[], lesoes:[], cardio:true, cardioAp:'variar', cardioMin:15});
            ASSIST.semente(null); const ap=f.rotinas.map(r=>r.ex[r.ex.length-1].ap);
            return {div:f.div, ap, princ:f.rotinas.map(r=>{ const e=r.ex[0]; return ASSIST_PAPEL[e.papel][1] && e.w && e.descanso===120; }),
              teto:Math.max(...ASSIST.conta(f.rotinas).ses.map(s=>Math.max(...Object.keys(s).filter(m=>m!=='ombro_ant').map(m=>s[m]))))}; })()""")
        R.ok('5 dias sem prioridade: foco superior como a ficha da Lais (bike nos de perna, escada antes de outro dia de cima)',
             ui['div'] == 'ul5s' and ui['ap'] == ['esteira', 'bike', 'esteira', 'bike', 'escada'], ui)
        R.ok('...todo treino abre com um composto, aquecimento e 2 min de descanso, e nenhum musculo passa de 11 series', all(ui['princ']) and ui['teto'] <= 11, ui)
        niv = p.evaluate("""(()=>{ const out={}; ['iniciante','intermediario','avancado'].forEach(n=>{ ASSIST.semente(9);
            const f=ASSIST.monta({objetivo:'hipertrofia', nivel:n, dias:4, duracao:60, local:'academia', prioridades:[], lesoes:[], cardio:false});
            const ex=[].concat(...f.rotinas.map(r=>r.ex)), sr=[].concat(...ex.map(e=>ASSIST.series(e)));
            out[n]={f:sr.some(q=>q.tipo==='F'), d:sr.some(q=>q.tipo==='D'), top:ex.some(e=>/série a mais pesada/.test(e.notas)), jargao:ex.some(e=>/escápula|coluna neutra|dorsal|alongamento\\)/.test(e.notas))}; });
            ASSIST.semente(null); return out; })()""")
        R.ok('iniciante: sem falha, sem drop set e sem serie mais pesada', not niv['iniciante']['f'] and not niv['iniciante']['d'] and not niv['iniciante']['top'], niv)
        R.ok('intermediario: so "ultima ate a falha" (nada de drop set ou serie mais pesada)', niv['intermediario']['f'] and not niv['intermediario']['d'] and not niv['intermediario']['top'], niv)
        R.ok('avancado: falha, drop set e 1a serie mais pesada', niv['avancado']['f'] and niv['avancado']['d'] and niv['avancado']['top'], niv)
        R.ok('dicas em linguagem simples (sem escapula, coluna neutra, dorsal)', not any(v['jargao'] for v in niv.values()), niv)
        # troca rapida no treino continua sugerindo os classicos (agora da base do assistente)
        p.evaluate("ATIVO.comeca('r0')"); p.wait_for_timeout(600)
        p.evaluate("trocaRapida(S.ativo.ex[0])"); p.wait_for_timeout(500)
        alt = p.evaluate("[...document.querySelectorAll('#folha .menu-op')].map(b=>b.innerText.split('\\n')[0]).slice(0,3)")
        R.ok('troca rapida no treino continua listando alternativas (classicos primeiro)', len(alt) >= 3, alt)
        p.evaluate("UI.fechaFolha()")
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---------- respostas salvas no formato de antes (v11.46): continuam gerando
    velho = {'objetivo': 'hipertrofia', 'dias': 2, 'foco': 'biceps', 'cardio': 'fim', 'local': 'casa', 'duracao': 45, 'nivel': 'iniciante'}
    A = Ambiente(pw)
    try:
        p = A.celular(semente('VELHO', 'velho', tg_cfg=cfg_base(prFantasma2=1, assistResp=velho)))
        n = p.evaluate("ASSIST.normaliza(S.cfg.assistResp)")
        R.ok('formato antigo: "2 a 3 dias" vira 3, foco em bracos vira prioridade, cardio "fim" vira sim',
             n['dias'] == 3 and n['prioridades'] == ['bracos'] and n['cardio'] is True and n['local'] == 'casa' and n['nivel'] == 'iniciante', n)
        p.evaluate("ASSIST.abre()"); p.wait_for_timeout(400)
        R.ok('...a abertura oferece gerar de novo com as respostas salvas', 'Gerar de novo com minhas respostas (Ganhar músculo · 3 dias)' in _main(p), _main(p)[-200:])
        BT = "[...document.querySelectorAll('#main button')].find(b=>b.textContent.indexOf('Gerar de novo com minhas respostas')>=0)"
        espera(p, '!!(' + BT + ')', 5)
        toca(p, BT, 400)
        if not espera(p, "!!ASSIST.ficha", 2):          # toque perdido (aparelho lento): tenta de novo
            toca(p, BT, 400)
        espera(p, "!ASSIST.gerando && !!document.querySelector('#main .ass-vol')", 15)
        g = p.evaluate("(()=>{ const f=ASSIST.ficha; if(!f) return {}; return {div:f.div, n:f.rotinas.length, casa:f.rotinas.every(r=>r.ex.every(e=>{ const k=ASSIST_KB.find(q=>q[0]===e.exId); return e.cardio? ASSIST_CARDIO[e.ap].loc.indexOf('C')>=0 : (!k || k[2].indexOf('C')>=0); }))}; })()")
        R.ok('...e gera um Full Body 3x so com exercicios de casa', g['div'] == 'full3' and g['n'] == 3 and g['casa'], g)
        p.evaluate("ASSIST.volta()"); p.wait_for_timeout(300)
        R.ok('voltar do resultado leva pra ultima pergunta (cardio), com as respostas', p.evaluate("ASSIST.passos[ASSIST.passo]") == 'cardio' and 'Quer cardio nos treinos?' in _main(p))
        R.ok('sem erros de JavaScript (formato antigo)', not p.erros, p.erros[:2])
    finally:
        A.fecha()
