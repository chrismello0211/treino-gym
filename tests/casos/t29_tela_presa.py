# -*- coding: utf-8 -*-
"""iPhone com a tela presa na altura do teclado (WebKit 297779 / 301857): as barras nao podem parar no meio da tela.
O simulador abaixo repete a conta do proprio WebKit (computeLayoutViewportRect): com a altura do teclado guardada, a area
"de layout" so acompanha a rolagem pela borda de baixo da area visivel, e tudo que e' fixo anda junto."""
from base import Ambiente, cfg_base, semente, treino, serie, ex_de_peso, toca, AGORA, UA_ANDROID, UA_IPHONE

NOME = 'iPhone preso na altura do teclado e vibracao no toque'
TECLADO = 336
ATIVO = {'id': 'a1', 'titulo': 'Costas', 'inicio': AGORA - 900000, 'ex': [{'exId': ex_de_peso(1)[0], 'descanso': 90, 'notas': '', 'series': [serie('', '', ok=False), serie('', '', ok=False)]}]}

IOS = """(()=>{
  const I=window.__ios={k:0, lo:0, sabe:%s, escala:1};
  const meta=()=>((document.querySelector('meta[name="viewport"]')||{}).content||'');
  const K=()=> (I.k && !(I.sabe && /overlays-content/.test(meta())))? I.k : 0;
  const vv=new EventTarget();
  const g=(n,f)=>Object.defineProperty(vv,n,{get:f});
  g('width',()=>window.innerWidth/I.escala); g('height',()=>(window.innerHeight-K())/I.escala); g('scale',()=>I.escala);
  g('offsetLeft',()=>0); g('offsetTop',()=>window.scrollY-I.lo); g('pageTop',()=>window.scrollY);
  Object.defineProperty(window,'visualViewport',{value:vv, configurable:true});
  I.conta=()=>{
    const H=window.innerHeight, y=window.scrollY, h=H-K(), max=Math.max(0, document.documentElement.scrollHeight-H);
    if(y<I.lo) I.lo=y;
    if(y+h>I.lo+H) I.lo=y+h-H;
    I.lo=Math.max(0, Math.min(I.lo, max));
    document.documentElement.style.setProperty('--ios-desl', (I.lo-y)+'px');
  };
  I.poe=k=>{ I.k=k; I.conta(); vv.dispatchEvent(new Event('resize')); };
  window.addEventListener('scroll', I.conta, {passive:true, capture:true});
  const laco=()=>{ I.conta(); requestAnimationFrame(laco); };
  document.addEventListener('DOMContentLoaded', ()=>{
    const st=document.createElement('style');
    st.textContent='#topo{margin-top:var(--ios-desl,0px)} #tabbar,#timerbar{margin-bottom:calc(-1 * var(--ios-desl,0px))}';
    document.head.appendChild(st); laco();
  });
  %s
})();"""
SEM_VIBRAR = "Object.defineProperty(Navigator.prototype,'vibrate',{value:undefined, configurable:true});"

LUGAR = """(()=>{ const r=s=>{ const b=document.querySelector(s).getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom)]; };
  return {topo:r('#topo'), abas:r('#tabbar'), cron:r('#timerbar'), preso:document.documentElement.classList.contains('preso'), y:Math.round(ROLA.y()), jan:Math.round(window.scrollY)}; })()"""
CARTAO = "(()=>{ const c=[...document.querySelectorAll('#main [data-fid]')].find(e=>e.getBoundingClientRect().bottom>200); return [c.getAttribute('data-fid'), Math.round(c.getBoundingClientRect().top)]; })()"


def _perto(a, b, tol=2):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def _arrasta(p, dy, x=196):
    # dedo de verdade: encosta, desliza e solta (dy negativo = conteudo sobe)
    y = 640 if dy < 0 else 260
    c = p.context.new_cdp_session(p)
    c.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    for i in range(1, 13):
        c.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y + dy * i / 12}]}); p.wait_for_timeout(16)
    p.wait_for_timeout(80)
    c.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    c.detach()


