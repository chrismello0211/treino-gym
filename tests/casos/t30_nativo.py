# -*- coding: utf-8 -*-
"""App Android: a ponte com a parte nativa. O "app" daqui e' simulado e fala o mesmo protocolo do de verdade
(repositorio forgex-android); o de verdade e' testado no emulador."""
import datetime
from base import Ambiente, cfg_base, semente, treino, serie, ex_de_peso, toca, espera, AGORA, UA_ANDROID, UA_IPHONE

NOME = 'App Android: descanso na tela bloqueada e widget'
EXS = ex_de_peso(2)
ATIVO = {'id': 'a1', 'rid': 'r1', 'titulo': 'Peito e tríceps', 'inicio': AGORA - 900000, 'ex': [
    {'exId': EXS[0], 'descanso': 90, 'notas': '', 'series': [serie('80', '8', ok=False), serie('82.5', '8', ok=False), serie('', '', ok=False)]},
    {'exId': EXS[1], 'descanso': 60, 'notas': '', 'series': [serie('30', '12', ok=False), serie('', '', ok=False)]}]}
ROT = {'r1': {'id': 'r1', 'titulo': 'Peito e tríceps', 'ordem': 0, 'criado': 1, 'ex': [{'exId': EXS[0], 'descanso': 90, 'series': [serie('80', '8', ok=False)]}]},
       'r2': {'id': 'r2', 'titulo': 'Costas', 'ordem': 1, 'criado': 2, 'ex': [{'exId': EXS[1], 'descanso': 60, 'series': [serie('30', '12', ok=False)]}]}}
APP = r"""
window.APP={msgs:[], notif:true, widget:0, fixa:true, mudo:false, desc:null, porta:null, portas:0,
  liga(origem){ const c=new MessageChannel(); APP.porta=c.port1; APP.portas++; c.port1.onmessage=ev=>APP.recebe(JSON.parse(ev.data));
    window.dispatchEvent(new MessageEvent('message',{data:'', origin:origem||'android-app://chrismello0211.github.io/io.github.chrismello0211.forgex', ports:[c.port2]})); },
  oi(){ return {t:'oi',v:1,app:'1.1.0',n:2,api:35,notif:APP.notif,widget:APP.widget,fixa:APP.fixa,desc:APP.desc}; },
  manda(o){ APP.porta.postMessage(JSON.stringify(o)); },
  recebe(m){ APP.msgs.push(m); if(APP.mudo) return;
    if(m.t==='oi') APP.manda(APP.oi());
    if(m.t==='desc'){ if(!APP.notif) return APP.manda({t:'desc-ok',id:m.id,ok:false});
      APP.desc={id:m.id,fim:Date.now()+m.resta,total:m.total,estado:'rodando',x:m.x}; APP.manda({t:'desc-ok',id:m.id,ok:true}); }
    if(m.t==='desc-x') APP.desc=null;
    if(m.t==='desc?') APP.manda({t:'desc',e:APP.desc}); },
  de(t){ return APP.msgs.filter(m=>m.t===t); } };
window.__hid=false;
Object.defineProperty(document,'hidden',{get:()=>window.__hid, configurable:true});
Object.defineProperty(document,'visibilityState',{get:()=>window.__hid?'hidden':'visible', configurable:true});
window.some=on=>{ window.__hid=on; document.dispatchEvent(new Event('visibilitychange')); };
window.__notif=[]; window.__bip=0; window.__pediu=[];
try{ Object.defineProperty(Notification,'permission',{get:()=>window.__perm||'granted', configurable:true}); }catch(e){}
document.addEventListener('DOMContentLoaded',()=>{ NATIVO.pede=q=>{ window.__pediu.push(q); setTimeout(()=>{ if(q==='avisos') APP.notif=true; if(q==='widget') APP.widget=1; APP.manda(APP.oi()); },80); }; });
"""


def _conta_bip(p):
    p.evaluate("(()=>{ const o=SOM.fimDescanso; SOM.fimDescanso=()=>{ window.__bip++; return o(); }; const n=DESC.notifica; DESC.notifica=()=>{ if(!(DESC.agendado||DESC.nat)) window.__notif.push(Date.now()); return n(); }; })()")


