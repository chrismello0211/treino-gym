# -*- coding: utf-8 -*-
"""Comentarios (v11.49): balao com destaque e previa no cartao, folha nova (autor, @mencoes, Responder, reacoes, enviar,
excluir, ao vivo), seguir/silenciar a conversa, conversa no sino, bloqueado some, e quem o servidor avisa (push)."""
import json, subprocess, time
from base import Ambiente, semente, cfg_base, ex_de_peso, toca, espera, AGORA, DIA, UA_IPHONE, RAIZ

NOME = 'Comentarios e conversas'
H = 3600000
M = 60000


def _post(pid, ini, tit, ex):
    return {'id': pid, 'inicio': ini, 'fim': ini + H, 'titulo': tit, 'nome': 'Rafael', 'user': 'rafa', 'v': 2, 'volume': 5200, 'series': 16,
            'recordes': 1, 'atualizado': 1, 'ex': [{'id': ex, 'n': 'Supino', 's': 4}]}


def _arvore(ex):
    return {
        'perfis': {'CHRIS': {'user': 'chris', 'nome': 'Chris'}, 'RAFA': {'user': 'rafa', 'nome': 'Rafael'}, 'ANA': {'user': 'ana', 'nome': 'Ana'},
                   'BIA': {'user': 'bia', 'nome': 'Bia'}, 'ZE': {'user': 'ze', 'nome': 'Zé'}},
        'seguindo': {'CHRIS': {'RAFA': {'user': 'rafa', 'nome': 'Rafael', 'ts': AGORA - 40 * DIA}}},
        'seguidores': {'RAFA': {'CHRIS': True}},
        'feed': {'RAFA': {'r1': _post('r1', AGORA - 5 * H, 'Treino A — Peito', ex), 'r2': _post('r2', AGORA - 3 * DIA, 'Treino B — Costas', ex)}},
        'comentarios': {
            'RAFA': {'r1': {'c1': {'uid': 'CHRIS', 'user': 'chris', 'nome': 'Chris', 'txt': 'Que carga hein!', 'ts': AGORA - 4 * H},
                            'c2': {'uid': 'ANA', 'user': 'ana', 'nome': 'Ana', 'txt': '@chris ele ta voando', 'ts': AGORA - 3 * H},
                            'c3': {'uid': 'RAFA', 'user': 'rafa', 'nome': 'Rafael', 'txt': 'Valeu galera!', 'ts': AGORA - 2 * H},
                            'c4': {'uid': 'ZE', 'user': 'ze', 'nome': 'Zé', 'txt': 'comentario do bloqueado', 'ts': AGORA - 90 * M}}},
            'CHRIS': {'t1': {'k1': {'uid': 'ANA', 'user': 'ana', 'nome': 'Ana', 'txt': 'Monstro demais!', 'ts': AGORA - 30 * M}}}}}


def _servidor(caso):
    """Roda functions/conversa-logica.js com um banco de mentira e devolve [{uid, title}]."""
    js = """
const {destinatarios}=require(%s); const C=JSON.parse(process.argv[1]);
destinatarios(Object.assign({}, C, {
  mudo: async (u,k)=>!!(C.mudos||{})[u+'|'+k],
  bloqueio: async (a,b)=>!!(C.bloq||{})[a+'|'+b] || !!(C.bloq||{})[b+'|'+a],
  aprovado: async (d,u)=>!!(C.aprov||{})[u]
})).then(r=>process.stdout.write(JSON.stringify(r.map(x=>({uid:x.uid, title:x.data.title, body:x.data.body, tipo:x.data.tipo})))));
""" % json.dumps(str(RAIZ / 'functions' / 'conversa-logica.js'))
    r = subprocess.run(['node', '-e', js, json.dumps(caso)], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr[:400])
    return json.loads(r.stdout)


def _espera_banco(A, caminho, cond, seg=10):
    fim = time.time() + seg
    while time.time() < fim:
        if cond(A.fb.get(caminho)):
            return True
        time.sleep(0.25)
    return False


CARTAO = "[...document.querySelectorAll('.card')].find(c=>/Treino A — Peito/.test(c.innerText))"


def _no_cartao(p, js, tentativas=6):
    """Le algo do cartao do treino do amigo. O Inicio pode se redesenhar (o feed chegando): espera e tenta de novo."""
    for i in range(tentativas):
        try:
            espera(p, "!!(" + CARTAO + ")", 5)
            return p.evaluate(js)
        except Exception:
            if i == tentativas - 1:
                raise
            p.wait_for_timeout(400)