def _feed(n=30):
    return {'t%02d' % i: treino('t%02d' % i, i + 1, 'Treino %d' % i, [(e, [serie(40, 10)]) for e in ex_de_peso(3)],
                                feedPub=True, volume=1200, series=3, recordes=0) for i in range(n)}


def _iphone(A, sabe, seed, extra=''):
    return A.celular(seed, 393, 852, ua=UA_IPHONE, tela=(393, 852), standalone=True, antes=IOS % ('true' if sabe else 'false', extra))


def rodar(pw, R):
    # ---- iOS que nao conhece o pedido (ate 27.2): a tela e' contida
    A = Ambiente(pw)
    try:
        p = _iphone(A, False, semente('CHRIS', tg_treinos=_feed(), tg_cfg=cfg_base(vibra=True, som=False)), SEM_VIBRAR)
        p.evaluate("UI.vai('inicio')"); p.wait_for_timeout(700)
        p.evaluate("DESC.inicia(600,'Supino')"); p.wait_for_timeout(200)
        certo = p.evaluate(LUGAR)
        R.ok('normal: barras embaixo e topo no lugar', certo['topo'][0] == 0 and certo['abas'][1] > 830 and not certo['preso'], certo)
        # a vibracao antiga nao pode mais deixar o foco no botao escondido (era o que desligava a correcao)
        p.evaluate("VIB.v([60,40,60])"); p.wait_for_timeout(500)
        R.ok('depois de vibrar, o app nao acha que tem teclado aberto', p.evaluate("temFocoDeTexto()") is False, p.evaluate("document.activeElement.tagName"))
        p.evaluate("window.scrollTo(0,700)"); p.wait_for_timeout(500)
        p.evaluate("__ios.poe(%d)" % TECLADO); p.evaluate("window.scrollBy(0,400)"); p.wait_for_timeout(60)
        ruim = p.evaluate(LUGAR)
        R.ok('o simulador reproduz o print: barra no meio da tela e topo fora dela', ruim['cron'][1] < 480 and ruim['topo'][0] <= -300, ruim)
        antes = p.evaluate(CARTAO)
        p.wait_for_function("document.documentElement.classList.contains('preso')", timeout=4000)
        p.wait_for_timeout(120)
        r = p.evaluate(LUGAR); dep = p.evaluate(CARTAO)
        R.ok('presa: cronometro, abas e topo voltam pro lugar sozinhos', _perto(r['cron'], certo['cron']) and _perto(r['abas'], certo['abas']) and _perto(r['topo'], certo['topo']), r)
        R.ok('...e o feed nao pula: o mesmo cartao no mesmo lugar', antes[0] == dep[0] and abs(antes[1] - dep[1]) <= 2, (antes, dep))
        for dy in (-420, 300, -380):
            _arrasta(p, dy); p.wait_for_timeout(80)
            r2 = p.evaluate(LUGAR)
            R.ok('rolando com o dedo (%d): as barras ficam paradas' % dy, _perto(r2['cron'], certo['cron']) and _perto(r2['abas'], certo['abas']) and _perto(r2['topo'], certo['topo']) and r2['y'] != r['y'], r2)
            r = r2
        y0 = p.evaluate("ROLA.y()")
        p.evaluate("(()=>{ const c=[...document.querySelectorAll('#main [data-fid]')].find(e=>e.getBoundingClientRect().top>150); window.__fid=c.getAttribute('data-fid'); UI.vai('config'); })()"); p.wait_for_timeout(500)
        R.ok('tela nova comeca do topo', p.evaluate("ROLA.y()") < 5, p.evaluate("ROLA.y()"))
        p.evaluate("UI.volta()"); p.wait_for_timeout(700)
        R.ok('voltar devolve a posicao do feed', abs(p.evaluate("ROLA.y()") - y0) < 40, (y0, p.evaluate("ROLA.y()")))
        toca(p, "document.querySelector('#tabbar .tab[data-tab=\"inicio\"]')", 900)
        R.ok('tocar em Inicio sobe pro topo', p.evaluate("ROLA.y()") < 5, p.evaluate("ROLA.y()"))
        total = p.evaluate("FEED._lotes.total")
        for _ in range(26):
            p.evaluate("document.querySelector('#main').scrollTop += 1500"); p.wait_for_timeout(70)
        R.ok('rolando ate o fim, o feed carrega inteiro', p.evaluate("FEED._lotes.desenhados()") == total, (p.evaluate("FEED._lotes.desenhados()"), total))
        # folha aberta por cima: nada rola atras e fecha normal
        p.evaluate("ROLA.para(500)"); p.wait_for_timeout(300)
        p.evaluate("UI.folha('Teste',[h('div',{},'oi')])"); p.wait_for_timeout(500)
        f = p.evaluate("(()=>{ const r=document.querySelector('#folha').getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom)]; })()")
        R.ok('folha abre colada embaixo', abs(f[1] - 852) <= 2 and f[0] < 840, f)
        p.wait_for_timeout(1300)
        R.ok('...e continua aberta (menu baixinho nao fecha sozinho)', p.evaluate("document.querySelector('#folha').classList.contains('on')"))
        p.evaluate("UI.fechaFolha()"); p.wait_for_timeout(400)
        # o proximo teclado abre e fecha direito: volta ao normal
        p.evaluate("ROLA.para(640)"); p.wait_for_timeout(400)
        p.evaluate("(()=>{ const i=document.createElement('input'); i.id='zz'; i.style.cssText='position:fixed;top:200px;left:0'; document.body.appendChild(i); i.focus(); })()"); p.wait_for_timeout(900)
        R.ok('digitando, nada muda de estado', p.evaluate("document.documentElement.classList.contains('preso')"))
        p.evaluate("(()=>{ const i=document.getElementById('zz'); i.blur(); i.remove(); __ios.poe(0); })()"); p.wait_for_timeout(1800)
        r = p.evaluate(LUGAR)
        R.ok('Safari se acertou: volta a rolar a janela, na mesma altura', not r['preso'] and abs(r['jan'] - 640) <= 3 and _perto(r['cron'], certo['cron']), r)
        d = p.evaluate("localStorage.getItem('tg_preso')")
        R.ok('o diagnostico guarda o que aconteceu', 'preso' in d and 'contido' in d and 'solto' in d, d[:200])
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
    # ---- treino aberto com a tela presa: a barra Tempo/Volume/Series fica embaixo do topo (descia a margem inteira da pagina)
    A = Ambiente(pw)
    try:
        at = dict(ATIVO, inicio=AGORA - 3031000, ex=[{'exId': e, 'descanso': 75, 'notas': '', 'series': [serie('20', '10', ok=i < 2) for i in range(4)]} for e in ex_de_peso(6)])
        p = _iphone(A, False, semente('CHRIS', tg_ativo=at, tg_cfg=cfg_base(vibra=True, som=False)), SEM_VIBRAR)
        p.evaluate("document.documentElement.style.cssText += ';--sat:62px;--sab:34px'")          # area segura de um iPhone 17
        p.evaluate("UI.vai('ativo',null,false)"); p.wait_for_timeout(500)
        # um botao preso embaixo, como os do assistente, no fim da pagina
        p.evaluate("(()=>{ const b=h('div',{id:'zz-base',style:'position:sticky;bottom:14px;height:40px'},'x'); $('#main').append(b); })()")
        MEDE = "(()=>{ const r=s=>{ const b=document.querySelector(s).getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom)]; }; return {barra:r('#main .card[style*=\"position:sticky\"]'), base:r('#zz-base'), topo:r('#topo'), y:Math.round(ROLA.y()), max:Math.round(ROLA.max()), preso:document.documentElement.classList.contains('preso')}; })()"
        no_topo = p.evaluate(MEDE)
        p.evaluate("ROLA.para(700)"); p.wait_for_timeout(500)
        certo = p.evaluate(MEDE)
        R.ok('treino normal: a barra para embaixo do topo', certo['barra'][0] == 120 and certo['barra'][0] <= certo['topo'][1] and not certo['preso'], certo)
        ex0 = p.evaluate("Math.round(document.querySelectorAll('#main .srow')[8].getBoundingClientRect().top)")
        p.evaluate("__ios.poe(%d)" % TECLADO)
        p.wait_for_function("document.documentElement.classList.contains('preso')", timeout=5000); p.wait_for_timeout(200)
        r = p.evaluate(MEDE)
        R.ok('tela presa: a barra de cima no mesmo lugar', _perto(r['barra'], certo['barra'], 1), (certo['barra'], r['barra']))
        R.ok('...o botao preso embaixo tambem', _perto(r['base'], certo['base'], 1), (certo['base'], r['base']))
        R.ok('...e o conteudo nem se mexe', abs(p.evaluate("Math.round(document.querySelectorAll('#main .srow')[8].getBoundingClientRect().top)") - ex0) <= 1 and abs(r['max'] - certo['max']) <= 2, (r['max'], certo['max']))
        for dy in (-380, 260):
            _arrasta(p, dy); p.wait_for_timeout(150); r2 = p.evaluate(MEDE)
            R.ok('...nem rolando com o dedo (%d)' % dy, _perto(r2['barra'], certo['barra'], 1) and r2['y'] != r['y'], r2); r = r2
        p.evaluate("document.body.classList.add('com-sync')"); p.wait_for_timeout(100)
        R.ok('...nem com a faixa de sincronizando', _perto(p.evaluate(MEDE)['barra'], certo['barra'], 1), p.evaluate(MEDE)); p.evaluate("document.body.classList.remove('com-sync')")
        p.evaluate("ROLA.para(0)"); p.wait_for_timeout(200)
        R.ok('no comeco da pagina, igual ao normal', _perto(p.evaluate(MEDE)['barra'], no_topo['barra'], 1), (no_topo['barra'], p.evaluate(MEDE)['barra']))
        p.evaluate("ROLA.para(ROLA.max())"); p.wait_for_timeout(200); fim = p.evaluate("Math.round(innerHeight-document.querySelector('#zz-base').getBoundingClientRect().bottom)")
        R.ok('no fim da pagina, o conteudo nao fica atras das abas', fim >= 100, fim)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
    # ---- iOS 27.3 em diante: basta pedir pro Safari ignorar o teclado
    A = Ambiente(pw)
    try:
        p = _iphone(A, True, semente('CHRIS', tg_treinos=_feed(), tg_cfg=cfg_base(vibra=True, som=False)), SEM_VIBRAR)
        p.evaluate("UI.vai('inicio')"); p.wait_for_timeout(600)
        p.evaluate("DESC.inicia(600,'Supino')"); certo = p.evaluate(LUGAR)
        p.evaluate("window.scrollTo(0,900)"); p.wait_for_timeout(500)
        p.evaluate("__ios.poe(%d)" % TECLADO); p.wait_for_timeout(1900)
        r = p.evaluate(LUGAR); m = p.evaluate("document.querySelector('meta[name=viewport]').content")
        R.ok('iOS 27.3: volta pro lugar so com o pedido ao Safari, sem trocar quem rola', not r['preso'] and 'overlays-content' in m and _perto(r['cron'], certo['cron']) and r['jan'] == 900, (r, m))
        p.evaluate("UI.vai('treino')"); p.wait_for_timeout(400)
        p.evaluate("(()=>{ const i=document.createElement('input'); i.id='zz'; document.body.appendChild(i); i.focus(); })()"); p.wait_for_timeout(200)
        m2 = p.evaluate("document.querySelector('meta[name=viewport]').content")
        R.ok('...e ao abrir um campo, a conta do teclado volta ao normal', 'interactive-widget' not in m2 and 'viewport-fit=cover' in m2, m2)
        p.wait_for_timeout(2500)
        R.ok('teclado aberto de verdade (campo em foco): nada e mexido', not p.evaluate("document.documentElement.classList.contains('preso')") and 'interactive-widget' not in p.evaluate("document.querySelector('meta[name=viewport]').content"))
        p.evaluate("(()=>{ document.getElementById('zz').remove(); __ios.poe(0); __ios.escala=1.7; })()"); p.wait_for_timeout(2500)
        R.ok('zoom com dois dedos nao conta como tela presa', not p.evaluate("document.documentElement.classList.contains('preso')") and 'interactive-widget' not in p.evaluate("document.querySelector('meta[name=viewport]').content"))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
    # ---- Android: nunca entra
    A = Ambiente(pw)
    try:
        p = A.celular(semente('CHRIS', tg_treinos=_feed(8), tg_ativo=ATIVO, tg_cfg=cfg_base(vibra=True, som=False)), 412, 915, ua=UA_ANDROID, android_app=True, antes=IOS % ('false', ''))
        p.evaluate("UI.vai('ativo',null,false)"); p.wait_for_timeout(300)
        p.evaluate("__ios.poe(300)"); p.wait_for_timeout(2600)
        R.ok('Android: nada muda (nem o ✓, que vibra pelo jeito do Android)', p.evaluate("document.querySelectorAll('.scheck').length") == 2 and not p.evaluate("document.documentElement.classList.contains('preso')") and 'interactive-widget' not in p.evaluate("document.querySelector('meta[name=viewport]').content") and p.evaluate("document.querySelectorAll('.tac').length") == 0)
    finally:
        A.fecha()
    # ---- vibracao: o toque de verdade vira o switch e marca a serie UMA vez
    A = Ambiente(pw)
    try:
        p = _iphone(A, False, semente('CHRIS', tg_ativo=ATIVO, tg_cfg=cfg_base(vibra=True, som=False)), SEM_VIBRAR)
        p.evaluate("UI.vai('ativo',null,false)"); p.wait_for_timeout(600)
        p.evaluate("(()=>{ window.__marcou=0; const o=ATIVO.marca; ATIVO.marca=function(){ window.__marcou++; return o.apply(this, arguments); }; window.__virou=0; document.addEventListener('click', e=>{ if(e.target.hasAttribute && e.target.hasAttribute('switch') && e.target.checked) window.__virou++; }, true); })()")
        R.ok('iPhone: o ✓ de cada serie tem o switch por cima', p.evaluate("document.querySelectorAll('.srow .scheck > .tac').length") == 2, p.evaluate("document.querySelectorAll('.tac').length"))
        cx = p.locator('.srow').nth(0).locator('input:not([switch])')
        cx.nth(0).tap(); cx.nth(0).fill('60'); cx.nth(1).tap(); cx.nth(1).fill('9')
        b = p.locator('.srow').nth(0).locator('.scheck').bounding_box()
        p.touchscreen.tap(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2); p.wait_for_timeout(500)
        st = p.evaluate("({ok:S.ativo.ex[0].series[0].ok, kg:String(S.ativo.ex[0].series[0].kg), n:window.__marcou, v:window.__virou, foco:document.activeElement.tagName, tac:document.querySelectorAll('.srow .scheck > .tac').length})")
        R.ok('tocar no ✓ marca uma vez, vira o switch e fecha o teclado', st['ok'] and st['kg'] == '60' and st['n'] == 1 and st['v'] == 1 and st['foco'] != 'INPUT' and st['tac'] == 2, st)
        p.touchscreen.tap(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2); p.wait_for_timeout(600)
        st = p.evaluate("({ok:S.ativo.ex[0].series[0].ok, n:window.__marcou, desativado:[...document.querySelectorAll('.srow')][0].querySelectorAll('input:not([switch])')[0].disabled})")
        R.ok('tocar de novo desmarca (o switch nao fica desativado junto com os campos)', (not st['ok']) and st['n'] == 2 and not st['desativado'], st)
        p.evaluate("S.cfg.vibra=false; UI.refaz()"); p.wait_for_timeout(300)
        R.ok('com a vibracao desligada nos Ajustes, o botao fica como era', p.evaluate("document.querySelectorAll('.tac').length") == 0)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
