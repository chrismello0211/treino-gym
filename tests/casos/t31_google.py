# -*- coding: utf-8 -*-
"""Entrar com o Google: ida, volta e o que acontece com os dados em cada situacao. O Google e o Identity Toolkit sao
simulados aqui (mesmos campos e erros da API de verdade)."""
import base64, hashlib, json, urllib.parse
from base import Ambiente, cfg_base, semente, treino, serie, ex_de_peso, toca, espera, AGORA, UA_ANDROID, UA_IPHONE

NOME = 'Entrar com o Google'
CLI = '614727735456-dd5b59p5235nv0dc14tp72m5bkor1f0n.apps.googleusercontent.com'
EX = ex_de_peso(1)[0]
LIGA = 'window.__gooTeste=1;'


def b64(o):
    return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')


class Nuvem:
    """accounts:* do Firebase Auth + a pagina do Google."""

    def __init__(self, A, **contas):
        self.A = A
        self.contas = contas              # uid -> {'email','prov':[...], 'google': id}
        self.google = dict(id='g1', email='ana.souza@gmail.com', nome='Ana', cancela=False, nonce=None, state=None)
        self.pedidos = []
        self.idas = []
        self.falha = None
        self.gastos = set()               # cada bilhete vale uma vez so
        self.segura = None                # trecho de endereco cuja resposta fica presa (rede lenta)
        self.presas = []
        self.n = 0

    def dono(self, tok):
        u = tok.replace('tok-', '').split('.')[0]
        return u if u in self.contas else None

    def rota(self, r, req):
        u = req.url
        if self.segura and self.segura in u and req.method != 'PUT':
            self.presas.append((r, req)); return None
        if u.startswith('https://accounts.google.com/o/oauth2/v2/auth?'):
            q = {k: v[0] for k, v in urllib.parse.parse_qs(u.split('?', 1)[1]).items()}
            self.idas.append(q)
            g = self.google
            st = g['state'] or q['state']
            if g['cancela']:
                f = urllib.parse.urlencode({'error': 'access_denied', 'state': st})
            else:
                c = {'iss': 'https://accounts.google.com', 'aud': q['client_id'], 'sub': g['id'], 'email': g['email'], 'email_verified': True,
                     'nonce': g['nonce'] or q['nonce'], 'given_name': g['nome'], 'name': g['nome'] + ' Souza', 'picture': 'https://x/y.jpg'}
                f = urllib.parse.urlencode({'state': st, 'id_token': b64({'alg': 'RS256'}) + '.' + b64(c) + '.assin', 'authuser': 0, 'prompt': 'select_account'})
            return r.fulfill(status=200, content_type='text/html', body='<script>location.replace(%s)</script>' % json.dumps(q['redirect_uri'] + '#' + f))
        if 'identitytoolkit.googleapis.com' in u:
            acao = u.split('accounts:')[1].split('?')[0]
            c = json.loads(req.post_data or '{}')
            self.pedidos.append((acao, c))
            if self.falha:
                return r.fulfill(status=400, content_type='application/json', body=json.dumps({'error': {'message': self.falha}}))
            code, d = getattr(self, 'a_' + acao)(c)
            return r.fulfill(status=code, content_type='application/json', body=json.dumps(d))
        if 'securetoken.googleapis.com' in u:
            return r.fulfill(status=400, content_type='application/json', body='{}')
        return self.A.fb.rota(r, req)

    def resposta(self, uid, **mais):
        self.n += 1
        c = self.contas[uid]
        return 200, dict({'localId': uid, 'email': c.get('email', ''), 'idToken': 'tok-%s.%d' % (uid, self.n), 'refreshToken': 'r-' + uid, 'expiresIn': '3600'}, **mais)

    def a_signUp(self, c):
        self.contas['novoanon'] = {'email': '', 'prov': []}
        return self.resposta('novoanon')

    def a_signInWithIdp(self, c):
        q = {k: v[0] for k, v in urllib.parse.parse_qs(c['postBody']).items()}
        p = q['id_token'].split('.')[1]
        g = json.loads(base64.urlsafe_b64decode(p + '=' * (-len(p) % 4)))
        # como no Firebase de verdade: bilhete com "nonce" exige o numero original, e nao pode ser usado duas vezes
        ruim = lambda m: (400, {'error': {'code': 400, 'message': 'MISSING_OR_INVALID_NONCE : ' + m}})
        if 'nonce' not in q:
            return ruim('Nonce is missing in the request.')
        if hashlib.sha256(q['nonce'].encode()).hexdigest() != g['nonce']:
            return ruim('The nonce in ID Token "%s" does not match the SHA256 hash of the raw nonce "%s" in the request.' % (g['nonce'], q['nonce']))
        if q['id_token'] in self.gastos:
            return ruim('Duplicate credential received. Please try again with a new credential.')
        self.gastos.add(q['id_token'])
        dono = next((u for u, x in self.contas.items() if x.get('google') == g['sub']), None)
        mesmo = next((u for u, x in self.contas.items() if x.get('email') == g['email']), None)
        if c.get('idToken'):
            eu = self.dono(c['idToken'])
            if dono and dono != eu:
                return 200, {'errorMessage': 'FEDERATED_USER_ID_ALREADY_LINKED', 'providerId': 'google.com', 'email': g['email'], 'oauthIdToken': q['id_token']}   # com returnIdpCredential o erro vem assim
            if mesmo and mesmo != eu:
                return 400, {'error': {'message': 'EMAIL_EXISTS'}}
            x = self.contas[eu]
            x['google'] = g['sub']; x['prov'] = sorted(set(x['prov'] + ['google.com'])); x['email'] = x.get('email') or g['email']
            return self.resposta(eu, federatedId='https://accounts.google.com/' + g['sub'])
        if dono:
            return self.resposta(dono)
        if mesmo:
            x = self.contas[mesmo]
            if x.get('outroServidor'):
                return 200, {'needConfirmation': True, 'email': g['email'], 'verifiedProvider': ['password']}
            x['google'] = g['sub']; x['prov'] = ['google.com']            # e-mail nunca confirmado: a senha cai
            return self.resposta(mesmo)
        self.contas['novo1'] = {'email': g['email'], 'prov': ['google.com'], 'google': g['sub']}
        return self.resposta('novo1', isNewUser=True)

    def a_lookup(self, c):
        x = self.contas.get(self.dono(c['idToken']) or '')
        if x is None:
            return 400, {'error': {'message': 'INVALID_ID_TOKEN'}}
        return 200, {'users': [{'localId': self.dono(c['idToken']), 'email': x.get('email', ''), 'providerUserInfo': [{'providerId': p} for p in x['prov']]}]}

    def a_update(self, c):
        uid = self.dono(c['idToken']); x = self.contas[uid]
        x['prov'] = sorted(set(x['prov'] + ['password'])); x['senha'] = c['password']; x['email'] = c['email']
        return self.resposta(uid)

    def a_signInWithPassword(self, c):
        u = next((u for u, x in self.contas.items() if x.get('email') == c['email'] and x.get('senha') == c['password']), None)
        return self.resposta(u) if u else (400, {'error': {'message': 'INVALID_LOGIN_CREDENTIALS'}})

    def a_delete(self, c):
        self.contas.pop(self.dono(c['idToken']), None)
        return 200, {}