FOLHA = "document.getElementById('folha-corpo')"


def rodar(pw, R):
    # ---------------- servidor: quem recebe o aviso
    todos = {'c1': {'uid': 'CHRIS', 'ts': 1}, 'c2': {'uid': 'ANA', 'ts': 2}, 'c3': {'uid': 'BIA', 'ts': 3}, 'c9': {'uid': 'ANA', 'ts': 4}}
    base = {'dono': 'RAFA', 'tid': 'r1', 'cid': 'cN', 'c': {'uid': 'PEDRO', 'txt': 'Boa!'}, 'todos': todos, 'tituloFeed': 'Treino A', 'arroba': '@pedro', 'arrobaDono': '@rafa'}
    r = _servidor(base)
    R.ok('servidor: avisa o dono ("comentou em") e cada pessoa da conversa uma vez ("tambem comentou no treino de")',
         [x['uid'] for x in r] == ['RAFA', 'CHRIS', 'ANA', 'BIA'] and r[0]['title'] == '@pedro comentou em Treino A'
         and r[1]['title'] == '@pedro também comentou no treino de @rafa' and all(x['tipo'] == 'comentario' and x['body'] == 'Boa!' for x in r), r)
    r = _servidor(dict(base, c={'uid': 'ANA', 'txt': 'de novo'}))
    R.ok('servidor: quem escreveu nao recebe o proprio aviso', 'ANA' not in [x['uid'] for x in r], r)
    r = _servidor(dict(base, c={'uid': 'RAFA', 'txt': 'Valeu!'}, arroba='@rafa'))
    R.ok('servidor: resposta do dono vai pra conversa ("respondeu na conversa de Treino A") e o dono nao se avisa',
         [x['uid'] for x in r] == ['CHRIS', 'ANA', 'BIA'] and r[0]['title'] == '@rafa respondeu na conversa de Treino A', r)
    r = _servidor(dict(base, mudos={'CHRIS|RAFA_r1': 1, 'RAFA|RAFA_r1': 1}))
    R.ok('servidor: quem silenciou a conversa (inclusive o dono) nao recebe', [x['uid'] for x in r] == ['ANA', 'BIA'], r)
    r = _servidor(dict(base, bloq={'ANA|PEDRO': 1, 'BIA|RAFA': 1}))
    R.ok('servidor: bloqueio com quem escreveu ou com o dono corta o aviso', [x['uid'] for x in r] == ['RAFA', 'CHRIS'], r)
    r = _servidor(dict(base, privado=True, aprov={'CHRIS': 1}))
    R.ok('servidor: conta privada so avisa quem ainda e seguidor aprovado', [x['uid'] for x in r] == ['RAFA', 'CHRIS'], r)
    r = _servidor(dict(base, tituloFeed=None, c={'uid': 'RAFA', 'txt': 'oi'}, arroba='@rafa'))
    R.ok('servidor: sem titulo no feed, a frase continua certa', r and r[0]['title'] == '@rafa respondeu na conversa do treino', r)

    # ---------------- app
    ex = ex_de_peso(1)[0]
    A = Ambiente(pw, _arvore(ex))
    try:
        trs = {'t1': {'id': 't1', 'titulo': 'Treino A', 'inicio': AGORA - DIA, 'fim': AGORA - DIA + H, 'atualizado': 1, 'volume': 3000, 'recordes': 0, 'series': 3,
                      'ex': [{'exId': ex, 'series': [{'tipo': 'N', 'kg': 50, 'reps': 10, 'ok': True}] * 3}]}}
        seed = semente('CHRIS', tg_treinos=trs, tg_comBase=AGORA - 6 * H,
                       tg_social={'seguindo': {'RAFA': {'user': 'rafa', 'nome': 'Rafael'}}, 'notifVisto': AGORA - 3 * DIA, 'bloq': {'ZE': {'nome': 'ze', 'ts': 1}}})
        p = A.celular(seed, ua=UA_IPHONE)
        p.evaluate("RETRO._agoraFixo=new Date(2027,2,15).getTime(); UI.vai('inicio')")
        ok_feed = espera(p, "!!(" + CARTAO + ") && !(" + CARTAO + ").querySelector('.feed-com-prev').hidden", 15)
        R.ok('o feed mostra o treino do amigo com a previa dos comentarios', ok_feed)
        bt = _no_cartao(p, "(()=>{ const b=(" + CARTAO + ").querySelector('.heart.com'); return {c:b.className, l:b.getAttribute('aria-label'), t:b.innerText.trim(), dot:!!b.querySelector('.com-dot'), cheio:b.querySelector('svg').getAttribute('fill')}; })()")
        R.ok('com comentario o balao fica destacado (laranja, preenchido, com o numero)', 'tem' in bt['c'] and bt['t'] == '3' and bt['cheio'] == 'currentColor', bt)
        R.ok('conversa minha com comentario novo: pontinho e "2 novos" no leitor de tela', 'novo' in bt['c'] and bt['dot'] and bt['l'] == '3 comentários, 2 novos. Abrir comentários', bt)
        prev = _no_cartao(p, "(" + CARTAO + ").querySelector('.feed-com-prev').innerText")
        R.ok('a previa mostra os 2 ultimos e "Ver os 3 comentarios" (o bloqueado nao conta nem aparece)',
             '@ana @chris ele ta voando' in prev and '@rafa Valeu galera!' in prev and 'Ver os 3 comentários' in prev and 'bloqueado' not in prev, prev)
        r2 = p.evaluate("(()=>{ const c=[...document.querySelectorAll('.card')].find(c=>/Treino B — Costas/.test(c.innerText)); const b=c.querySelector('.heart.com'); return [b.className, b.innerText.trim(), c.querySelector('.feed-com-prev').hidden]; })()")
        R.ok('sem comentario: balao simples com "Comentar" e sem previa', r2 == ['heart com', 'Comentar', True], r2)

        # folha
        # o Inicio pode se redesenhar no meio do toque (o feed chegando da rede): toca de novo se precisar
        ABRIU = "document.getElementById('folha').classList.contains('on') && document.getElementById('folha').classList.contains('f-com')"
        for _ in range(5):
            espera(p, "!!(" + CARTAO + ")", 5)
            toca(p, "(()=>{ const c=(" + CARTAO + "); return c? c.querySelector('.heart.com') : null; })()", 1500)
            if p.evaluate(ABRIU):
                break
        aberta = p.evaluate(ABRIU)
        R.ok('tocar no balao abre a folha de comentarios (alta, com a caixa de escrever embaixo)', aberta)
        info = p.evaluate("""(()=>{ const its=[...document.querySelectorAll('.cm-it')];
          return {tit:document.getElementById('folha-titulo').innerText, n:its.length, autor:its.filter(x=>x.querySelector('.cm-autor')).map(x=>x.querySelector('.cm-nome').innerText),
            men:[...document.querySelectorAll('.cm-txt .cm-men')].map(x=>x.textContent), novos:its.filter(x=>x.classList.contains('novo')).length,
            meu:its.filter(x=>x.classList.contains('meu')).length, ordem:its.map(x=>x.querySelector('.cm-txt').textContent),
            post:document.querySelector('.cm-post').innerText, sino:!document.querySelector('.cm-sino').hidden}; })()""")
        R.ok('titulo com o total e o treino no topo', ' '.join(info['tit'].split()) == 'Comentários · 3' and 'Treino A — Peito' in info['post'] and 'Treino de @rafa' in info['post'], info)
        R.ok('baloes em ordem e sem o bloqueado', info['ordem'] == ['Que carga hein!', '@chris ele ta voando', 'Valeu galera!'], info)
        R.ok('o dono do treino ganha o selo "autor"', len(info['autor']) == 1 and info['autor'][0].replace(' ', '').replace('\n', '').lower() == '@rafaautor', info)
        R.ok('@mencao destacada e o meu balao diferente', info['men'] == ['@chris'] and info['meu'] == 1, info)
        R.ok('o que chegou depois da ultima visita fica marcado como novo', info['novos'] == 2, info)
        R.ok('quem participa ve o sininho da conversa', info['sino'])
        R.ok('sem "null", "undefined" ou "NaN" na folha', not p.evaluate("/\\b(null|undefined|NaN)\\b/.test(" + FOLHA + ".innerText)"))

        # responder e reacao rapida
        toca(p, "[...document.querySelectorAll('.cm-it')].find(x=>/@ana/.test(x.innerText)).querySelector('.cm-lnk')", 500)
        rsp = p.evaluate("[document.querySelector('.cm-resp').hidden, document.querySelector('.cm-resp').innerText, document.querySelector('.cm-inp').value]")
        R.ok('Responder marca "Respondendo a @ana" e ja coloca @ana na caixa', rsp[0] is False and 'Respondendo a @ana' in rsp[1] and rsp[2] == '@ana ', rsp)
        toca(p, "[...document.querySelectorAll('.cm-reac button')].find(b=>b.textContent==='Bora!')", 300)
        R.ok('reacao rapida entra no texto', p.evaluate("document.querySelector('.cm-inp').value") == '@ana Bora!')
        R.ok('com texto, o botao de enviar acende', p.evaluate("!document.querySelector('.cm-env').disabled"))
        toca(p, "document.querySelector('.cm-env')", 1500)
        grav = [v for v in ((A.fb.get('comentarios/RAFA/r1') or {}).values()) if v.get('uid') == 'CHRIS' and v.get('txt') == '@ana Bora!']
        R.ok('enviar grava no banco (com o meu @) e o balao novo aparece', len(grav) == 1 and grav[0].get('user') == 'chris'
             and p.evaluate("[...document.querySelectorAll('.cm-it.meu .cm-txt')].some(x=>x.textContent==='@ana Bora!')"), grav)
        R.ok('a caixa limpa e a resposta sai', p.evaluate("document.querySelector('.cm-inp').value==='' && document.querySelector('.cm-resp').hidden"))
        R.ok('primeiro comentario: explica ali mesmo que vai receber aviso e como silenciar',
             p.evaluate("(()=>{ const d=document.querySelector('.cm-dica'); return !!d && !d.hidden && /Você vai receber aviso quando alguém responder/.test(d.innerText) && /sininho/.test(d.innerText); })()"))

        # ao vivo: chega comentario de outra pessoa com a folha aberta
        # a hora vem do navegador: na bateria inteira o AGORA ficou minutos pra tras (e o meu comentario usa a hora real)
        A.fb.put('comentarios/RAFA/r1/c7', {'uid': 'BIA', 'user': 'bia', 'nome': 'Bia', 'txt': 'Chegou agora', 'ts': int(p.evaluate("Date.now()")) + 1000})
        vivo = espera(p, "[...document.querySelectorAll('.cm-it')].some(x=>/Chegou agora/.test(x.innerText))", 12)
        R.ok('com a folha aberta, comentario novo chega sozinho (sem recarregar)', vivo)
        R.ok('e entra com animacao, na ordem', p.evaluate("(()=>{ const its=[...document.querySelectorAll('.cm-it')]; const u=its[its.length-1]; return /Chegou agora/.test(u.innerText) && u.classList.contains('entra'); })()"))

        # excluir o meu (dois toques)
        toca(p, "[...document.querySelectorAll('.cm-it.meu')].find(x=>/@ana Bora!/.test(x.innerText)).querySelectorAll('.cm-lnk')[0]", 300)
        txt_bt = p.evaluate("[...document.querySelectorAll('.cm-it.meu')].find(x=>/@ana Bora!/.test(x.innerText)).querySelectorAll('.cm-lnk')[0].textContent")
        ainda = [v for v in ((A.fb.get('comentarios/RAFA/r1') or {}).values()) if v.get('txt') == '@ana Bora!']
        R.ok('excluir pede um segundo toque (nada some no primeiro)', txt_bt == 'Toque de novo pra excluir' and len(ainda) == 1, txt_bt)
        toca(p, "[...document.querySelectorAll('.cm-it.meu')].find(x=>/@ana Bora!/.test(x.innerText)).querySelectorAll('.cm-lnk')[0]", 1200)
        some = not [v for v in ((A.fb.get('comentarios/RAFA/r1') or {}).values()) if v.get('txt') == '@ana Bora!']
        R.ok('no segundo toque o comentario sai do banco e da tela', some and not p.evaluate("[...document.querySelectorAll('.cm-it')].some(x=>/@ana Bora!/.test(x.innerText))"))

        # silenciar a conversa
        toca(p, "document.querySelector('.cm-sino')", 500)
        mudo = _espera_banco(A, 'usuarios/CHRIS/conversaMuda/RAFA_r1', lambda v: bool(v))
        R.ok('sininho silencia a conversa (fica na conta, pro servidor nao avisar)', mudo and p.evaluate("COMENT.estaMudo('RAFA','r1') && document.querySelector('.cm-sino').classList.contains('mudo')"))
        toca(p, "document.querySelector('.cm-sino')", 500)
        volta = _espera_banco(A, 'usuarios/CHRIS/conversaMuda/RAFA_r1', lambda v: v is None)
        R.ok('tocar de novo volta a receber avisos', volta and not p.evaluate("COMENT.estaMudo('RAFA','r1')"))

        # fechou: o cartao atualiza e o pontinho some (ja viu)
        p.evaluate("UI.fechaFolha()"); p.wait_for_timeout(600)
        bt2 = _no_cartao(p, "(()=>{ const b=(" + CARTAO + ").querySelector('.heart.com'); return [b.innerText.trim(), b.classList.contains('novo')]; })()")
        R.ok('ao fechar, o cartao mostra o total novo e o pontinho some', bt2 == ['4', False], bt2)

        # meu treino: o dono pode apagar comentario dos outros e nao tem "Responder" no proprio
        p.evaluate("COMENT.folha('CHRIS','t1','Treino A',()=>{})"); p.wait_for_timeout(1200)
        dono = p.evaluate("(()=>{ const it=document.querySelector('.cm-it'); return [...it.querySelectorAll('.cm-lnk')].map(b=>b.textContent); })()")
        R.ok('no meu treino posso responder e apagar o comentario da galera', 'Responder' in dono and 'Excluir' in dono, dono)
        p.evaluate("UI.fechaFolha()"); p.wait_for_timeout(400)

        # sino: a conversa vira item, e tocar abre a folha
        p.evaluate("UI.vai('notificacoes')"); espera(p, "!document.getElementById('ntf-carr')", 10); p.wait_for_timeout(400)
        lt = p.evaluate("document.getElementById('ntf-lista').innerText")
        R.ok('no sino: "@bia, @ana e o autor também comentaram no treino de @rafa" com o ultimo texto',
             '@bia, @ana e o autor também comentaram no treino de @rafa' in lt and 'Chegou agora' in lt, lt[:400])
        toca(p, "[...document.querySelectorAll('#ntf-lista .ntf-it')].find(x=>/também comentaram no treino de/.test(x.innerText))", 1500)
        R.ok('tocar no item abre a conversa', p.evaluate("document.getElementById('folha').classList.contains('f-com') && /Treino A — Peito/.test(document.querySelector('.cm-post').innerText)"))
        p.evaluate("UI.fechaFolha()"); p.wait_for_timeout(300)
        lt2 = p.evaluate("document.getElementById('ntf-lista').innerText")
        R.ok('comentario no meu treino tambem abre a conversa direto', '@ana comentou em Treino A' in lt2)
        toca(p, "[...document.querySelectorAll('#ntf-lista .ntf-it')].find(x=>/@ana comentou em Treino A/.test(x.innerText))", 1500)
        R.ok('...na folha do meu treino', p.evaluate("document.getElementById('folha').classList.contains('f-com') && /Seu treino/.test(document.querySelector('.cm-post').innerText)"))
        p.evaluate("UI.fechaFolha()"); p.wait_for_timeout(300)

        # conversa silenciada some do sino
        p.evaluate("COMENT.defineMudo('RAFA','r1',true); NOTIF.desenha()"); p.wait_for_timeout(300)
        R.ok('conversa silenciada nao aparece no sino', 'também comentaram no treino de' not in p.evaluate("document.getElementById('ntf-lista').innerText"))
        p.evaluate("COMENT.defineMudo('RAFA','r1',false)")
        anot = p.evaluate("localStorage.getItem('tg_errpego')||''")
        R.ok('sem erros anotados nos comentarios', 'com-' not in anot and 'notif' not in anot, anot[:300])
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()

    # ---------------- quem ainda nao tem nome de usuario: convite em vez da caixa
    A = Ambiente(pw, _arvore(ex))
    try:
        seed = semente('CHRIS', user=None, tg_social={'seguindo': {'RAFA': {'user': 'rafa', 'nome': 'Rafael'}}})
        seed['tg_perfil'] = {'nome': 'Chris', 'email': 'c@x.com', 'criado': 1}
        p = A.celular(seed)
        p.evaluate("COMENT.folha('RAFA','r1','Treino A — Peito',()=>{})"); p.wait_for_timeout(1200)
        t = p.evaluate("document.querySelector('.cm-compor').innerText")
        R.ok('sem nome de usuario: botao "Definir nome de usuário" no lugar da caixa', 'Definir nome de usuário' in t and not p.evaluate("!!document.querySelector('.cm-inp')"), t)
        R.ok('sem erros de JavaScript (sem usuario)', not p.erros, p.erros[:2])
    finally:
        A.fecha()
