# -*- coding: utf-8 -*-
"""Conexao Saude (Android): o que o site manda pro app, o que faz com o que volta, e quando nao faz nada. O app daqui e'
simulado; a Conexao Saude de verdade e' testada no emulador (repositorio forgex-android)."""
import datetime, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from base import Ambiente, cfg_base, semente, treino, serie, ex_de_peso, centro, toca, espera, AGORA, UA_ANDROID, UA_IPHONE
from t30_nativo import APP

NOME = 'Conexao Saude: treinos, balanca e relogio'
EX = ex_de_peso(1)[0]
DIA = 86400000
TUDO = "{t:true,p:true,g:true,lp:true,lg:true,fc:true,ka:true,kt:true}"
HC = r"""
window.HC={st:'ok', p:{t:false,p:false,g:false,lp:false,lg:false,fc:false,ka:false,kt:false}, quer:null, la:{}, grava:0, apagou:[], ruim:[], erro:null, mudo:false, pesos:[], gord:[], treino:null};
(()=>{ const oi=APP.oi, rec=APP.recebe;
  HC.conta=resposta=>APP.manda(HC.st==='ok'? {t:'saude', st:'ok', p:HC.p, resposta:!!resposta} : {t:'saude', st:HC.st});
  APP.oi=()=>Object.assign(oi(), HC.st===null? {} : {app:'1.2.0', n:3, saude:HC.st});
  APP.recebe=m=>{
    if(!/^saude/.test(m.t)) return rec(m);
    APP.msgs.push(m); if(HC.mudo) return;
    if(m.t==='saude?') return HC.conta();
    const r={t:m.t, id:m.id}; if(HC.erro) return APP.manda(Object.assign(r,{erro:HC.erro}));
    if(m.t==='saude-g'){ r.ok=[]; r.ruim=[]; HC.grava++;
      (m.lote||[]).forEach(o=>{ const k=o.k+':'+o.id; if(HC.ruim.includes(k)) return r.ruim.push(k); HC.la[k]=o; r.ok.push(k); });
      (m.apaga||[]).forEach(o=>{ const k=o.k+':'+o.id; delete HC.la[k]; HC.apagou.push(k); r.ok.push(k); }); }
    if(m.t==='saude-m'){ if(HC.p.lp) r.p=HC.pesos; if(HC.p.lg) r.g=HC.gord; HC.desde=m.desde; }
    if(m.t==='saude-t') Object.assign(r, HC.treino||{de:[]});
    if(m.t==='saude-sai') HC.p={};
    APP.manda(r); };
  document.addEventListener('DOMContentLoaded',()=>{ const pede=NATIVO.pede; NATIVO.pede=q=>{ if(!/^saude/.test(q)) return pede(q); window.__pediu.push(q); setTimeout(()=>{ if(q==='saude' && HC.quer) HC.p=HC.quer; HC.conta(q==='saude'); },80); }; });
})();
"""
FOLHA = "(document.querySelector('#folha').classList.contains('on')? document.querySelector('#folha').innerText : '')"
TOAST = "(document.querySelector('#toast').textContent||'')"


def tr(i, dias, titulo='Peito', **k):
    t = treino(i, dias, titulo, [(EX, [serie('80', '10'), serie('80', '8')])])
    t.update(k)
    return t


def _cel(A, extra='', ua=UA_ANDROID, app=True, liga=True, w=412, **sem):
    base = dict(tg_cfg=cfg_base())
    base.update(sem)
    p = A.celular(semente('CHRIS', **base), w, 915, ua=ua, android_app=app, antes=APP + HC + extra)
    if liga:
        p.evaluate("APP.liga()"); p.wait_for_timeout(400)
    return p


def _abre(p):
    centro(p, "document.querySelector('#cfg-saude')"); p.wait_for_timeout(350)      # os cartoes de cima ganham a altura certa quando aparecem
    toca(p, "document.querySelector('#cfg-saude')", 400)