def _cel(A, liga=True, extra=None, **sem):
    base = dict(tg_ativo=ATIVO, tg_rotinas=ROT, tg_cfg=cfg_base(vibra=True, som=True, metaSem=2), tg_pushDev={'on': 1, 'tok': 'TOK1'})
    base.update(sem)
    p = A.celular(semente('CHRIS', **base), 412, 915, ua=UA_ANDROID, android_app=True, antes=APP + (extra or ''))
    _conta_bip(p)
    if liga:
        p.evaluate("APP.liga()"); p.wait_for_timeout(400)
    return p


def _descanso_no_servidor(A):
    return A.fb.get('/descansos/CHRIS')


def rodar(pw, R):
    # ---- 1) a serie marcada manda a contagem pro app, com a proxima serie escrita
    A = Ambiente(pw, {'config': {'pushDescanso': True}})
    try:
        p = _cel(A)
        R.ok('a ponte liga quando o app entrega a porta', p.evaluate("NATIVO.on() && NATIVO.info.app==='1.1.0'"))
        p.evaluate("DESC.checaServidor()"); p.wait_for_timeout(500)
        p.evaluate("UI.vai('ativo',null,false)"); p.wait_for_timeout(500)
        toca(p, "document.querySelectorAll('.srow .scheck')[0]", 900)
        m = p.evaluate("APP.de('desc')")
        n0 = p.evaluate("BIB.ex(%r).n" % EXS[0])
        R.ok('marcar a serie manda UM recado de descanso', len(m) == 1, m)
        m = m[0]
        R.ok('...com o tempo e a proxima serie', 88000 <= m['resta'] <= 90000 and m['total'] == 90 and m['sub'] == 'Série 2 de 3 · 82,5 kg × 8', m)
        R.ok('...e o texto do aviso do fim com o exercicio', m['av'] == n0 + ' · série 2 de 3 · 82,5 kg × 8' and m['tit'] == 'Descanso · ' + n0 and m['m'] == [['2 de 3', 'Série'], ['82,5 kg', 'Carga']], m)
        R.ok('com o app cuidando, o servidor nao e chamado (sem aviso em dobro)', p.evaluate("DESC.nat") and _descanso_no_servidor(A) is None, _descanso_no_servidor(A))
        toca(p, "document.querySelector('#tb-p15')", 300)
        m = p.evaluate("APP.de('desc')")
        R.ok('+15 no site muda a contagem do app na hora, com o mesmo numero', len(m) == 2 and m[1]['id'] == m[0]['id'] and m[1]['total'] == 105 and m[1]['resta'] > 98000, [(x['id'], x['resta'], x['total']) for x in m])
        # tela bloqueada: +15 e pular pelos botoes da notificacao
        p.evaluate("some(true)"); p.wait_for_timeout(200)
        R.ok('o app sabe que a pagina saiu da tela', p.evaluate("APP.de('vis').slice(-1)[0].on===false"))
        f0 = p.evaluate("DESC.fim")
        p.evaluate("APP.desc.fim+=15000; APP.desc.total+=15; APP.manda({t:'desc',e:APP.desc})"); p.wait_for_timeout(200)
        R.ok('+15 na tela bloqueada chega no site', abs(p.evaluate("DESC.fim") - f0 - 15000) < 50 and p.evaluate("DESC.total") == 120, (f0, p.evaluate("[DESC.fim,DESC.total]")))
        p.evaluate("APP.desc.estado='pulado'; APP.manda({t:'desc',e:APP.desc})"); p.wait_for_timeout(200)
        R.ok('pular na tela bloqueada fecha a barra do site', p.evaluate("DESC.fim===0 && !document.querySelector('#timerbar').classList.contains('on')"))
        p.evaluate("some(false)"); p.wait_for_timeout(300)
        R.ok('sem bipe nem recado depois de pular', p.evaluate("window.__bip") == 0 and p.evaluate("window.__notif.length") == 0)
        # pular pelo site apaga la
        p.evaluate("DESC.inicia(60,'Supino')"); p.wait_for_timeout(200)
        toca(p, "document.querySelector('#tb-pular')", 300)
        R.ok('pular no site tira a contagem da tela bloqueada', p.evaluate("APP.msgs.slice(-1)[0].t==='desc-x' && APP.desc===null"))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])

        # ---- 2) o fim do descanso
        p.evaluate("DESC.inicia(2,'Supino')"); p.wait_for_timeout(2700)
        R.ok('fim com o app aberto: o site toca uma vez e limpa a contagem do app', p.evaluate("window.__bip") == 1 and p.evaluate("APP.msgs.slice(-1)[0].t==='desc-x'") and p.evaluate("DESC.fim") == 0, p.evaluate("[window.__bip, APP.msgs.slice(-1)[0].t, DESC.fim]"))
        p.evaluate("window.__bip=0; DESC.inicia(2,'Supino'); setTimeout(()=>some(true),300)"); p.wait_for_timeout(3000)
        R.ok('fim com a tela apagada: o site fica quieto (quem avisa e o app)', p.evaluate("window.__bip") == 0 and p.evaluate("window.__notif.length") == 0 and p.evaluate("DESC.fim>0"))
        p.evaluate("APP.desc.estado='fim'; some(false)"); p.wait_for_timeout(500)
        R.ok('ao voltar, so o recado escrito: sem tocar de novo', p.evaluate("window.__bip") == 0 and p.evaluate("DESC.fim") == 0 and 'escanso' in p.evaluate("document.querySelector('#toast.on')? document.querySelector('#toast').textContent : ''"), p.evaluate("[window.__bip, DESC.fim, document.querySelector('#toast').textContent]"))
        # +15 la fora enquanto a pagina estava congelada: na volta o site confere antes de encerrar
        p.evaluate("DESC.inicia(2,'Supino'); setTimeout(()=>some(true),200)"); p.wait_for_timeout(400)
        p.evaluate("APP.desc.fim+=15000; APP.desc.total+=15"); p.wait_for_timeout(2300)
        p.evaluate("some(false)"); p.wait_for_timeout(400)
        r = p.evaluate("[Math.round((DESC.fim-Date.now())/1000), DESC.total, window.__bip, document.querySelector('#timerbar').classList.contains('on')]")
        R.ok('+15 com a pagina congelada: na volta a barra continua com o tempo certo', 11 <= r[0] <= 15 and r[1] == 17 and r[2] == 0 and r[3], r)
        # o app parou de responder: o site nao trava
        p.evaluate("DESC.para(); DESC.inicia(2,'Supino')"); p.wait_for_timeout(200)
        p.evaluate("some(true); APP.mudo=true"); p.wait_for_timeout(2300)
        p.evaluate("some(false)"); p.wait_for_timeout(1200)
        R.ok('app sem responder na volta: a barra fecha sozinha', p.evaluate("DESC.fim") == 0 and not p.evaluate("document.querySelector('#timerbar').classList.contains('on')"))
        p.evaluate("DESC.inicia(80,'Supino')"); p.wait_for_timeout(1200)
        d = _descanso_no_servidor(A)
        R.ok('app sem confirmar em meio segundo: o aviso volta a ser do servidor', d is not None and d.get('tok') == 'TOK1' and not p.evaluate("DESC.nat"), d)
        R.ok('...e avisa o app que nao esta ouvindo', p.evaluate("APP.de('surdo').length") >= 1)
        # o app refaz o canal: volta a cuidar, e o do servidor e cancelado (sem aviso em dobro)
        p.evaluate("APP.mudo=false; APP.liga()"); p.wait_for_timeout(700)
        R.ok('canal refeito: o app assume de novo e o servidor sai de cena', p.evaluate("DESC.nat && !DESC._surdo") and _descanso_no_servidor(A) is None and p.evaluate("APP.desc.id===DESC.nid"), _descanso_no_servidor(A))
        # sem resposta, mas o recado chegou la: pular aqui precisa tirar de la
        p.evaluate("DESC.para(); APP.msgs=[]; APP.mudo=true; DESC.inicia(80,'Supino')"); p.wait_for_timeout(900)
        p.evaluate("DESC.para()"); p.wait_for_timeout(300)
        R.ok('pular tira a contagem de la mesmo sem ter ouvido a confirmacao', p.evaluate("APP.msgs.slice(-1)[0].t==='desc-x'"))
        p.evaluate("APP.mudo=false"); p.wait_for_timeout(200)
        p.evaluate("APP.msgs=[]; DESC.inicia(80,'Supino')"); p.wait_for_timeout(300)
        p.evaluate("APP.desc.estado='oculto'; APP.manda({t:'desc',e:APP.desc})"); p.wait_for_timeout(500)
        R.ok('notificacao dispensada com o dedo: o servidor assume o aviso do fim', _descanso_no_servidor(A) is not None and not p.evaluate("DESC.nat"))
        p.evaluate("DESC.para()"); p.wait_for_timeout(300)
        # a conversa caiu (outra aba por cima) e voltou numa porta nova: acerta o que mudou por la
        p.evaluate("DESC.inicia(80,'Supino')"); p.wait_for_timeout(200)
        n0 = p.evaluate("APP.de('desc').length")
        p.evaluate("APP.desc.fim+=15000; APP.desc.total+=15; APP.liga()"); p.wait_for_timeout(400)
        r = p.evaluate("[DESC.total, DESC.nat, Math.abs(DESC.fim-APP.desc.fim)<50, APP.de('desc').length]")
        R.ok('porta nova no meio do descanso: pega o +15 de la, sem comecar outro', r == [95, True, True, n0], (r, n0))
        p.evaluate("DESC.ajusta(15)"); p.wait_for_timeout(200)
        R.ok('...e o +15 daqui vai pela porta nova', p.evaluate("APP.desc.total") == 110 and p.evaluate("DESC.nat"))
        p.evaluate("APP.desc.estado='pulado'; APP.liga()"); p.wait_for_timeout(400)
        R.ok('...se pulou por la com a conversa caida, a barra fecha', p.evaluate("DESC.fim") == 0)
        p.evaluate("DESC.inicia(80,'Supino')"); p.wait_for_timeout(200)
        p.evaluate("APP.desc=null; APP.liga()"); p.wait_for_timeout(500)
        R.ok('...se o app esqueceu o descanso, o site conta de novo', p.evaluate("!!APP.desc && APP.desc.id===DESC.nid && DESC.nat"))
        p.evaluate("DESC.para()"); p.wait_for_timeout(200)
        # recado de outro descanso nao mexe neste
        p.evaluate("DESC.inicia(80,'Supino')"); p.wait_for_timeout(200)
        p.evaluate("APP.manda({t:'desc',e:{id:'velho',fim:Date.now()+1,total:1,estado:'pulado'}})"); p.wait_for_timeout(200)
        R.ok('recado de um descanso antigo e ignorado', p.evaluate("DESC.fim-Date.now()>70000"))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])

        # ---- 3) recarregou no meio: a contagem volta
        ap = p.evaluate("APP.desc")
        p.evaluate("sessionStorage.setItem('ap', JSON.stringify(APP.desc))")
        p.reload(); p.wait_for_function('typeof UI!=="undefined" && !!document.querySelector("#main *")'); p.wait_for_timeout(900)
        R.ok('(sem a ponte, recarregar perde a contagem, como antes)', p.evaluate("DESC.fim") == 0)
        p.evaluate("APP.desc=JSON.parse(sessionStorage.getItem('ap')); APP.liga()"); p.wait_for_timeout(500)
        r = p.evaluate("[DESC.fim, DESC.total, DESC.exNome, DESC.nat, document.querySelector('#timerbar').classList.contains('on')]")
        R.ok('recarregou no meio do descanso: a barra volta de onde estava', r[0] == ap['fim'] and r[1] == 80 and r[2] == 'Supino' and r[3] and r[4], r)
        p.evaluate("S.ativo=null; DESC.para(); APP.desc={id:'z',fim:Date.now()+60000,total:60,estado:'rodando'}; APP.msgs=[]; APP.liga()"); p.wait_for_timeout(400)
        R.ok('contagem esquecida de um treino que nao existe mais e apagada', p.evaluate("APP.de('desc-x').length") >= 1 and p.evaluate("DESC.fim") == 0)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 4) troca de exercicio, aquecimento e serie sem carga conhecida
    A = Ambiente(pw)
    try:
        p = _cel(A)
        n1 = p.evaluate("BIB.ex(%r).n" % EXS[1])
        r = p.evaluate("(()=>{ S.ativo.ex[0].series.forEach(s=>s.ok=true); DESC.inicia(90,'X',CORE.proximoPasso(S.ativo.ex,0)); return DESC.recado(); })()")
        R.ok('ultima serie do aparelho: chama o proximo exercicio', r['tit'] == 'Descanso' and r['sub'] == 'Próximo: ' + n1 + ' · 30 kg × 12' and r['av'] == r['sub'] and r['ex'] == n1, r)
        r = p.evaluate("(()=>{ const e=S.ativo.ex[1]; e.series=[{tipo:'W',kg:'10',reps:'15',ok:false},{tipo:'N',kg:'',reps:'',ok:false}]; DESC.inicia(90,'X',{tipo:'serie',ex:e}); return DESC.recado(); })()")
        R.ok('serie de aquecimento', r['sub'] == 'Série de aquecimento · 10 kg × 15', r['sub'])
        r = p.evaluate("(()=>{ const e=S.ativo.ex[1]; e.series=[{tipo:'N',kg:'',reps:'',ok:false}]; DESC.inicia(90,'X',{tipo:'serie',ex:e}); return DESC.recado(); })()")
        R.ok('sem carga conhecida: so o numero da serie, sem undefined', r['sub'] == 'Série 1 de 1' and 'undefined' not in str(r) and 'NaN' not in str(r), r)
        r = p.evaluate("(()=>{ DESC.inicia(90); return DESC.recado(); })()")
        R.ok('descanso avulso, sem exercicio: texto simples', r['tit'] == 'Descanso' and r['sub'] == 'Bora pra próxima série' and 'undefined' not in str(r) and 'null ' not in str(r['av']), r)
        r = p.evaluate("(()=>{ S.cfg.som=false; S.cfg.vibra=false; DESC.inicia(90,'X'); const q=DESC.recado(); S.cfg.som=S.cfg.vibra=true; DESC.para(); return [q.som,q.vibra]; })()")
        R.ok('som e vibracao dos Ajustes valem pro aviso do app', r == [False, False], r)

        # ---- 5) widget
        p.evaluate("DESC.para(); APP.msgs=[]; S.ativo=null; salva('ativo')"); espera(p, "APP.de('widget').length>0", 6); p.wait_for_timeout(300)
        w = p.evaluate("APP.de('widget')")
        R.ok('acabou o treino: o widget fica sabendo', len(w) == 1 and w[0]['ativo'] is False, w)
        seg = p.evaluate("(()=>{ const d=new Date(inicioSemana(Date.now())); return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'); })()")
        R.ok('semana vazia, meta 2 e a primeira ficha', w and w[0]['sem'] == seg and w[0]['dias'] == [0] * 7 and w[0]['meta'] == 2 and w[0]['seq'] == 0 and w[0]['prox'] == {'id': 'r1', 'tit': 'Peito e tríceps'}, w)
        p.evaluate("""(()=>{ const w=inicioSemana(Date.now()), d=864e5; APP.msgs=[];
          S.treinos={t1:{id:'t1',rid:'r1',titulo:'Peito e tríceps',inicio:w+36e5,fim:w+72e5,ex:[]}, t0:{id:'t0',titulo:'x',inicio:w-3*d,fim:w-3*d+1,ex:[]}, t00:{id:'t00',titulo:'x',inicio:w-5*d,fim:w-5*d+1,ex:[]},
            ap:{id:'ap',titulo:'x',inicio:w+36e5,fim:w+72e5,ex:[],apagado:true}}; salva('treinos'); salva('cfg'); salva('rotinas'); })()"""); espera(p, "APP.de('widget').length>0", 6); p.wait_for_timeout(900)
        w = p.evaluate("APP.de('widget')")
        R.ok('treinou segunda: dia marcado, sequencia da semana passada e a ficha seguinte', len(w) == 1 and w[0]['dias'] == [1, 0, 0, 0, 0, 0, 0] and w[0]['n'] == 1 and w[0]['seq'] == 1 and w[0]['prox']['id'] == 'r2', w)
        p.evaluate("salva('cfg')"); p.wait_for_timeout(1000)
        R.ok('nada mudou: nao manda de novo', p.evaluate("APP.de('widget').length") == 1)
        p.evaluate("APP.msgs=[]; location.hash='#comecar=r2'"); p.wait_for_timeout(1500)
        r = p.evaluate("[S.ativo&&S.ativo.rid, UI.telaAtual, location.hash]")
        R.ok('Comecar do widget com o app aberto: comeca a ficha sem recarregar', r == ['r2', 'ativo', ''], r)
        w = p.evaluate("APP.de('widget').slice(-1)[0]")
        R.ok('...e o widget passa a mostrar o treino em andamento', w and w['ativo'] is True and w['prox']['tit'] == 'Costas', w)
        ini = p.evaluate("S.ativo.id")
        p.evaluate("UI.vai('inicio'); location.hash='#comecar=r1'"); p.wait_for_timeout(700)
        R.ok('com treino aberto, o toque so volta pra ele', p.evaluate("S.ativo.id") == ini and p.evaluate("UI.telaAtual") == 'ativo')
        p.evaluate("S.ativo=null; salva('ativo'); UI.vai('inicio',null,false); location.hash='#comecar=naoexiste'"); p.wait_for_timeout(700)
        R.ok('ficha que nao existe mais: abre a aba Treino, sem comecar nada', p.evaluate("UI.telaAtual") == 'treino' and not p.evaluate("!!S.ativo"))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])

        # ---- 6) Ajustes
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(1200)
        t = p.evaluate("(document.querySelector('#cfg-android')||{}).innerText||''")
        R.ok('Ajustes: cartao do Android com as duas opcoes', 'Descanso na tela bloqueada' in t and 'Widget na tela inicial' in t and 'Ligado' in t and 'Adicionar' in t and 'App 1.1.0' in t, t)
        R.ok('...e sem o texto do iPhone que pausa', 'o iPhone pausa' not in p.evaluate("document.querySelector('#main').innerText"))
        toca(p, "document.querySelector('#cfg-android .menu-op')", 300); espera(p, "document.querySelector('#cfg-android').innerText.includes('Desligado')", 4)
        R.ok('desligar vale na hora', 'Desligado' in p.evaluate("document.querySelector('#cfg-android').innerText") and not p.evaluate("NATIVO.podeDesc()"))
        p.evaluate("APP.msgs=[]; DESC.inicia(50,'X')"); p.wait_for_timeout(300)
        R.ok('...e o descanso nao vai mais pro app', p.evaluate("APP.de('desc').length") == 0)
        p.evaluate("DESC.para()"); p.wait_for_timeout(500)
        toca(p, "document.querySelector('#cfg-android .menu-op')", 300); espera(p, "!document.querySelector('#cfg-android').innerText.includes('Desligado')", 4); p.wait_for_timeout(500)
        toca(p, "document.querySelectorAll('#cfg-android .menu-op')[1]", 700)
        R.ok('Adicionar pede ao app, e os Ajustes mostram que o widget entrou', p.evaluate("window.__pediu") == ['widget'] and 'Na tela' in p.evaluate("document.querySelector('#cfg-android').innerText"), p.evaluate("window.__pediu"))
        x = p.evaluate("(()=>{ const c=document.querySelector('#cfg-android').getBoundingClientRect(); return [c.left>=0, c.right<=innerWidth, document.documentElement.scrollWidth<=innerWidth]; })()")
        R.ok('cartao cabe na tela', all(x), x)
        d = p.evaluate("(()=>{ let t=''; navigator.clipboard.writeText=async q=>{ t=q; }; diagnostico(); return t; })()")
        R.ok('diagnostico conta da ponte', 'App Android: 1.1.0 · api 35 · avisos true · widget 1' in d, d[:600])
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 7) sem permissao de avisos
    A = Ambiente(pw)
    try:
        p = _cel(A, liga=False, tg_ativo=None, extra="APP.notif=false; window.__perm='default';")
        p.evaluate("APP.liga()"); p.wait_for_timeout(400)
        p.evaluate("DESC.inicia(50,'X')"); p.wait_for_timeout(300)
        R.ok('sem permissao, o descanso fica como era', p.evaluate("APP.de('desc').length") == 0 and not p.evaluate("DESC.nat"))
        p.evaluate("DESC.para(); ATIVO.comeca('r1')"); p.wait_for_timeout(1500)
        t = p.evaluate("document.querySelector('#folha').classList.contains('on') && document.querySelector('#folha').innerText")
        R.ok('ao comecar o treino, explica e pede a permissao uma vez', t and 'Descanso na tela bloqueada' in t and 'Permitir' in t, t)
        toca(p, "[...document.querySelectorAll('#folha .btn-p')].find(b=>b.textContent==='Permitir')", 700)
        R.ok('permitiu: o app pergunta ao Android e o descanso passa a ir pra ele', p.evaluate("window.__pediu") == ['avisos'] and p.evaluate("NATIVO.podeDesc()") and 'tela bloqueada' in p.evaluate("document.querySelector('#toast.on')? document.querySelector('#toast').textContent : ''"), p.evaluate("[window.__pediu, document.querySelector('#toast').textContent]"))
        p.evaluate("S.ativo=null; salva('ativo'); APP.notif=false; NATIVO.oi()"); p.wait_for_timeout(300)
        p.evaluate("ATIVO.comeca('r1')"); p.wait_for_timeout(1500)
        R.ok('nao insiste nos treinos seguintes', not p.evaluate("document.querySelector('#folha').classList.contains('on')"))
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(400)
        R.ok('nos Ajustes fica o atalho pra permitir', 'Permitir' in p.evaluate("document.querySelector('#cfg-android').innerText"))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 8) quem nao tem o app nao ve nada disso; ninguem mais consegue se passar por ele
    A = Ambiente(pw, {'config': {'pushDescanso': True}})
    try:
        p = _cel(A, liga=False)
        for o in ('https://exemplo.com', 'android-app://com.outro.app', 'android-app://chrismello0211.github.io.exemplo.com', 'android-app://chrismello0211.github.io/com.outro.app', A.srv.url):
            p.evaluate("o=>APP.liga(o)", o); p.wait_for_timeout(60)
        R.ok('porta de qualquer outra origem e recusada', not p.evaluate("NATIVO.on()"))
        p.evaluate("DESC.checaServidor()"); p.wait_for_timeout(400)
        p.evaluate("DESC.inicia(80,'Supino')"); p.wait_for_timeout(600)
        R.ok('sem app: o aviso do servidor continua igual', _descanso_no_servidor(A) is not None and p.evaluate("DESC.agendado"))
        p.evaluate("DESC.ajusta(15)"); p.wait_for_timeout(1200)
        d = _descanso_no_servidor(A)
        R.ok('...com o +15 atualizando la', d and abs(d['fim'] - p.evaluate("DESC.fim")) < 5, d)
        p.evaluate("DESC.para()"); p.wait_for_timeout(400)
        R.ok('...e o pular cancelando', _descanso_no_servidor(A) is None)
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(300)
        R.ok('sem app, os Ajustes nao mostram o cartao', not p.evaluate("!!document.querySelector('#cfg-android')") and 'o iPhone pausa' in p.evaluate("document.querySelector('#main').innerText"))
        R.ok('sem app, a novidade do Android nao aparece no sino', p.evaluate("NOVIDADES.HIST.filter(h=>!h.so||h.so()).every(h=>h.id!=='11.50')"))
        # o Chrome novo manda a origem sem o nome do pacote
        p.evaluate("APP.liga('android-app://chrismello0211.github.io')"); p.wait_for_timeout(300)
        R.ok('Chrome novo (origem so com o endereco): liga', p.evaluate("NATIVO.on()"))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
    A = Ambiente(pw)
    try:
        p = A.celular(semente('CHRIS', tg_rotinas=ROT, tg_cfg=cfg_base(vibra=True)), ua=UA_IPHONE, standalone=True)
        p.evaluate("DESC.inicia(2,'X')"); p.wait_for_timeout(2600)
        R.ok('iPhone: descanso termina sozinho, como sempre', p.evaluate("DESC.fim") == 0 and not p.evaluate("NATIVO.on()") and not p.erros, p.erros[:2])
    finally:
        A.fecha()
