# -*- coding: utf-8 -*-
"""Primeira abertura (v11.52): a folha que oferece os avisos aparece uma vez por aparelho, em qualquer jeito de abrir
o ForgeX (iPhone instalado, iPhone no Safari, navegador, app da loja), e nunca mais."""
import json
from base import Ambiente, cfg_base, semente, treino, serie, ex_de_peso, toca, espera, AGORA, UA_ANDROID, UA_IPHONE
from casos.t30_nativo import APP

NOME = 'Primeira abertura: o que ligar'
EX = ex_de_peso(1)[0]
# o navegador: __perm = situacao da permissao; __resp = o que a pessoa responde; __pede = cada pedido (e se foi dentro do toque)
AVISOS = """
window.__perm=sessionStorage.getItem('perm')||%s; window.__resp='granted'; window.__pede=[]; window.__sdk=0; window.__quebra=false;
try{ Object.defineProperty(Notification,'permission',{get:()=>window.__perm,configurable:true});
Notification.requestPermission=()=>{ if(__perm!=='default') return Promise.resolve(__perm);
  __pede.push(!!(navigator.userActivation&&navigator.userActivation.isActive));
  return new Promise(ok=>setTimeout(()=>{ __perm=__resp; sessionStorage.setItem('perm',__perm); ok(__perm); },60)); }; }catch(e){}
document.addEventListener('DOMContentLoaded',()=>{ PUSH.sdk=async()=>{ __sdk++; if(window.__quebra||sessionStorage.getItem('quebra')) throw new Error('sem rede'); return {getToken:async()=>'TOK-NOVO',deleteToken:async()=>true}; };
  navigator.serviceWorker && Object.defineProperty(navigator.serviceWorker,'ready',{get:()=>Promise.resolve({}),configurable:true}); });
"""
NOVO = AVISOS % "'default'"
TITULO = "(document.getElementById('folha').classList.contains('on') && (document.getElementById('folha-titulo')||{}).textContent) || ''"
TEXTO = "document.getElementById('folha').innerText"
LINHAS = "[...document.querySelectorAll('#folha .at1-l')].map(l=>l.querySelector('.nov-t').textContent+': '+l.querySelector('.chip').textContent)"
ATIVAR = "document.getElementById('at1-liga')"
AGORA_NAO = "[...document.querySelectorAll('#folha button')].find(b=>b.textContent.trim()==='Agora não')"
TOAST = "document.getElementById('toast').textContent"


def linha(txt):
    return "[...document.querySelectorAll('#folha .at1-l')].find(l=>l.textContent.includes(%s))" % json.dumps(txt)


def _seed(uid='U1', conta=True, visto=False, **mais):
    pf = {'nome': 'Ana', 'criado': 1}
    if conta:
        pf.update(user='ana', email='ana@x.com')
    s = semente(uid, tg_perfil=pf, tg_cfg=cfg_base(metaSem=3), **mais)
    if not visto:
        s.pop('tg_ativa1', None)
    return s


def _abre(A, seed, **o):
    o.setdefault('ua', UA_IPHONE); o.setdefault('standalone', o['ua'] == UA_IPHONE); o.setdefault('antes', NOVO)
    p = A.celular(seed, **o)
    p.wait_for_timeout(700)
    return p


def _abriu(p, seg=6):
    """a folha abriu e parou de subir"""
    r = espera(p, TITULO + "==='Ative os avisos'", seg); p.wait_for_timeout(600)
    return r


def _recarrega(p):
    p.reload()
    p.wait_for_function('typeof UI!=="undefined" && !!document.querySelector("#main *")', timeout=20000)
    p.wait_for_timeout(3200)


def _entra(r, req, A):
    """conta anonima nova, e o resto no Firebase simulado"""
    if 'accounts:signUp' in req.url:
        return r.fulfill(status=200, content_type='application/json', body=json.dumps({'localId': 'NOVO1', 'idToken': 'tok-NOVO1', 'refreshToken': 'r', 'expiresIn': '3600'}))
    return A.fb.rota(r, req)


