# -*- coding: utf-8 -*-
"""Retrospectiva do ano: os numeros (conferidos com uma conta feita aqui), os stories (avancar com transicao, voltar,
segurar pra pausar, arrastar pra fechar, voltar do Android), as imagens de compartilhar, o video do ano (MP4 gerado no
aparelho, com painel, cancelar e compartilhar), o card no Inicio, o Perfil e o sino."""
import datetime, json
from base import Ambiente, semente, cfg_base, toca, espera, UA_IPHONE

NOME = 'Retrospectiva do ano'
H = 3600000
ROSCA, SUPINO, LEG, BIKE = 'biceps__rosca-scott-com-alavanca', 'peito__supino-na-maquina', 'inferiores__leg-press', 'cardio__corrida-na-bicicleta-ergometrica'


def ms(y, m, d, h=0, mi=0):
    return int(datetime.datetime(y, m, d, h, mi).timestamp() * 1000)


def ano_de_treinos():
    """Jan-jun: seg/qua/sex as 7h (26 semanas seguidas, a ultima comeca em 29/jun). Set-dez: ter/qui as 19h30. Sexta tem 15 min de bike."""
    tr, k = {}, 0
    tr['t2025'] = {'id': 't2025', 'titulo': 'Primeiro treino', 'inicio': ms(2025, 9, 20, 18), 'fim': ms(2025, 9, 20, 19), 'atualizado': 1, 'volume': 1000, 'recordes': 0,
                   'ex': [{'exId': ROSCA, 'series': [{'tipo': 'N', 'kg': 20, 'reps': 10, 'ok': True}] * 5}]}
    d = datetime.date(2026, 1, 5)
    while d <= datetime.date(2026, 12, 17):
        dia = d.weekday()
        if (d.month <= 6 and dia in (0, 2, 4)) or (d.month >= 9 and dia in (1, 3)):
            k += 1
            hh, mi = (7, 0) if d.month <= 6 else (19, 30)
            ini = ms(d.year, d.month, d.day, hh, mi)
            kg = 30 + 2.5 * (k // 10)
            exs = [{'exId': ROSCA, 'series': [{'tipo': 'W', 'kg': 15, 'reps': 12, 'ok': True}] + [{'tipo': 'N', 'kg': kg, 'reps': 10, 'ok': True}] * 4},
                   {'exId': SUPINO, 'series': [{'tipo': 'N', 'kg': 40, 'reps': 10, 'ok': True}] * 3},
                   {'exId': LEG, 'series': [{'tipo': 'N', 'kg': 100, 'reps': 12, 'ok': True}] * 3}]
            if dia == 4:
                exs.append({'exId': BIKE, 'series': [{'tipo': 'N', 'kg': '', 'reps': 900, 'ok': True}]})
            vol = kg * 10 * 4 + 40 * 10 * 3 + 100 * 12 * 3
            t = {'id': 't%03d' % k, 'titulo': ['Treino A', 'Treino B', 'Treino C'][k % 3], 'inicio': ini, 'fim': ini + H, 'atualizado': 1,
                 'volume': vol, 'recordes': 1 if k % 5 == 0 else 0, 'ex': exs}
            if k in (10, 20, 30):
                ganhou = k != 30
                t['dueloInfo'] = {'id': 'd%d' % k, 'modo': 'superacao', 'com': ['@rafa'], 'res': 'Venceu 104% × 97%' if ganhou else 'Perdeu 96% × 101%',
                                  'pub': {'venc': 'CHRIS' if ganhou else 'RAFA'}}
            tr[t['id']] = t
        d += datetime.timedelta(days=1)
    return tr


def esperado(tr):
    ts = [t for t in tr.values() if ms(2026, 1, 1) <= t['inicio'] < ms(2027, 1, 1)]
    series = sum(1 for t in ts for e in t['ex'] if e['exId'] != BIKE for s in e['series'] if s['tipo'] != 'W')
    reps = sum(s['reps'] for t in ts for e in t['ex'] if e['exId'] != BIKE for s in e['series'] if s['tipo'] != 'W')
    return {'n': len(ts), 'horas': len(ts), 'series': series, 'reps': reps, 'vol': int(round(sum(t['volume'] for t in ts))),
            'rec': sum(t['recordes'] for t in ts), 'cardio': 15 * sum(1 for t in ts if any(e['exId'] == BIKE for e in t['ex']))}


def social(tr):
    curt, com, k = {}, {}, 0
    for tid, t in sorted(tr.items()):
        k += 1
        if k % 2 == 0:
            curt.setdefault(tid, {})['ANA'] = t['fim'] + H
        if k % 5 == 0:
            curt.setdefault(tid, {})['BIA'] = t['fim'] + 2 * H
        if k % 20 == 0:
            com.setdefault(tid, {})['c' + tid] = {'uid': 'ANA', 'user': 'ana', 'txt': 'Bora!', 'ts': t['fim'] + 3 * H}
    lk = sum(1 for tid, q in curt.items() for u, x in q.items() if ms(2026, 1, 1) <= x < ms(2027, 1, 1))
    cm = sum(1 for tid, q in com.items() for c in q.values() if ms(2026, 1, 1) <= c['ts'] < ms(2027, 1, 1))
    return curt, com, lk, cm


FIXA = "RETRO._agoraFixo=new Date(2026,11,22,12).getTime();"
STUB = "navigator.canShare=()=>true; navigator.share=async d=>{ window.__share=(d.files||[]).map(f=>[f.name,f.type,f.size]); window.__shareTxt=d.text||''; };"
ABERTA = "!!RETRO.el && !!RETRO._cenas && !!document.querySelector('#retro canvas')"


def rodar(pw, R):
    tr = ano_de_treinos()
    ex = esperado(tr)
    curt, com, lk, cm = social(tr)
    arv = {'curtidas': {'CHRIS': curt}, 'comentarios': {'CHRIS': com},
           'perfis': {'ANA': {'user': 'ana', 'nome': 'Ana'}, 'BIA': {'user': 'bia', 'nome': 'Bia'}, 'CHRIS': {'user': 'chris', 'nome': 'Chris'}}}
    A = Ambiente(pw, arv)
    try:
        p = A.celular(semente('CHRIS', tg_treinos=tr), ua=UA_IPHONE)
        p.evaluate(FIXA + STUB + " UI.vai('inicio')"); p.wait_for_timeout(900)
        card = p.evaluate("(()=>{ const c=document.querySelector('#main .rtc'); return c? c.innerText : ''; })()")
        R.ok('em dezembro o Inicio mostra o card da retrospectiva com o resumo do ano', 'RETROSPECTIVA 2026' in card.upper() and ('%d treinos' % ex['n']) in card, card[:160])
        R.ok('enquanto nao viu, o card e\' o destaque do topo (o convite da meta espera)', 'Defina uma meta semanal' not in p.evaluate("document.getElementById('main').textContent"))
        toca(p, "[...document.querySelectorAll('#main .rtc button')].find(b=>/Ver minha retrospectiva/.test(b.textContent))", 600)
        R.ok('tocar no card abre os stories', espera(p, ABERTA, 10))
        ids = p.evaluate("RETRO._cenas.map(c=>c.id)")
        R.ok('15 stories, do 2026 ao resumo (com social, duelos, cardio e estilo)', ids == ['capa', 'evolucao', 'apareceu', 'calendario', 'sequencia', 'estilo', 'musculos', 'exercicio', 'volume',
                                                                                     'recordes', 'destaques', 'cardio', 'duelos', 'social', 'resumo'], ids)
        D = p.evaluate("(()=>{ const D=RETRO._D; return {n:D.n, horas:D.horas, series:D.series, reps:D.reps, vol:D.vol, rec:D.rec, dias:D.dias, streak:D.streak.n, streakTxt:D.streak.txt,"
                       " estilo:D.estilo.nome, hora:D.horaTop, dia:D.diaTop, top:D.topEx[0].id, cardio:D.cardio.min, fav:D.cardio.fav, du:[D.duelos.n,D.duelos.v,D.duelos.p], rival:D.duelos.rival&&D.duelos.rival.nome,"
                       " likes:D.social.likes, coms:D.social.coms, fa:D.social.fa&&D.social.fa.nome, salto:D.saltos[0]&&[D.saltos[0].id,D.saltos[0].de,D.saltos[0].para], num:D.ultimo.num, freq:D.freqTxt, ano:D.anoTxt,"
                       " eixos:D.eixosTop, cmp:D.compara&&D.compara.k, mes:D.mesTop}; })()")
        R.ok('treinos, horas, series, repeticoes, volume e recordes batem com a conta', [D['n'], D['horas'], D['series'], D['reps'], D['vol'], D['rec']] == [ex['n'], ex['horas'], ex['series'], ex['reps'], ex['vol'], ex['rec']],
             json.dumps([D, ex])[:400])
        R.ok('maior sequencia: 26 semanas seguidas, de janeiro a junho (pelo 1o e o ultimo treino)', D['streak'] == 26 and D['streakTxt'] == 'de janeiro a junho', (D['streak'], D['streakTxt']))
        R.ok('estilo: "Time do nascer do sol", 7h, segunda', D['estilo'] == 'Time do nascer do sol' and D['hora'] == 7 and D['dia'] == 0, (D['estilo'], D['hora'], D['dia']))
        R.ok('exercicio mais feito, maior salto de carga e musculos', D['top'] == ROSCA and D['salto'] and D['salto'][0] == ROSCA and D['salto'][1] == 30 and 'Braços' in D['eixos'], (D['top'], D['salto'], D['eixos']))
        R.ok('cardio: minutos e o favorito', D['cardio'] == ex['cardio'] and 'bicicleta' in D['fav'], (D['cardio'], D['fav']))
        R.ok('duelos: 3, com 2 vitorias e 1 derrota, rival @rafa', D['du'] == [3, 2, 1] and D['rival'] == '@rafa', D['du'])
        R.ok('social: curtidas e comentarios recebidos no ano e quem mais interagiu', D['likes'] == lk and D['coms'] == cm and D['fa'] == '@ana', (D['likes'], lk, D['coms'], cm, D['fa']))
        R.ok('do treino nº 1 (2025) ao ultimo do ano, e "o ano mais ativo"', D['num'] == ex['n'] + 1 and D['ano'] == 'Seu ano mais ativo até agora.', (D['num'], D['ano']))
        R.ok('volume comparado com algo do tamanho certo', D['cmp'] in ('elefante', 'baleia'), D['cmp'])
        R.ok('leitor de tela ouve o story atual', '1 de 15' in p.evaluate("document.querySelector('#retro .rt-sr').textContent"))
        # navegacao
        toca(p, "document.querySelector('#retro .rt-zona.prox')", 500)
        R.ok('tocar na direita avanca', p.evaluate("RETRO._i") == 1)
        toca(p, "document.querySelector('#retro .rt-zona.ant')", 500)
        R.ok('tocar na esquerda volta', p.evaluate("RETRO._i") == 0)
        tr0 = p.evaluate("RETRO.prox(); !!RETRO._tr && RETRO._tr.de===0 && RETRO._i===1")
        p.wait_for_timeout(800)
        R.ok('avancar tem transicao (o circulo que sobe) e ela termina sozinha', tr0 and p.evaluate("RETRO._tr===null"), tr0)
        R.ok('voltar e\' corte seco (sem transicao)', p.evaluate("RETRO.ant(); RETRO._tr===null && RETRO._i===0"))
        p.mouse.move(250, 420); p.mouse.down(); p.wait_for_timeout(700)
        segura = p.evaluate("RETRO.pausado() && document.getElementById('retro').classList.contains('pausa')")
        t1 = p.evaluate("RETRO._t"); p.wait_for_timeout(500); t2 = p.evaluate("RETRO._t")
        p.mouse.up(); p.wait_for_timeout(500)
        R.ok('segurar pausa (o tempo para e os botoes somem)', segura and abs(t2 - t1) < 0.01, (segura, t1, t2))
        R.ok('...e soltar continua do mesmo story', not p.evaluate("RETRO.pausado()") and p.evaluate("RETRO._i") == 0)
        p.evaluate("RETRO._t=RETRO._cenas[0].dur-0.25"); p.wait_for_timeout(800)
        R.ok('o story passa sozinho quando o tempo acaba', p.evaluate("RETRO._i") == 1)
        toca(p, "document.querySelector('#retro .rt-cab button[aria-label=\"Pausar\"]')", 400)
        tp1 = p.evaluate("RETRO._t"); p.wait_for_timeout(600)
        R.ok('o botao de pausa para o story', p.evaluate("RETRO._t") == tp1 and p.evaluate("document.querySelector('#retro .rt-cab button[aria-pressed]').getAttribute('aria-pressed')") == 'true')
        toca(p, "document.querySelector('#retro .rt-cab button[aria-pressed]')", 300)
        # todos os stories desenham sem erro em qualquer momento da animacao
        p.evaluate("""(()=>{ const cv=document.createElement('canvas'); cv.width=540; cv.height=1170; const c=cv.getContext('2d');
          RETRO._cenas.forEach(cn=>[0,0.3,0.8,1.5,2.5,4,99].forEach(pp=>{ c.setTransform(0.5,0,0,0.5,0,0); RETRO.pinta(c, cn, 1080, 2340, pp, {y0:300, y1:2040}, false); RETRO.pinta(c, cn, 1080, 1920, pp, {y0:180, y1:1790}, true); })); })()""")
        anot = p.evaluate("localStorage.getItem('tg_errpego')||''")
        R.ok('todos os stories desenham sem erro (do comeco ao fim da animacao, na tela e na imagem)', 'retro' not in anot, anot[:300])
        # compartilhar: a imagem do story (1080 x 1920)
        p.evaluate("RETRO.vai(2)"); p.wait_for_timeout(300)
        toca(p, "[...document.querySelectorAll('#retro .rt-rod button')].find(b=>/Compartilhar/.test(b.textContent))", 2500)
        sh = p.evaluate("window.__share||null")
        R.ok('Compartilhar manda a imagem do story', sh and len(sh) == 1 and sh[0][0] == 'forgex-retrospectiva-2026-03.jpg' and sh[0][1] == 'image/jpeg' and sh[0][2] > 30000, sh)
        R.ok('...com a legenda', 'retrospectiva 2026' in p.evaluate("window.__shareTxt").lower())
        dim = p.evaluate("(async()=>{ const b=await RETRO.blob(2); const im=await createImageBitmap(b); return [im.width, im.height]; })()")
        R.ok('a imagem tem 1080 x 1920 (formato de story)', dim == [1080, 1920], dim)
        p.evaluate("window.__share=null; RETRO.vai(RETRO._cenas.length-1)"); p.wait_for_timeout(400)
        bts = p.evaluate("[...document.querySelectorAll('#retro .rt-rod button')].map(b=>b.textContent.trim())")
        R.ok('no ultimo story: o video do ano, Compartilhar e Salvar todos', bts == ['Criar vídeo do seu ano', 'Compartilhar', 'Salvar todos'], bts)
        toca(p, "[...document.querySelectorAll('#retro .rt-rod button')].find(b=>/Salvar todos/.test(b.textContent))", 600)
        R.ok('Salvar todos manda as 15 imagens de uma vez', espera(p, "window.__share && window.__share.length===15", 25), p.evaluate("window.__share && window.__share.length"))
        # video do ano: a linha do tempo inteira cabe num story (ate 58 s) e passa por todos os stories
        lin = p.evaluate("(()=>{ const l=RETRO.linhaVideo(); return {tot:l.tot, ids:l.segs.map(s=>RETRO._cenas[s.i].id), vel:l.vel}; })()")
        R.ok('o video do ano tem todos os 15 stories, na ordem, em ate 58 s', lin['ids'] == ids and 30 <= lin['tot'] <= 58.01, lin)
        p.evaluate("window.__share=null; RETRO._vidOpc={fps:8, max:9}")
        toca(p, "[...document.querySelectorAll('#retro .rt-rod button')].find(b=>/Criar vídeo/.test(b.textContent))", 300)
        R.ok('Criar video abre o painel com o progresso (e pausa os stories)', p.evaluate("!!document.querySelector('#retro .rt-vid .rt-vid-barra') && RETRO.pausado()"))
        R.ok('...e o video fica pronto e toca no painel', espera(p, "!!document.querySelector('#retro .rt-vid-prev video') && !!RETRO._video", 60))
        vid = p.evaluate("""(async()=>{ const v=document.querySelector('#retro .rt-vid-prev video');
          if(!(v.readyState>=1)) await new Promise(r=>{ v.addEventListener('loadedmetadata', r, {once:true}); setTimeout(r, 4000); });
          const b=new Uint8Array(await RETRO._video.blob.slice(0, 64).arrayBuffer()), tipo=i=>String.fromCharCode(...b.subarray(i+4,i+8));
          const t0=(b[0]<<24|b[1]<<16|b[2]<<8|b[3]);
          return {dur:v.duration, w:v.videoWidth, h:v.videoHeight, tipo:RETRO._video.blob.type, n:RETRO._video.blob.size, caixas:[tipo(0), tipo(t0)]}; })()""")
        R.ok('o MP4 abre no navegador: 720 x 1280, com a duracao certa (ftyp e moov na frente)', vid['w'] == 720 and vid['h'] == 1280 and abs(vid['dur'] - 9) < 0.6
             and vid['tipo'] == 'video/mp4' and vid['n'] > 20000 and vid['caixas'] == ['ftyp', 'moov'], vid)
        toca(p, "[...document.querySelectorAll('#retro .rt-vid-bts button')].find(b=>/Compartilhar/.test(b.textContent))", 600)
        sh = p.evaluate("window.__share||null")
        R.ok('Compartilhar manda o video (forgex-retrospectiva-2026.mp4)', sh and len(sh) == 1 and sh[0][0] == 'forgex-retrospectiva-2026.mp4' and sh[0][1] == 'video/mp4' and sh[0][2] > 20000, sh)
        p.keyboard.press('Escape'); p.wait_for_timeout(300)
        R.ok('Esc fecha o painel e os stories seguem (sem fechar a retrospectiva)', p.evaluate("!document.querySelector('#retro .rt-vid') && !!RETRO.el && !RETRO.pausado()"))
        bts2 = p.evaluate("[...document.querySelectorAll('#retro .rt-rod button')].map(b=>b.textContent.trim())")
        R.ok('...e o botao vira "Ver o video do seu ano" (sem gerar de novo)', bts2[0] == 'Ver o vídeo do seu ano', bts2)
        toca(p, "[...document.querySelectorAll('#retro .rt-rod button')].find(b=>/Ver o vídeo/.test(b.textContent))", 400)
        R.ok('reabrir mostra o mesmo video na hora', p.evaluate("!!document.querySelector('#retro .rt-vid-prev video') && !document.querySelector('#retro .rt-vid-prev canvas')"))
        p.evaluate("history.back()"); p.wait_for_timeout(600)
        R.ok('voltar do Android fecha primeiro o painel do video (a retrospectiva continua)', p.evaluate("!document.querySelector('#retro .rt-vid') && !!RETRO.el"))
        # cancelar no meio
        p.evaluate("URL.revokeObjectURL(RETRO._video.url); RETRO._video=null; RETRO._vidOpc={fps:8, max:40}; RETRO.rodape(RETRO._cenas[RETRO._i])")
        toca(p, "[...document.querySelectorAll('#retro .rt-rod button')].find(b=>/Criar vídeo/.test(b.textContent))", 700)
        toca(p, "[...document.querySelectorAll('#retro .rt-vid-bts button')].find(b=>/Cancelar/.test(b.textContent))", 600)
        R.ok('Cancelar para o video no meio e volta pros stories', p.evaluate("!document.querySelector('#retro .rt-vid') && !RETRO._video && !RETRO.pausado() && !!RETRO.el"))
        p.evaluate("RETRO._vidOpc=null")
        toca(p, "document.querySelector('#retro .rt-zona.prox')", 700)
        R.ok('tocar na direita no ultimo story fecha', p.evaluate("!RETRO.el && !document.getElementById('retro')"))
        p.wait_for_timeout(300)
        card2 = p.evaluate("(()=>{ const c=document.querySelector('#main .rtc'); return c? c.innerText : ''; })()")
        R.ok('depois de ver, o card vira "Reveja"', 'Reveja o seu 2026' in card2 and 'Ver de novo' in card2, card2[:120])
        R.ok('...e deixa de segurar os outros destaques (o convite da meta volta)', 'Defina uma meta semanal' in p.evaluate("document.getElementById('main').textContent"))
        # arrastar pra baixo fecha; o voltar do Android tambem
        p.evaluate("RETRO.abre(2026)"); espera(p, ABERTA, 10); p.wait_for_timeout(300)
        p.mouse.move(200, 300); p.mouse.down()
        for y in range(320, 640, 40):
            p.mouse.move(200, y); p.wait_for_timeout(20)
        p.mouse.up(); p.wait_for_timeout(500)
        R.ok('arrastar pra baixo fecha', p.evaluate("!RETRO.el"))
        p.evaluate("RETRO.abre(2026)"); espera(p, ABERTA, 10); p.wait_for_timeout(400)
        p.evaluate("history.back()"); p.wait_for_timeout(700)
        R.ok('voltar do Android fecha os stories (e nao a tela)', p.evaluate("!RETRO.el && UI.telaAtual==='inicio'"))
        # sino: a retrospectiva aparece, ja vista
        p.evaluate("UI.vai('notificacoes')"); p.wait_for_timeout(900)
        it = p.evaluate("(()=>{ const e=[...document.querySelectorAll('#ntf-lista .ntf-it')].find(x=>/retrospectiva 2026 chegou/i.test(x.textContent)); return e? [e.className, e.textContent] : null; })()")
        R.ok('no sino: "Sua retrospectiva 2026 chegou" (sem destaque depois de vista)', it and 'nova' not in it[0], it)
        toca(p, "[...document.querySelectorAll('#ntf-lista .ntf-it')].find(x=>/retrospectiva 2026 chegou/i.test(x.textContent))", 600)
        R.ok('...e tocar nele abre os stories', espera(p, ABERTA, 10))
        p.evaluate("RETRO.fecha(true); UI.vai('inicio')"); p.wait_for_timeout(500)
        # dispensar o card: continua no Perfil
        toca(p, "document.querySelector('#main .rtc .rtc-x')", 500)
        R.ok('dispensar o card tira ele do Inicio', not p.evaluate("!!document.querySelector('#main .rtc')"))
        p.evaluate("UI.vai('inicio')"); p.wait_for_timeout(400)
        R.ok('...e ele nao volta', not p.evaluate("!!document.querySelector('#main .rtc')"))
        p.evaluate("UI.vai('perfil')"); p.wait_for_timeout(600)
        R.ok('o Perfil tem a retrospectiva', p.evaluate("[...document.querySelectorAll('#main button')].some(b=>/Retrospectiva 2026/.test(b.textContent))"))
        toca(p, "[...document.querySelectorAll('#main button')].find(b=>/Retrospectiva 2026/.test(b.textContent))", 500)
        R.ok('...e abre por la', espera(p, ABERTA, 10))
        p.evaluate("RETRO.fecha(true)")
        # fora de dezembro/janeiro: sem card, mas continua no Perfil
        p.evaluate("RETRO._agoraFixo=new Date(2027,2,10,12).getTime(); S.cfg.retroOculta=0; UI.vai('inicio')"); p.wait_for_timeout(500)
        R.ok('em marco nao tem card no Inicio', not p.evaluate("!!document.querySelector('#main .rtc')"))
        p.evaluate("UI.vai('perfil')"); p.wait_for_timeout(500)
        R.ok('...mas o Perfil guarda a de 2026', p.evaluate("[...document.querySelectorAll('#main button')].some(b=>/Retrospectiva 2026/.test(b.textContent))"))
        # aparelho sem codificador de video: o botao do video nem aparece (as imagens continuam)
        p.evaluate("RETRO._agoraFixo=new Date(2026,11,22,12).getTime(); RETRO._podeV=null; window.__VE=window.VideoEncoder; window.VideoEncoder=undefined; RETRO.abre(2026); 1")
        espera(p, ABERTA, 10); p.wait_for_timeout(300)
        p.evaluate("RETRO.vai(RETRO._cenas.length-1)"); p.wait_for_timeout(400)
        bts3 = p.evaluate("[...document.querySelectorAll('#retro .rt-rod button')].map(b=>b.textContent.trim())")
        R.ok('sem suporte a video no aparelho, o ultimo story fica so com Compartilhar e Salvar todos', bts3 == ['Compartilhar', 'Salvar todos'], bts3)
        p.evaluate("RETRO.fecha(true); window.VideoEncoder=window.__VE; RETRO._podeV=null")
        anot2 = p.evaluate("localStorage.getItem('tg_errpego')||''")
        R.ok('video e transicoes sem erro anotado', 'retro' not in anot2, anot2[:300])
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
    # quem treinou pouco no ano: nada aparece
    A = Ambiente(pw)
    try:
        pouco = {k: v for k, v in list(ano_de_treinos().items())[:3]}      # o de 2025 e 2 de 2026
        q = A.celular(semente('CHRIS', tg_treinos=pouco))
        q.evaluate(FIXA + " UI.vai('inicio')"); q.wait_for_timeout(600)
        nada = not q.evaluate("!!document.querySelector('#main .rtc')")
        q.evaluate("UI.vai('perfil')"); q.wait_for_timeout(500)
        nada = nada and not q.evaluate("[...document.querySelectorAll('#main button')].some(b=>/Retrospectiva/.test(b.textContent))")
        q.evaluate("UI.vai('notificacoes')"); q.wait_for_timeout(600)
        nada = nada and 'retrospectiva 2026 chegou' not in q.evaluate("document.getElementById('main').innerText").lower()
        R.ok('com menos de 3 treinos no ano nao aparece card, Perfil nem aviso', nada)
        R.ok('sem erros de JavaScript (pouco treino)', not q.erros, q.erros[:2])
    finally:
        A.fecha()