def _cel(A, N, seed, ua=UA_ANDROID, antes=LIGA, **k):
    return A.celular(seed, 412, 915, ua=ua, externo=N.rota, antes=antes, **k)


def _pronto(p, ms=1500):
    p.wait_for_function('typeof UI!=="undefined" && !!document.querySelector("#main *")', timeout=15000); p.wait_for_timeout(ms)


FOLHA = "(document.querySelector('#folha').classList.contains('on')? document.querySelector('#folha').innerText : '')"
TOAST = "(document.querySelector('#toast').textContent||'')"


def rodar(pw, R):
    # ---- 1) aparelho novo, Google novo: um toque e a conta esta pronta
    A = Ambiente(pw); N = Nuvem(A)
    try:
        p = _cel(A, N, {})
        R.ok('primeira tela: botao do Google, sem precisar digitar nome', p.evaluate("UI.telaAtual") == 'boasVindas' and p.evaluate("!!document.querySelector('.bt-goo')"))
        x = p.evaluate("(()=>{ const b=document.querySelector('.bt-goo').getBoundingClientRect(); return [b.left>=0, b.right<=innerWidth, b.height>=44]; })()")
        R.ok('...do tamanho certo', all(x), x)
        toca(p, "document.querySelector('.bt-goo')", 2500); _pronto(p)
        q = N.idas[0]
        R.ok('ida: bilhete assinado, so e-mail e nome, com protecao contra resposta trocada', q['response_type'] == 'id_token' and q['scope'] == 'openid email profile' and q['client_id'] == CLI and len(q['state']) == 40 and len(q['nonce']) == 64 and q['prompt'] == 'select_account' and q['redirect_uri'] == A.srv.url + '/', q)
        r = p.evaluate("({tela:UI.telaAtual, p:S.perfil, uid:S.auth&&S.auth.uid, prov:S.auth&&S.auth.prov, hash:location.hash, goo:localStorage.getItem('tg_goo'), termos:TERMOS.aceitou()})")
        R.ok('volta: conta criada, no Inicio, com nome e e-mail', r['tela'] == 'inicio' and r['p']['nome'] == 'Ana' and r['p']['email'] == 'ana.souza@gmail.com' and r['uid'] == 'novo1' and r['prov'] == ['google.com'] and r['termos'], r)
        R.ok('...o bilhete some do endereco e nao pode ser usado de novo', r['hash'] == '' and r['goo'] is None and 'id_token' not in p.url)
        R.ok('...e a foto do Google nao e copiada', not r['p'].get('foto'))
        R.ok('...e ja oferece escolher o nome de usuario', espera(p, FOLHA + ".includes('nome de usuário')", 4), p.evaluate(FOLHA)[:80])
        R.ok('o perfil sobe pra conta nova', espera(p, "S.fila.length===0", 6) and (A.fb.get('/usuarios/novo1/app/perfil') or {}).get('email') == 'ana.souza@gmail.com', A.fb.get('/usuarios/novo1/app'))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 2) quem ja treinava sem login: liga o Google e nada sai do lugar
    A = Ambiente(pw); N = Nuvem(A, ANON={'email': '', 'prov': []})
    try:
        ts = {'t%d' % i: treino('t%d' % i, i + 1, 'Treino', [(EX, [serie('50', '10')])]) for i in range(3)}
        p = _cel(A, N, {'tg_cfg': cfg_base(), 'tg_perfil': {'nome': 'Zé', 'criado': 1}, 'tg_treinos': ts, 'tg_auth': {'uid': 'ANON', 'idToken': 'tok-ANON.0', 'refreshToken': 'x', 'exp': AGORA + 10 ** 9}})
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(500)
        toca(p, "document.querySelector('#main .bt-goo')", 2500); _pronto(p)
        ped = [c for a, c in N.pedidos if a == 'signInWithIdp']
        r = p.evaluate("({uid:S.auth.uid, n:Object.keys(S.treinos).length, nome:S.perfil.nome, email:S.perfil.email, tela:UI.telaAtual})")
        R.ok('conta sem login + Google: mesma conta, treinos no lugar', r['uid'] == 'ANON' and r['n'] == 3 and r['nome'] == 'Zé' and r['email'] == 'ana.souza@gmail.com' and len(ped) == 1 and ped[0].get('idToken') == 'tok-ANON.0', (r, len(ped)))
        p.evaluate("UI.fechaFolha(); UI.vai('config')"); p.wait_for_timeout(500)
        t = p.evaluate("document.querySelector('#main').innerText")
        R.ok('Ajustes: Google ligado e opcao de criar senha', 'Conectado como ana.souza@gmail.com' in t.replace('\n', ' ') and p.evaluate("document.querySelector('#cfg-goo .chip').textContent") == 'Ligado' and p.evaluate("!!document.querySelector('#cfg-senha')"), t[:300])
        # criar senha: confirma com o Google e so entao pede a senha
        toca(p, "document.querySelector('#cfg-senha')", 2500); _pronto(p)
        R.ok('criar senha: confirma com o Google antes', 'Criar senha' in p.evaluate(FOLHA) and p.evaluate("S.auth.uid") == 'ANON', p.evaluate(FOLHA)[:80])
        p.locator('#folha input[type=password]').fill('segredo9'); toca(p, "[...document.querySelectorAll('#folha .btn-p')].find(b=>/Salvar/.test(b.textContent))", 1500)
        R.ok('...senha criada na mesma conta, com os dois jeitos de entrar', N.contas['ANON']['prov'] == ['google.com', 'password'] and p.evaluate("S.auth.prov.length") == 2 and not p.evaluate("!!document.querySelector('#cfg-senha')"), N.contas['ANON'])
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 3) aparelho com treinos sem login, mas esse Google ja tem conta: pergunta antes de trocar
    nuvem = {'usuarios': {'ANA': {'app': {'perfil': {'nome': 'Ana', 'user': 'ana', 'email': 'ana.souza@gmail.com', 'prov': 'google', 'criado': 1, 'atualizado': 5}, 'cfg': dict(cfg_base(), atualizado=5)},
                                 'treinos': {'n1': treino('n1', 3, 'Da nuvem', [(EX, [serie('70', '8')])])}}}}
    A = Ambiente(pw, nuvem); N = Nuvem(A, ANON={'email': '', 'prov': []}, ANA={'email': 'ana.souza@gmail.com', 'prov': ['google.com'], 'google': 'g1'})
    try:
        s = {'tg_cfg': cfg_base(), 'tg_perfil': {'nome': 'Zé', 'criado': 1}, 'tg_treinos': {'t1': treino('t1', 1, 'Local', [(EX, [serie('50', '10')])])}, 'tg_auth': {'uid': 'ANON', 'idToken': 'tok-ANON.0', 'refreshToken': 'x', 'exp': AGORA + 10 ** 9}}
        p = _cel(A, N, s)
        p.evaluate("CONTA.folhaEntrar()"); p.wait_for_timeout(400)
        toca(p, "document.querySelector('#folha .bt-goo')", 2500); _pronto(p)
        t = p.evaluate(FOLHA)
        R.ok('Google que ja tem conta: explica e pergunta', 'já tem conta' in t and 'ana.souza@gmail.com' in t and 'O treino registrado aqui sem login não vai junto' in t, t)
        R.ok('...sem mexer em nada antes da resposta', p.evaluate("S.auth.uid") == 'ANON' and p.evaluate("!!S.treinos.t1"))
        toca(p, "[...document.querySelectorAll('#folha .btn')].find(b=>/Continuar como/.test(b.textContent))", 600)
        R.ok('continuar como estou: tudo igual', p.evaluate("S.auth.uid") == 'ANON' and p.evaluate("!!S.treinos.t1") and p.evaluate(FOLHA) == '')
        p.evaluate("GOOGLE.vai('entrar')"); p.wait_for_timeout(2500); _pronto(p)
        # na segunda ida voltou outro Google: nao entra na conta que a pessoa tinha confirmado
        N.google.update(id='g9', email='outra@gmail.com'); N.contas['OUTRA'] = {'email': 'outra@gmail.com', 'prov': ['google.com'], 'google': 'g9'}
        toca(p, "[...document.querySelectorAll('#folha .btn-p')].find(b=>/Entrar nessa/.test(b.textContent))", 3000); _pronto(p)
        R.ok('voltou com outro Google: pergunta de novo, sem trocar', p.evaluate("S.auth.uid") == 'ANON' and 'outra@gmail.com' in p.evaluate(FOLHA) and p.evaluate("!!S.treinos.t1"), p.evaluate(FOLHA)[:160])
        N.google.update(id='g1', email='ana.souza@gmail.com')
        toca(p, "[...document.querySelectorAll('#folha .btn')].find(b=>/Continuar como/.test(b.textContent))", 600)
        p.evaluate("GOOGLE.vai('entrar')"); p.wait_for_timeout(2500); _pronto(p)
        toca(p, "[...document.querySelectorAll('#folha .btn-p')].find(b=>/Entrar nessa/.test(b.textContent))", 3000); _pronto(p)
        r = p.evaluate("({uid:S.auth.uid, t:Object.keys(S.treinos), nome:S.perfil.nome, user:S.perfil.user})")
        R.ok('entrar: passa a mostrar os treinos de la, sem misturar', r['uid'] == 'ANA' and r['t'] == ['n1'] and r['nome'] == 'Ana' and r['user'] == 'ana', r)
        R.ok('...com um bilhete novo, ja na conta certa do Google', N.idas[-1].get('login_hint') == 'ana.souza@gmail.com' and 'prompt' not in N.idas[-1], N.idas[-1])
        R.ok('conta que nasceu no Google: sem aviso de senha', 'senha' not in p.evaluate(FOLHA))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 3b) rede lenta: a resposta da conta antiga chega depois da troca de conta (vale pra e-mail e Google)
    A = Ambiente(pw, {'usuarios': {'ANON': {'treinos': {'t1': treino('t1', 1, 'Local', [(EX, [serie('50', '10')])])}, 'medidas': {'m1': {'id': 'm1', 'data': 1, 'peso': 80, 'atualizado': 9}}}}})
    N = Nuvem(A, ANON={'email': '', 'prov': []}, ANA={'email': 'ana.souza@gmail.com', 'prov': ['google.com'], 'google': 'g1'})
    try:
        N.segura = '/usuarios/ANON.json'
        p = _cel(A, N, {'tg_cfg': cfg_base(), 'tg_perfil': {'nome': 'Zé', 'criado': 1}, 'tg_auth': {'uid': 'ANON', 'idToken': 'tok-ANON.0', 'refreshToken': 'x', 'exp': AGORA + 10 ** 9}})
        R.ok('rede lenta: o download da conta antiga ainda esta a caminho', espera(p, "S.auth.uid==='ANON'", 3) and len(N.presas) >= 1, len(N.presas))
        p.evaluate("CONTA.wipeLocal(); S.auth={uid:'ANA', idToken:'tok-ANA.0', refreshToken:'x', exp:Date.now()+1e9}; salva('auth')")
        N.segura = None
        for r, req in N.presas: A.fb.rota(r, req)
        N.presas.clear(); p.wait_for_timeout(1200)
        r = p.evaluate("({uid:S.auth.uid, t:Object.keys(S.treinos), m:Object.keys(S.medidas), p:S.perfil})")
        R.ok('...e quando chega, nada dela entra na conta nova', r['uid'] == 'ANA' and r['t'] == [] and r['m'] == [] and not r['p'], r)
        # renovacao do login da conta antiga chegando atrasada
        N.segura = 'securetoken.googleapis.com'
        p.evaluate("(()=>{ S.auth={uid:'ANON', idToken:'velho', refreshToken:'r-ANON', exp:1}; window.__tk=null; NET.token().then(x=>{ window.__tk=[x]; }); })()")
        p.wait_for_timeout(400)
        p.evaluate("(()=>{ S.auth={uid:'ANA', idToken:'tok-ANA.0', refreshToken:'x', exp:Date.now()+1e9}; })()")
        N.segura = None; preso = len(N.presas)
        for r, req in N.presas: r.fulfill(status=200, content_type='application/json', body=json.dumps({'id_token': 'tok-ANON.99', 'refresh_token': 'r2', 'expires_in': '3600'}))
        N.presas.clear()
        R.ok('...nem o login renovado da antiga entra no lugar do novo', espera(p, "!!window.__tk", 4) and preso == 1 and p.evaluate("window.__tk[0]") is None and p.evaluate("S.auth.idToken") == 'tok-ANA.0', (preso, p.evaluate("[window.__tk, S.auth.idToken]")))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 3c) tem treino no aparelho, mas a conta de fundo ainda nao tinha nascido (sem internet no comeco)
    A = Ambiente(pw); N = Nuvem(A)
    try:
        p = _cel(A, N, {'tg_cfg': cfg_base(), 'tg_perfil': {'nome': 'Zé', 'criado': 1}, 'tg_treinos': {'t1': treino('t1', 1, 'Local', [(EX, [serie('50', '10')])])}})
        p.evaluate("(()=>{ S.auth=null; localStorage.removeItem('tg_auth'); })()")
        p.evaluate("GOOGLE.vai('entrar')"); p.wait_for_timeout(2500); _pronto(p)
        r = p.evaluate("({uid:S.auth&&S.auth.uid, t:Object.keys(S.treinos), nome:S.perfil.nome, email:S.perfil.email})")
        ped = [c for a, c in N.pedidos if a == 'signInWithIdp']
        R.ok('treino feito antes da conta nascer: fica no aparelho e vai junto', r['uid'] == 'novoanon' and r['t'] == ['t1'] and r['nome'] == 'Zé' and r['email'] == 'ana.souza@gmail.com' and ped and ped[0].get('idToken'), (r, len(ped)))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 4) conta antiga de e-mail e senha: ligada por dentro mantem a senha; entrando de fora, avisa que ela mudou
    antiga = {'usuarios': {'BIA': {'app': {'perfil': {'nome': 'Bia', 'user': 'bia', 'email': 'ana.souza@gmail.com', 'criado': 1, 'atualizado': 5}, 'cfg': dict(cfg_base(), atualizado=5)},
                                  'treinos': {'b1': treino('b1', 3, 'Antigo', [(EX, [serie('70', '8')])])}}}}
    A = Ambiente(pw, json.loads(json.dumps(antiga))); N = Nuvem(A, BIA={'email': 'ana.souza@gmail.com', 'prov': ['password'], 'senha': 'velha1'})
    try:
        p = _cel(A, N, {'tg_cfg': cfg_base(), 'tg_perfil': {'nome': 'Bia', 'user': 'bia', 'email': 'ana.souza@gmail.com', 'criado': 1}, 'tg_auth': {'uid': 'BIA', 'idToken': 'tok-BIA.0', 'refreshToken': 'x', 'exp': AGORA + 10 ** 9}})
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(900)
        R.ok('conta com senha: Ajustes oferece ligar o Google', p.evaluate("document.querySelector('#cfg-goo .chip').textContent") == 'Ligar' and not p.evaluate("!!document.querySelector('#cfg-senha')"))
        toca(p, "document.querySelector('#cfg-goo')", 2500); _pronto(p)
        R.ok('ligou: a senha continua valendo', N.contas['BIA']['prov'] == ['google.com', 'password'] and p.evaluate("S.auth.uid") == 'BIA' and 'ligado' in p.evaluate(TOAST), (N.contas['BIA'], p.evaluate(TOAST)))
        R.ok('...e o perfil nao muda', p.evaluate("S.perfil.user") == 'bia' and not p.evaluate("S.perfil.prov"))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
    A = Ambiente(pw, json.loads(json.dumps(antiga))); N = Nuvem(A, BIA={'email': 'ana.souza@gmail.com', 'prov': ['password'], 'senha': 'velha1'})
    try:
        p = _cel(A, N, {})
        toca(p, "document.querySelector('.bt-goo')", 4500); _pronto(p, 2600)
        r = p.evaluate("({uid:S.auth.uid, user:S.perfil.user, t:Object.keys(S.treinos), prov:S.perfil.prov})")
        R.ok('conta antiga, aparelho novo: entra na MESMA conta', r['uid'] == 'BIA' and r['user'] == 'bia' and r['t'] == ['b1'] and r['prov'] == 'google', r)
        t = p.evaluate(FOLHA)
        R.ok('...e explica que a senha antiga deixou de valer', 'senha antiga deixou de valer' in t and 'Criar senha nova' in t, t[:200])
        toca(p, "[...document.querySelectorAll('#folha .btn')].find(b=>/Agora não/.test(b.textContent))", 500)
        p.reload(); _pronto(p, 2400)
        R.ok('...uma vez so', 'deixou de valer' not in p.evaluate(FOLHA))
        # apagar a conta sem senha
        p.evaluate("UI.fechaFolha(true); CONTA.apagar()"); p.wait_for_timeout(500)
        t = p.evaluate(FOLHA)
        R.ok('apagar conta do Google: confirma com o Google, sem pedir senha', 'Confirmar com o Google' in t and p.evaluate("!document.querySelector('#folha input')"), t[:160])
        toca(p, "document.querySelector('#folha .bt-goo')", 2500); _pronto(p)
        R.ok('...voltou confirmado: falta escrever APAGAR', 'Escreva APAGAR' in p.evaluate(FOLHA) and p.evaluate("document.querySelectorAll('#folha input').length") == 1 and 'BIA' in N.contas, p.evaluate(FOLHA)[:120])
        p.locator('#folha input').fill('APAGAR'); toca(p, "document.querySelector('#folha .btn-err')", 3500); _pronto(p)
        R.ok('...apagou a credencial e os dados', 'BIA' not in N.contas and not A.fb.get('/usuarios/BIA') and p.evaluate("UI.telaAtual") == 'boasVindas', (list(N.contas), A.fb.get('/usuarios/BIA')))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 5) o que pode dar errado
    A = Ambiente(pw, json.loads(json.dumps(antiga))); N = Nuvem(A, CAIO={'email': 'caio@x.com', 'prov': ['password']}, BIA={'email': 'ana.souza@gmail.com', 'prov': ['password'], 'outroServidor': True})
    try:
        s = {'tg_cfg': cfg_base(), 'tg_perfil': {'nome': 'Caio', 'user': 'caio', 'email': 'caio@x.com', 'criado': 1}, 'tg_treinos': {'t1': treino('t1', 1, 'Local', [(EX, [serie('50', '10')])])}, 'tg_auth': {'uid': 'CAIO', 'idToken': 'tok-CAIO.0', 'refreshToken': 'x', 'exp': AGORA + 10 ** 9}}
        p = _cel(A, N, s)

        def igual(nome, trecho):
            r = p.evaluate("({uid:S.auth&&S.auth.uid, t:!!S.treinos.t1, tela:UI.telaAtual, hash:location.hash, goo:localStorage.getItem('tg_goo')})")
            R.ok(nome, r['uid'] == 'CAIO' and r['t'] and r['tela'] == 'inicio' and r['hash'] == '' and r['goo'] is None and trecho in p.evaluate(TOAST), (r, p.evaluate(TOAST)))

        N.google['cancela'] = True
        p.evaluate("GOOGLE.vai('entrar')"); p.wait_for_timeout(1500); _pronto(p, 900)
        igual('cancelou no Google: volta como estava', 'cancelada'); N.google['cancela'] = False
        N.google['state'] = 'f' * 40
        p.evaluate("GOOGLE.vai('entrar')"); p.wait_for_timeout(1500); _pronto(p, 900)
        igual('resposta que nao e a deste aparelho: recusada', 'expirou'); N.google['state'] = None
        N.google['nonce'] = 'x' * 40
        p.evaluate("GOOGLE.vai('entrar')"); p.wait_for_timeout(1500); _pronto(p, 900)
        igual('bilhete de outra ida: recusado', 'conferir'); N.google['nonce'] = None
        n0 = len([1 for a, _ in N.pedidos if a == 'signInWithIdp'])
        R.ok('...sem nem chegar no Firebase', n0 == 0, n0)
        p.evaluate("GOOGLE.vai('entrar')"); p.wait_for_timeout(1500); _pronto(p, 1200)
        igual('Google de outra conta, ja logado: explica e nao troca nada', 'já está em outra conta')
        N.falha = 'OPERATION_NOT_ALLOWED'
        p.evaluate("GOOGLE.vai('entrar')"); p.wait_for_timeout(1500); _pronto(p, 1200)
        igual('entrada desligada no Firebase: recado claro', 'desligada'); N.falha = None
        # nenhuma resposta solta no endereco derruba o app
        for hh in ('#id_token=abc', '#state=1&id_token=a.b.c', '#state=&error=access_denied', '#state=1&error=%E0%A4%A'):
            p.goto(A.srv.url + '/' + hh); p.reload(); _pronto(p, 700)
        R.ok('endereco torto nao derruba nem desloga', p.evaluate("S.auth.uid") == 'CAIO' and p.evaluate("UI.telaAtual") == 'inicio' and not p.erros, p.erros[:2])
    finally:
        A.fecha()
    A = Ambiente(pw, json.loads(json.dumps(antiga))); N = Nuvem(A, BIA={'email': 'ana.souza@gmail.com', 'prov': ['password'], 'outroServidor': True})
    try:
        p = _cel(A, N, {})
        toca(p, "document.querySelector('.bt-goo')", 3000); _pronto(p, 900)
        R.ok('e-mail que o Google nao garante: pede a senha primeiro', p.evaluate("UI.telaAtual") == 'boasVindas' and 'Entre com a senha' in p.evaluate(TOAST) and not p.evaluate("!!(S.auth&&S.auth.uid==='BIA')"), p.evaluate(TOAST))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---- 6) onde aparece
    A = Ambiente(pw); N = Nuvem(A)
    try:
        p = _cel(A, N, {}, antes='')
        R.ok('endereco nao cadastrado no Google: o botao nao aparece', not p.evaluate("!!document.querySelector('.bt-goo')") and p.evaluate("UI.telaAtual") == 'boasVindas')
        p = _cel(A, N, {}, ua=UA_IPHONE, standalone=True)
        R.ok('iPhone instalado: sem o botao por enquanto', not p.evaluate("!!document.querySelector('.bt-goo')"))
        p.evaluate("CONTA.folhaEntrar()"); p.wait_for_timeout(400)
        t = p.evaluate(FOLHA)
        R.ok('...e a tela de entrar ensina o caminho de quem usa Google', 'Criou a conta com o Google?' in t and 'Criar senha' in t, t)
        p = _cel(A, N, semente('CHRIS', user='chris_mello', tg_perfil={'nome': 'Chris', 'user': 'chris_mello', 'email': 'c@x.com', 'criado': 1}), ua=UA_IPHONE, standalone=True)
        p.evaluate("UI.vai('config')"); p.wait_for_timeout(600)
        R.ok('iPhone do dono do app: da pra testar pelos Ajustes', p.evaluate("!!document.querySelector('#cfg-goo')"))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