def rodar(pw, R):
    # ---- 1) conta nova no iPhone instalado: do "Comecar sem conta" ate os avisos ligados
    A = Ambiente(pw, {'config': {'pushDescanso': True}})
    try:
        p = A.celular({'tg_cfg': {'atualizado': 1}}, ua=UA_IPHONE, standalone=True, antes=NOVO, externo=lambda r, req: _entra(r, req, A))
        R.ok('na tela de boas-vindas ainda nao pergunta nada', p.evaluate("UI.telaAtual") == 'boasVindas' and p.evaluate(TITULO) == '')
        p.fill('.boas-vindas input', 'Bia')
        toca(p, "[...document.querySelectorAll('button')].find(b=>b.textContent==='Começar sem conta')", 300)
        R.ok('entrou: a folha aparece sozinha no Inicio', _abriu(p), p.evaluate(TITULO))
        R.ok('notificacoes e resumo semanal ja vem marcados, e so eles', p.evaluate(LINHAS) == ['Notificações: Ligado', 'Resumo semanal: Ligado'], p.evaluate(LINHAS))
        t = p.evaluate(TEXTO)
        R.ok('o lembrete de treino fica desligado, e diz onde ligar', 'desligado até você ligar' in t and not p.evaluate("LEMB.cfg().treino.on"))
        R.ok('sem conta: nao promete curtida nem duelo', 'urtidas' not in t and 'duelos' not in t and 'Fim do descanso' in t, t)
        R.ok('nada ligado antes do toque', p.evaluate("__pede.length===0 && !PUSHDEV.on() && !LEMB.cfg().resumo.on"))
        toca(p, ATIVAR, 1200)
        R.ok('o pedido do iPhone sai uma vez, dentro do toque', p.evaluate("JSON.stringify(__pede)") == '[true]', p.evaluate("__pede"))
        R.ok('ligou: a folha fecha e avisa', p.evaluate(TITULO) == '' and 'Avisos ativados' in p.evaluate(TOAST), p.evaluate(TOAST))
        R.ok('o aparelho ficou registrado na conta', p.evaluate("PUSHDEV.on() && PUSHDEV.tok()==='TOK-NOVO'") and bool(A.fb.get('/usuarios/NOVO1/fcm/TOK-NOVO')), A.fb.get('/usuarios/NOVO1'))
        p.wait_for_timeout(3000)
        l = A.fb.get('/lembretes/NOVO1') or {}
        R.ok('o servidor sabe: resumo semanal sim, lembrete de treino nao', (l.get('resumo') or {}).get('on') is True and (l.get('treino') or {}).get('on') is False, l)
        _recarrega(p)
        R.ok('abriu de novo: nao pergunta mais', p.evaluate(TITULO) == '' and p.evaluate("__pede.length") == 0, p.evaluate(TITULO))
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(900)
        aj = p.evaluate("[...document.querySelectorAll('#main .menu-op')].map(b=>b.textContent)")
        R.ok('sem conta tambem da pra mudar em Ajustes', 'Notificações pushLigado' in aj and 'Lembrete e resumo semanalResumo ligado' in aj, aj)
        toca(p, "[...document.querySelectorAll('#main .menu-op')].find(b=>/^Notificações push/.test(b.textContent))", 900)
        R.ok('...e desligar apaga o registro', not p.evaluate("PUSHDEV.on()") and not A.fb.get('/usuarios/NOVO1/fcm/TOK-NOVO'), A.fb.get('/usuarios/NOVO1/fcm'))
        _recarrega(p)
        R.ok('desligou: continua desligado e sem perguntar', not p.evaluate("PUSHDEV.on()") and p.evaluate(TITULO) == '' and not A.fb.get('/usuarios/NOVO1/fcm/TOK-NOVO'))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 2) as escolhas da folha
    A = Ambiente(pw, {'config': {'pushDescanso': True}})
    try:
        p = _abre(A, _seed())
        R.ok('com conta: curtidas, comentarios, seguidores e duelos', 'Fim do descanso, curtidas, comentários, seguidores e duelos.' in p.evaluate(TEXTO), p.evaluate(TEXTO))
        toca(p, linha('Notificações'), 250)
        R.ok('sem notificacoes, o resumo tambem sai', p.evaluate(LINHAS) == ['Notificações: Desligado', 'Resumo semanal: Desligado'], p.evaluate(LINHAS))
        R.ok('...e o botao diz isso', p.evaluate(ATIVAR + ".textContent") == 'Continuar sem ativar', p.evaluate(ATIVAR + ".textContent"))
        toca(p, linha('Resumo semanal'), 250)
        R.ok('o resumo chega por notificacao: ligar um liga o outro', p.evaluate(LINHAS) == ['Notificações: Ligado', 'Resumo semanal: Ligado'], p.evaluate(LINHAS))
        toca(p, linha('Resumo semanal'), 250)
        toca(p, ATIVAR, 1200)
        R.ok('so notificacoes: o resumo fica desligado', p.evaluate("PUSHDEV.on() && !LEMB.cfg().resumo.on"))
        p2 = _abre(A, _seed('U2'))
        toca(p2, AGORA_NAO, 700)
        R.ok('"Agora nao": fecha sem pedir nada', p2.evaluate(TITULO) == '' and p2.evaluate("__pede.length===0 && !('on' in PUSHDEV.get()) && !LEMB.cfg().resumo.on"))
        _recarrega(p2)
        R.ok('...e nao volta na proxima abertura', p2.evaluate(TITULO) == '', p2.evaluate(TITULO))
        p2.evaluate("(()=>{ CONTA.wipeLocal? CONTA.wipeLocal() : 0; })()"); R.ok('...nem trocando de conta no mesmo aparelho', p2.evaluate("ATIVA1.visto()"))
        R.ok('sem erros de JavaScript', not p.erros and not p2.erros, (p.erros + p2.erros)[:2])
    finally:
        A.fecha()

    # ---- 3) recusou, ou a internet falhou no meio
    A = Ambiente(pw, {'config': {'pushDescanso': True}})
    try:
        p = _abre(A, _seed()); p.evaluate("__resp='denied'"); toca(p, ATIVAR, 1000)
        R.ok('recusou no iPhone: explica e nao marca como ligado', 'Sem a permissão' in p.evaluate(TOAST) and not p.evaluate("PUSHDEV.on()") and p.evaluate(TITULO) == '', p.evaluate(TOAST))
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(900)
        toca(p, "[...document.querySelectorAll('#main .menu-op')].find(b=>/^Notificações push/.test(b.textContent))", 700)
        R.ok('tentar por Ajustes depois diz onde liberar', 'Ajustes do iPhone' in p.evaluate(TOAST), p.evaluate(TOAST))
        p3 = _abre(A, _seed('U3')); p3.evaluate("(()=>{ const s=PUSH.sdk; PUSH.sdk=()=>new Promise(ok=>setTimeout(()=>ok(s()),900)); })()"); toca(p3, ATIVAR, 300); p3.evaluate("UI.fechaFolha(); UI.folha('Outra',[h('div',{},'x')])"); p3.wait_for_timeout(1500)
        R.ok('fechou enquanto ativava e abriu outra janela: a outra continua aberta', p3.evaluate(TITULO) == 'Outra' and p3.evaluate("PUSHDEV.on()"), p3.evaluate(TITULO))
        p2 = _abre(A, _seed('U2')); p2.evaluate("sessionStorage.setItem('quebra','1')"); toca(p2, ATIVAR, 1000)
        R.ok('deixou, mas a rede falhou: diz que termina depois', 'termina de ativar' in p2.evaluate(TOAST) and not p2.evaluate("PUSHDEV.on()"), p2.evaluate(TOAST))
        p2.evaluate("sessionStorage.removeItem('quebra')"); _recarrega(p2)
        R.ok('...e a proxima abertura termina sozinha, sem perguntar', espera(p2, "PUSHDEV.on()", 8) and p2.evaluate("__pede.length") == 0 and bool(A.fb.get('/usuarios/U2/fcm/TOK-NOVO')) and p2.evaluate(TITULO) == '', p2.evaluate("JSON.stringify(PUSHDEV.get())"))
        R.ok('sem erros de JavaScript', not p.erros and not p2.erros, (p.erros + p2.erros)[:2])
    finally:
        A.fecha()

    # ---- 4) quem nao deve ver
    A = Ambiente(pw, {'config': {'pushDescanso': True}})
    try:
        for nome, seed, o in [
            ('ja tem as notificacoes ligadas', _seed(tg_pushDev={'on': 1, 'tok': 'T'}), dict(antes=AVISOS % "'granted'")),
            ('desligou as notificacoes antes', _seed(tg_pushDev={'on': 0}), {}),
            ('ja viu neste aparelho', _seed(visto=True), {}),
            ('bloqueou no navegador', _seed(), dict(ua=UA_ANDROID, antes=AVISOS % "'denied'"))]:
            p = _abre(A, seed, **o); p.wait_for_timeout(900)
            R.ok('nao aparece pra quem ' + nome, p.evaluate(TITULO) == '', p.evaluate(TITULO))
        ativo = {'id': 'a1', 'titulo': 'Peito', 'inicio': AGORA - 60000, 'ex': [{'exId': EX, 'descanso': 90, 'series': [serie('80', '8', ok=False)]}]}
        p = _abre(A, _seed(tg_ativo=ativo)); p.wait_for_timeout(900)
        R.ok('com um treino aberto nao interrompe', p.evaluate(TITULO) == '' and not p.evaluate("ATIVA1.visto()"), p.evaluate(TITULO))
        p = _abre(A, _seed('U9'), antes=NOVO + "document.addEventListener('DOMContentLoaded',()=>{ setTimeout(()=>UI.folha('Outra',[h('div',{},'x')]),900); });")
        p.wait_for_timeout(1500); outra = p.evaluate(TITULO); p.evaluate("UI.fechaFolha()")
        R.ok('com outra janela aberta espera ela fechar', outra == 'Outra' and espera(p, TITULO + "==='Ative os avisos'", 5), [outra, p.evaluate(TITULO)])
    finally:
        A.fecha()

    # ---- 5) iPhone pelo navegador: la nao existe aviso, entao mostra como instalar (uma vez)
    A = Ambiente(pw)
    try:
        p = _abre(A, _seed(), standalone=False); t = p.evaluate(TEXTO)
        R.ok('iPhone no Safari: como instalar', p.evaluate(TITULO) == 'Instale no seu iPhone' and 'Compartilhar no Safari' in t and 'Adicionar à Tela de Início' in t, t)
        R.ok('...com conta: entra com a mesma', 'Entre com a mesma conta' in t, t)
        toca(p, "[...document.querySelectorAll('#folha button')].find(b=>b.textContent==='Entendi')", 600); _recarrega(p)
        R.ok('...e so uma vez', p.evaluate(TITULO) == '', p.evaluate(TITULO))
        t = _abre(A, _seed('U2', conta=False), standalone=False).evaluate(TEXTO)
        R.ok('sem conta: lembra de criar antes, senao os treinos ficam pra tras', 'Crie sua conta antes de instalar' in t, t)
        t = _abre(A, _seed('U3'), standalone=False, ua=UA_IPHONE.replace('Version/27.2', 'CriOS/130.0')).evaluate(TEXTO)
        R.ok('Chrome do iPhone: sem falar de Safari', 'Toque em Compartilhar' in t and 'Safari' not in t, t)
        t = _abre(A, _seed('U4'), standalone=False, ua=UA_IPHONE.split(' Version/')[0] + ' Mobile/15E148 Instagram 300.0').evaluate(TEXTO)
        R.ok('dentro do Instagram: manda abrir no Safari primeiro', 'Abra esta página no Safari' in t, t)
    finally:
        A.fecha()

    # ---- 6) app da loja (Android): a pergunta e' do sistema, e o descanso na tela bloqueada entra na lista
    A = Ambiente(pw, {'config': {'pushDescanso': True}})
    try:
        app = lambda perm, notif: APP + AVISOS % ("'%s'" % perm) + "APP.notif=%s; Object.defineProperty(document,'referrer',{get:()=>'android-app://io.github.chrismello0211.forgex/',configurable:true});" % notif
        cel = lambda uid, perm='default', notif='false', **m: A.celular(_seed(uid, **m), 412, 915, ua=UA_ANDROID, android_app=True, antes=app(perm, notif))
        p = cel('U1'); p.wait_for_timeout(900)
        R.ok('espera a conversa com o app comecar', p.evaluate(TITULO) == '', p.evaluate(TITULO))
        p.evaluate("APP.liga()")
        R.ok('conversou: a folha aparece, com o descanso na tela bloqueada', _abriu(p) and p.evaluate(LINHAS) == ['Notificações: Ligado', 'Resumo semanal: Ligado', 'Descanso na tela bloqueada: Ligado'], p.evaluate(LINHAS))
        toca(p, ATIVAR, 2500)
        R.ok('a pergunta do Android aparece uma vez', p.evaluate("__pediu.filter(x=>x==='avisos').length") == 1, p.evaluate("__pediu"))
        R.ok('liberou: tudo ligado', p.evaluate("PUSHDEV.on() && LEMB.cfg().resumo.on && NATIVO.podeDesc()") and 'Avisos ativados' in p.evaluate(TOAST), p.evaluate(TOAST))
        R.ok('o convite do primeiro treino nao repete a pergunta', p.evaluate("(()=>{ APP.notif=false; NATIVO.info.notif=false; NATIVO.convida(); return !document.getElementById('folha').classList.contains('on'); })()"))
        p = cel('U2', notif='true'); p.evaluate("APP.liga()"); _abriu(p); toca(p, linha('Descanso na tela'), 250); toca(p, ATIVAR, 1500)
        R.ok('Android que ja deixa: nao abre a pergunta, e respeita o descanso desligado', p.evaluate("__pediu.length") == 0 and p.evaluate("PUSHDEV.on() && !NATIVO.podeDesc()"), p.evaluate("__pediu"))
        p = cel('U3'); p.evaluate("NATIVO.pede=q=>{ __pediu.push(q); const f=document.hasFocus.bind(document); document.hasFocus=()=>false; setTimeout(()=>{ document.hasFocus=()=>true; },700); }"); p.evaluate("APP.liga()"); _abriu(p); n = p.evaluate("APP.de('oi').length"); toca(p, ATIVAR, 1900)
        R.ok('recusou no Android: o site confere com o app, percebe e explica', p.evaluate("APP.de('oi').length") == n + 1 and 'Sem a permissão' in p.evaluate(TOAST) and not p.evaluate("PUSHDEV.on()") and p.evaluate("__pede.length") == 0, [p.evaluate(TOAST), p.evaluate("__pede")])
        p = cel('U4'); p.evaluate("APP.liga()"); _abriu(p); toca(p, AGORA_NAO, 700)
        R.ok('"Agora nao" no app: nada muda, e nada e pedido', p.evaluate("__pediu.length===0 && __pede.length===0 && LS.get('natDesc',null)===null && !('on' in PUSHDEV.get())"), p.evaluate("__pediu"))
        p = cel('U5', notif='true'); p.evaluate("SAUDE.oi=()=>{ SAUDE.st='ok'; }"); p.evaluate("APP.liga()"); _abriu(p); p.wait_for_timeout(700)
        R.ok('celular com Conexao Saude: aparece na lista, desligada', p.evaluate(LINHAS)[3:] == ['Conexão Saúde: Desligado'], p.evaluate(LINHAS))
        toca(p, linha('Conexão Saúde'), 250); toca(p, ATIVAR, 2200)
        R.ok('...escolheu: abre a explicacao dela depois dos avisos', p.evaluate(TITULO) == 'Conexão Saúde' and p.evaluate("PUSHDEV.on()") and p.evaluate("__pediu.length") == 0, p.evaluate(TITULO))
        R.ok('sem erros de JavaScript', all(not x.erros for x in A.paginas), [x.erros for x in A.paginas if x.erros][:2])
    finally:
        A.fecha()

    # ---- 7) tela pequena, letra grande e nada de undefined
    A = Ambiente(pw)
    try:
        for nome, larg, alt, o in [('iPhone SE', 320, 568, {}), ('Android pequeno', 360, 640, dict(ua=UA_ANDROID)), ('iPhone no Safari', 320, 568, dict(standalone=False))]:
            p = _abre(A, _seed(), largura=larg, altura=alt, **o)
            m = p.evaluate("(()=>{ const f=document.getElementById('folha'), b=f.querySelector('.btn-p'); b.scrollIntoView({block:'center'}); const r=b.getBoundingClientRect(); return {t:f.innerText, larg:f.scrollWidth<=f.clientWidth+1, cabe:r.top>=0 && r.bottom<=innerHeight && r.height>=44, alvo:[...f.querySelectorAll('.at1-l')].every(l=>l.getBoundingClientRect().height>=44)}; })()")
            R.ok(nome + ': tudo cabe e o botao fica ao alcance', m['larg'] and m['cabe'] and m['alvo'], {k: v for k, v in m.items() if k != 't'})
            R.ok(nome + ': sem undefined, null ou NaN', not any(x in m['t'] for x in ('undefined', 'null', 'NaN')), m['t'])
    finally:
        A.fecha()