def _liga(p):
    """Do jeito da pessoa: Ajustes, Conexao Saude, Continuar, e libera tudo na tela do Android."""
    p.evaluate("UI.vai('config')"); p.wait_for_timeout(300)
    _abre(p)
    p.evaluate("HC.quer=%s" % TUDO)
    toca(p, "[...document.querySelectorAll('#folha .btn-p')].find(b=>/Continuar/.test(b.textContent))", 300)
    return espera(p, "SAUDE.ligada()", 4)


def rodar(pw, R):
    # ---- 1) app antigo, aparelho sem a Conexao Saude, navegador e iPhone: nada aparece e nada e' mandado
    A = Ambiente(pw)
    try:
        for nome, extra, k in (('app da loja mais antigo', 'HC.st=null;', {}), ('Android sem a Conexao Saude', "HC.st='sem';", {}),
                               ('Chrome comum', '', dict(app=False, liga=False)), ('iPhone', '', dict(ua=UA_IPHONE, app=False, liga=False))):
            p = _cel(A, extra, tg_treinos={'t1': tr('t1', 0.1)}, **k)
            p.evaluate("UI.vai('config')"); p.wait_for_timeout(300)
            c = p.evaluate("!!document.querySelector('#cfg-saude')")
            p.evaluate("UI.vai('medidas')"); p.wait_for_timeout(300)
            m = p.evaluate("!!document.querySelector('#med-saude')")
            p.evaluate("UI.vai('treinoDet',{id:'t1'})"); p.wait_for_timeout(400)
            R.ok(nome + ': nada de Conexao Saude', not c and not m and not p.evaluate("!!document.querySelector('#sd-cartao')") and not p.evaluate("APP.msgs.some(m=>/^saude/.test(m.t))") and not p.erros, (c, m, p.erros[:1]))
    finally:
        A.fecha()

    # ---- 2) ligar: explica, abre a tela do Android, e so entao manda
    A = Ambiente(pw)
    try:
        ts = {'novo': tr('novo', 0.1, 'Peito e tríceps', volume=1440), 'ontem': tr('ontem', 0.9, 'Costas'), 'velho': tr('velho', 40, 'Antigo'), 'velho2': tr('velho2', 80, 'Antigo 2'),
              'torto': tr('torto', 0.1), 'apagado': tr('apagado', 0.1, apagado=True)}
        ts['torto']['fim'] = ts['torto']['inicio']
        meio = int(datetime.datetime.now().replace(hour=12, minute=0, second=0, microsecond=0).timestamp() * 1000)
        meds = {'m1': {'id': 'm1', 'data': meio, 'peso': 81.4, 'gordura': 17.5, 'atualizado': 5}, 'm2': {'id': 'm2', 'data': AGORA - 50 * DIA, 'peso': 84, 'atualizado': 5}, 'm3': {'id': 'm3', 'data': meio, 'cintura': 82, 'atualizado': 5}}
        p = _cel(A, tg_treinos=ts, tg_medidas=meds)
        p.evaluate("UI.vai('medidas')"); p.wait_for_timeout(300)
        R.ok('Medicoes: convite pra trazer o peso da balanca', 'balança' in p.evaluate("(document.querySelector('#med-saude')||{}).innerText||''"))
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(300)
        R.ok('Ajustes: a linha aparece desligada', p.evaluate("document.querySelector('#cfg-saude .chip').textContent") == 'Ligar')
        _abre(p); t = p.evaluate(FOLHA)
        R.ok('explica o que vai e o que vem antes de pedir', all(x in t for x in ('Treinos', 'balança', 'relógio', 'Android pergunta', 'Como o ForgeX usa')) and p.evaluate("window.__pediu.length") == 0, t[:300])
        toca(p, "[...document.querySelectorAll('#folha .btn-p')].find(b=>/Continuar/.test(b.textContent))", 700)
        R.ok('recusou tudo na tela do Android: continua desligada e nada foi mandado', p.evaluate("window.__pediu") == ['saude'] and not p.evaluate("SAUDE.ligada()") and p.evaluate("HC.grava") == 0)
        R.ok('...e diz que nada foi liberado', 'não liberou nada' in p.evaluate(TOAST), p.evaluate(TOAST))
        R.ok('liberou: liga na hora', _liga(p) and espera(p, "document.querySelector('#cfg-saude .chip').textContent==='Ligada'", 3))
        espera(p, "HC.grava>0", 5); p.wait_for_timeout(500)
        la = p.evaluate("HC.la")
        R.ok('manda so os treinos de agora, com nome, horario e resumo', sorted(k for k in la if k[0] == 't') == ['t:novo', 't:ontem'] and la['t:novo']['tit'] == 'Peito e tríceps' and la['t:novo']['ini'] == ts['novo']['inicio'] and la['t:novo']['fim'] == ts['novo']['fim'] and la['t:novo']['nota'] == '1 exercício · 2 séries · 1.440 kg', la)
        R.ok('...e o peso e a gordura de hoje, nunca no futuro', la.get('p:m1', {}).get('n') == 81.4 and la.get('g:m1', {}).get('n') == 17.5 and la['p:m1']['em'] <= p.evaluate("Date.now()") and 'p:m2' not in la and 'p:m3' not in la, {k: v for k, v in la.items() if k[0] != 't'})
        n = p.evaluate("HC.grava"); p.evaluate("(()=>{ salva('treinos'); salva('medidas'); })()"); p.wait_for_timeout(3200)
        R.ok('nada mudou: nao manda de novo', p.evaluate("HC.grava") == n, (n, p.evaluate("HC.grava")))
        p.evaluate("(()=>{ const t=S.treinos.novo; t.titulo='Peito pesado'; t.atualizado=agora(); salva('treinos'); const x=S.treinos.ontem; x.apagado=true; x.atualizado=agora(); salva('treinos'); delete S.medidas.m1.gordura; S.medidas.m1.peso=81; S.medidas.m1.atualizado=agora(); salva('medidas'); })()")
        espera(p, "HC.grava>%d" % n, 6); p.wait_for_timeout(400); la = p.evaluate("HC.la")
        R.ok('editou, apagou e corrigiu aqui: acerta la', la['t:novo']['tit'] == 'Peito pesado' and 't:ontem' not in la and la['p:m1']['n'] == 81 and 'g:m1' not in la, la)
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(300); _abre(p); t = p.evaluate(FOLHA)
        R.ok('ligada: mostra o que esta liberado e oferece os treinos antigos', t.count('Ligado') == 3 and 'os 2 treinos antigos' in t and 'Mudar o que está liberado' in t and 'Desligar' in t, t)
        toca(p, "[...document.querySelectorAll('#folha .btn')].find(b=>/treinos antigos/.test(b.textContent))", 300)
        R.ok('...e manda os antigos quando a pessoa pede', espera(p, "!!HC.la['t:velho'] && !!HC.la['t:velho2'] && !!HC.la['p:m2']", 5), list(p.evaluate("HC.la")))
        # reabrir o app: continua ligada, sem mandar tudo outra vez
        p.reload(); p.wait_for_function('typeof UI!=="undefined" && !!document.querySelector("#main *")', timeout=15000); p.wait_for_timeout(900)
        p.evaluate("(()=>{ HC.p=%s; APP.liga(); })()" % TUDO); p.wait_for_timeout(1800)
        R.ok('reabriu: continua ligada e nao repete nada', p.evaluate("SAUDE.ligada()") and p.evaluate("HC.grava") == 0, p.evaluate("HC.grava"))
        # desligar
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(300); _abre(p)
        toca(p, "[...document.querySelectorAll('#folha .btn')].find(b=>/Desligar/.test(b.textContent))", 500)
        p.evaluate("(()=>{ S.treinos.novo.atualizado=agora(); salva('treinos'); })()"); p.wait_for_timeout(3000)
        R.ok('desligou: devolve a permissao e para de mandar', p.evaluate("APP.de('saude-sai').length") == 1 and p.evaluate("HC.grava") == 0 and p.evaluate("document.querySelector('#cfg-saude .chip').textContent") == 'Ligar')
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 3) o que vem da balanca
    A = Ambiente(pw)
    try:
        d = lambda dias, h, m=0: int((datetime.datetime.now() - datetime.timedelta(days=dias)).replace(hour=h, minute=m, second=0, microsecond=0).timestamp() * 1000)
        dia = lambda dias: (datetime.datetime.now() - datetime.timedelta(days=dias)).strftime('%Y-%m-%d')
        SH = 'com.sec.android.app.shealth'
        pes = [[d(3, 7), 82.34, SH], [d(3, 21), 83.05, SH], [d(2, 7), 81.9, SH], [d(1, 7), 5, SH], [d(1, 7, 1), 900, SH]]
        gor = [[d(3, 7), 18.26, SH]]
        p = _cel(A, "HC.pesos=%s; HC.gord=%s;" % (pes, gor), tg_medidas={'mao': {'id': 'mao', 'data': d(2, 12), 'peso': 80, 'atualizado': 5}})
        _liga(p); espera(p, "!!S.medidas['hc-%s']" % dia(3), 5)
        x = p.evaluate("S.medidas"); h3 = x.get('hc-' + dia(3), {})
        R.ok('peso e gordura entram nas Medicoes: um registro por dia, com a ultima pesagem', h3.get('peso') == 83.1 and h3.get('gordura') == 18.3 and h3.get('data') == d(3, 12), h3)
        R.ok('...dia que a pessoa ja registrou na mao fica com o dela; numero impossivel nao entra', sorted(x) == sorted(['mao', 'hc-' + dia(3)]), list(x))
        R.ok('...e pede so os ultimos 30 dias', abs(p.evaluate("Date.now()-HC.desde") - 30 * DIA) < 60000)
        R.ok('...sobe pra conta, como qualquer medicao', espera(p, "S.fila.length===0", 6) and ((A.fb.get('/usuarios/CHRIS/medidas') or {}).get('hc-' + dia(3)) or {}).get('peso') == 83.1)
        p.wait_for_timeout(600)
        R.ok('...e nao volta pra la como se fosse do ForgeX', not any(k.startswith('p:hc') or k.startswith('g:hc') for k in p.evaluate("HC.la")), list(p.evaluate("HC.la")))
        p.evaluate("UI.vai('medidas')"); p.wait_for_timeout(400)
        R.ok('Medicoes sem o convite depois de ligar', not p.evaluate("!!document.querySelector('#med-saude')"))
        p.evaluate("MED.edita(S.medidas['hc-%s'],'peso')" % dia(3)); p.wait_for_timeout(300)
        R.ok('ao abrir o registro, diz de onde veio', 'Samsung Health' in p.evaluate(FOLHA), p.evaluate(FOLHA)[:120]); p.evaluate("UI.fechaFolha()")
        rele = "(async()=>{ const l=SAUDE.l(); l.lido=1; LS.set('saude',l); await SAUDE.medidas(); return 1; })()"
        p.evaluate("(()=>{ const x=S.medidas['hc-%s']; x.peso=82; x.atualizado=agora(); salva('medidas'); })()" % dia(3)); p.evaluate(rele)
        R.ok('corrigiu na mao: a proxima leitura respeita', p.evaluate("S.medidas['hc-%s'].peso" % dia(3)) == 82)
        p.evaluate("HC.gord=[[%d, 19, '%s']]" % (d(3, 22), SH)); p.evaluate(rele)
        R.ok('...mas o que ela nao mexeu continua atualizando', p.evaluate("S.medidas['hc-%s'].gordura" % dia(3)) == 19 and p.evaluate("S.medidas['hc-%s'].peso" % dia(3)) == 82)
        p.evaluate("(()=>{ const x=S.medidas['hc-%s']; x.apagada=true; x.atualizado=agora(); salva('medidas'); })()" % dia(3)); p.evaluate(rele)
        R.ok('apagou: nao ressuscita', p.evaluate("S.medidas['hc-%s'].apagada" % dia(3)) is True and p.evaluate("medLista().length") == 1)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 4) batimentos e calorias no detalhe do treino, so neste aparelho
    A = Ambiente(pw)
    try:
        t = tr('t1', 0.1, 'Pernas')
        pts = [[i * 90, 95 + (i * 11) % 70] for i in range(40)]
        p = _cel(A, w=320, tg_treinos={'t1': t, 't2': tr('t2', 0.5, 'Costas')})
        _liga(p); p.wait_for_timeout(900)
        p.evaluate("HC.treino={fc:{n:180,med:128,max:164,min:95,pts:%s}, ka:1312, kt:1500, de:['com.sec.android.app.shealth']}" % pts)
        p.evaluate("UI.vai('treinoDet',{id:'t1'})"); ok = espera(p, "!!document.querySelector('#sd-cartao')", 4); p.wait_for_timeout(500)
        x = p.evaluate("(document.querySelector('#sd-cartao')||{}).innerText||''")
        R.ok('detalhe do treino: media, maxima, calorias e a fonte', ok and all(q in x.lower() for q in ('batimentos e calorias', '128 bpm', '164 bpm', '1.312 kcal', 'samsung health', 'só neste aparelho')) and p.evaluate("!!document.querySelector('#sd-cartao canvas')"), x)
        R.ok('...cabe na tela estreita', p.evaluate("document.documentElement.scrollWidth<=innerWidth && [...document.querySelectorAll('#sd-cartao *')].every(e=>e.getBoundingClientRect().right<=innerWidth+1)"))
        R.ok('...com o horario do treino', p.evaluate("(()=>{ const m=APP.de('saude-t').pop(); return [m.ini,m.fim]; })()") == [t['inicio'], t['fim']])
        espera(p, "S.fila.length===0", 6)
        R.ok('...e nao vai pra conta nem pro treino', 'fc' not in p.evaluate("S.treinos.t1") and p.evaluate("JSON.stringify(S).includes('shealth')") is False and 'shealth' not in str(A.fb.dados if hasattr(A.fb, 'dados') else A.fb.get('/usuarios/CHRIS')))
        p.evaluate("HC.mudo=true; UI.vai('treinoDet',{id:'t1'})"); p.wait_for_timeout(300)
        R.ok('ja lido antes: aparece na hora, mesmo se o app nao responder', '164 bpm' in p.evaluate("(document.querySelector('#sd-cartao')||{}).innerText||''"))
        p.evaluate("HC.mudo=false; HC.treino=null; UI.vai('treinoDet',{id:'t2'})"); p.wait_for_timeout(700)
        R.ok('treino sem relogio: nenhum cartao vazio', not p.evaluate("!!document.querySelector('#sd-cartao')"))
        p.evaluate("HC.treino={kt:402, de:['app.desconhecido']}; UI.vai('treinoDet',{id:'t2'})"); p.wait_for_timeout(700); x = p.evaluate("(document.querySelector('#sd-cartao')||{}).innerText||''")
        R.ok('so calorias, de um app desconhecido: sem buraco no texto', '402 kcal' in x and 'bpm' not in x and 'desconhecido' not in x and not any(q in x for q in ('undefined', 'NaN', 'null')), x)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 4b) o volume saia cortado no detalhe do treino em tela de iPhone
    A = Ambiente(pw)
    try:
        for w in (320, 390):
            p = _cel(A, ua=UA_IPHONE, app=False, liga=False, w=w, tg_treinos={'t1': tr('t1', 0.1, volume=12430, recordes=12)})
            p.evaluate("UI.vai('treinoDet',{id:'t1'})"); p.wait_for_timeout(400)
            x = p.evaluate("[...document.querySelectorAll('.td-stats .v')].map(e=>[e.innerText, e.scrollWidth>e.clientWidth])")
            R.ok('detalhe do treino: tempo, volume e recordes inteiros em %d px' % w, len(x) == 3 and '12.430 kg' in x[1][0] and not any(c for _, c in x), x)
    finally:
        A.fecha()

    # ---- 5) o que pode dar errado
    A = Ambiente(pw)
    try:
        p = _cel(A, "HC.ruim=['t:t1'];", tg_treinos={'t1': tr('t1', 0.1), 't2': tr('t2', 0.2)})
        _liga(p); espera(p, "!!HC.la['t:t2']", 5); p.wait_for_timeout(900); n = p.evaluate("HC.grava")
        p.evaluate("salva('treinos')"); p.wait_for_timeout(3000)
        R.ok('registro que o Android recusa: fica de fora e nao fica insistindo', n == 1 and p.evaluate("HC.grava") == 1, (n, p.evaluate("HC.grava")))
        p.evaluate("(()=>{ HC.erro='falhou'; S.treinos.t2.titulo='Outro'; S.treinos.t2.atualizado=agora(); salva('treinos'); })()"); p.wait_for_timeout(3200)
        a = p.evaluate("APP.de('saude-g').length"); p.wait_for_timeout(1500)
        R.ok('falhou la: para, e tenta de novo na proxima', p.evaluate("APP.de('saude-g').length") == a, a)
        p.evaluate("HC.erro=null; some(true)"); p.evaluate("some(false)")
        R.ok('...voltou pra tela: manda o que faltou', espera(p, "(HC.la['t:t2']||{}).tit==='Outro'", 5))
        # tirou as permissoes nos ajustes do Android
        p.evaluate("(()=>{ HC.p={t:false,p:false,g:false,lp:false,lg:false,fc:false,ka:false,kt:false}; UI.vai('config'); some(true); some(false); })()")
        R.ok('tirou tudo nos ajustes do Android: aparece desligada', espera(p, "!SAUDE.ligada() && document.querySelector('#cfg-saude .chip').textContent==='Ligar'", 4))
        p.evaluate("(()=>{ HC.p={t:true}; some(true); some(false); })()"); espera(p, "SAUDE.ligada()", 4); _abre(p); t = p.evaluate(FOLHA)
        R.ok('liberou so uma parte: diz o que falta', t.count('Ligado') == 1 and t.count('Não liberado') == 2, t); p.evaluate("UI.fechaFolha()")
        # trocar de conta: a ligacao e' da conta que ligou
        n = p.evaluate("APP.de('saude-g').length")
        p.evaluate("(()=>{ CONTA.wipeLocal(); S.auth={uid:'OUTRA',idToken:'x',exp:Date.now()+1e9}; S.perfil={nome:'Bia'}; S.treinos={z:{id:'z',titulo:'Da Bia',inicio:Date.now()-4e6,fim:Date.now()-1e6,ex:[],atualizado:1}}; salva('treinos'); })()"); p.wait_for_timeout(3000)
        R.ok('outra conta no mesmo celular: nada dela vai sem ela ligar', not p.evaluate("SAUDE.ligada()") and p.evaluate("APP.de('saude-g').length") == n)
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
        p = _cel(A, "HC.st='instalar';")
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(300); _abre(p); t = p.evaluate(FOLHA)
        R.ok('Android 13 ou menos: explica que e um app a parte e leva pra instalar', 'app à parte' in t and p.evaluate("[...document.querySelectorAll('#folha .btn-p')].some(b=>b.textContent==='Instalar')"), t[-200:])
        toca(p, "document.querySelector('#folha .btn-p')", 400)
        R.ok('...e depois de instalar, da pra ligar', p.evaluate("window.__pediu").count('saude') == 1 and p.evaluate("(()=>{ HC.st='ok'; APP.manda(APP.oi()); return 1; })()") and espera(p, "SAUDE.st==='ok'", 3) and not p.erros, p.erros[:1])
    finally:
        A.fecha()
