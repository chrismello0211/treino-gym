# -*- coding: utf-8 -*-
"""Central de notificacoes: curtidas agrupadas, comentarios, seguidores e pedidos, duelos, novidades, avisos gerais,
resumo da semana, relatorio do mes e recordes; contador no sino, filtros, acoes e aberturas pela notificacao."""
import datetime
from base import Ambiente, semente, cfg_base, ex_de_peso, toca, espera, AGORA, DIA, UA_IPHONE

NOME = 'Central de notificacoes'
H = 3600000


def _arvore():
    ini_mes = datetime.datetime.fromtimestamp(AGORA / 1000).replace(day=1, hour=12, minute=0, second=0, microsecond=0)
    mes_passado = int((ini_mes - datetime.timedelta(days=12)).timestamp() * 1000)
    nomes = {'RAFA': {'user': 'rafa', 'nome': 'Rafael'}, 'CHRIS': {'user': 'chris', 'nome': 'Chris'}}
    arv = {
        'perfis': {'ANA': {'user': 'ana', 'nome': 'Ana'}, 'BIA': {'user': 'bia', 'nome': 'Bia'}, 'RAFA': {'user': 'rafa', 'nome': 'Rafael'},
                   'PEDRO': {'user': 'pedro', 'nome': 'Pedro'}, 'CARLA': {'user': 'carla', 'nome': 'Carla'}, 'CHRIS': {'user': 'chris', 'nome': 'Chris'}},
        'curtidas': {'CHRIS': {'t1': {'ANA': AGORA - H, 'BIA': AGORA - 2 * H, 'RAFA': AGORA - 3 * H}}},
        'comentarios': {'CHRIS': {'t1': {'c1': {'uid': 'ANA', 'user': 'ana', 'txt': 'Monstro demais!', 'ts': AGORA - 30 * 60000}}}},
        'seguidores': {'CHRIS': {'RAFA': True, 'ANA': True, 'PEDRO': True}},
        'seguindo': {'RAFA': {'CHRIS': {'user': 'rafa', 'nome': 'Rafael', 'ts': AGORA - 5 * H}}, 'ANA': {'CHRIS': {'user': 'ana', 'nome': 'Ana', 'ts': AGORA - 40 * DIA}},
                     'PEDRO': {'CHRIS': {'user': 'pedro', 'nome': 'Pedro', 'ts': AGORA - 2 * H}}},
        'pedidos': {'CHRIS': {'PEDRO': {'user': 'pedro', 'nome': 'Pedro', 'ts': AGORA - 2 * H}}},
        'config': {'avisos': {'a1': {'title': 'Manutenção hoje à noite', 'body': 'O app fica fora do ar das 23h às 23h30.', 'ts': AGORA - 4 * H}}},
        'duelos': {
            'dc1': {'id': 'dc1', 'a': 'RAFA', 'b': 'CHRIS', 'por': 'RAFA', 'status': 'convite', 'criado': AGORA - 10 * 60000, 'expira': AGORA + 30 * 60000,
                    'modo': 'superacao', 'titulo': 'Treino A', 'nomes': nomes},
            'df1': {'id': 'df1', 'a': 'CHRIS', 'b': 'RAFA', 'por': 'CHRIS', 'status': 'fim', 'criado': AGORA - 2 * DIA, 'inicio': AGORA - 2 * DIA, 'fim': AGORA - 2 * DIA + H,
                    'modo': 'superacao', 'titulo': 'Treino B', 'nomes': nomes, 'j': {'CHRIS': {'estado': 'concluiu'}, 'RAFA': {'estado': 'concluiu'}},
                    'resultado': {'srv': True, 'v': 4, 'ordem': ['CHRIS', 'RAFA'], 'pts': {'CHRIS': 104, 'RAFA': 97}, 'venc': 'CHRIS'}}}
    }
    return arv, mes_passado


def _treinos(ex, mes_passado):
    def t(tid, ini, titulo, rec=0):
        return {'id': tid, 'titulo': titulo, 'inicio': ini, 'fim': ini + H, 'atualizado': 1, 'volume': 3000, 'recordes': rec, 'series': 3,
                'ex': [{'exId': ex, 'series': [{'tipo': 'N', 'kg': 50, 'reps': 10, 'ok': True}] * 3}]}
    return {'t1': t('t1', AGORA - DIA, 'Treino A', 2), 't2': t('t2', AGORA - 9 * DIA, 'Treino B'), 't3': t('t3', AGORA - 15 * DIA, 'Treino C'),
            't4': t('t4', mes_passado, 'Treino D')}


ABERTA = "UI.telaAtual==='notificacoes' && !!document.getElementById('ntf-lista')"
TXT = "document.getElementById('ntf-lista').innerText"
CONT = "(()=>{ const c=document.getElementById('ntf-cont'); return c && c.classList.contains('on')? c.textContent : ''; })()"


def rodar(pw, R):
    ex = ex_de_peso(1)[0]
    arv, mes_passado = _arvore()
    A = Ambiente(pw, arv)
    try:
        seed = semente('CHRIS', tg_cfg=cfg_base(privado=True), tg_treinos=_treinos(ex, mes_passado),
                       tg_social={'seguindo': {'ANA': {'user': 'ana', 'nome': 'Ana'}}, 'notifVisto': AGORA - 3 * DIA})
        p = A.celular(seed, ua=UA_IPHONE)
        p.evaluate("RETRO._agoraFixo=new Date(2027,2,15).getTime(); UI.vai('inicio')")     # fora da epoca da retrospectiva
        espera(p, "(()=>{ const c=document.getElementById('ntf-cont'); return c && c.classList.contains('on') && Number(String(c.textContent).replace('+',''))>=6; })()", 12)
        n0 = p.evaluate(CONT)
        R.ok('o sino mostra quantas sao novas (curtidas, comentario, seguidor, pedido, duelos, novidades, aviso)', n0 in ('9+',) or (n0.isdigit() and int(n0) >= 6), n0)
        # o Inicio pode se redesenhar no meio do toque (convite de duelo chegando): toca de novo se precisar
        for _ in range(3):
            toca(p, "document.getElementById('ntf-bt')", 900)
            if p.evaluate(ABERTA):
                break
        R.ok('tocar no sino abre a tela de notificacoes', p.evaluate(ABERTA))
        espera(p, "!document.getElementById('ntf-carr')", 10)
        txt = p.evaluate(TXT)
        R.ok('curtidas do mesmo treino numa linha so ("@ana, @bia e mais 1 curtiram Treino A")', '@ana, @bia e mais 1 curtiram Treino A' in txt, txt[:300])
        R.ok('comentario com o texto', '@ana comentou em Treino A' in txt and 'Monstro demais!' in txt)
        R.ok('novo seguidor (com a hora de quando seguiu) e pedido da conta privada', '@rafa começou a te seguir' in txt and '@pedro quer te seguir' in txt and '@pedro começou' not in txt)
        R.ok('duelo: convite recebido e resultado', '@rafa te desafiou: Treino A' in txt and 'Você venceu o duelo com @rafa' in txt and 'Venceu 104% × 97%' in txt, txt[:600])
        R.ok('novidades empilhadas e aviso geral', 'Novidades no ForgeX: Retrospectiva 2026 e notificações' in txt and 'Novidades no ForgeX: Assistente de ficha novo' in txt and 'Manutenção hoje à noite' in txt)
        R.ok('seus numeros: resumo da semana, relatorio do mes e recordes', 'Sua semana' in txt and 'Seu relatório de' in txt and 'Você bateu 2 recordes em Treino A' in txt)
        R.ok('agrupado por quando chegou (Hoje, Ontem...)', 'Hoje' in txt)
        R.ok('as novas aparecem destacadas', p.evaluate("document.querySelectorAll('#ntf-lista .ntf-it.nova').length") >= 6)
        R.ok('sem "null", "undefined" ou "NaN" na tela', not p.evaluate("/\\b(null|undefined|NaN)\\b/.test(document.getElementById('main').innerText)"))
        # filtros
        toca(p, "[...document.querySelectorAll('#ntf-filtros .chip')].find(b=>/Social/.test(b.textContent))", 400)
        t2 = p.evaluate(TXT)
        R.ok('filtro Social: so gente (sem resumo nem novidades)', 'curtiram' in t2 and 'Sua semana' not in t2 and 'Novidades no ForgeX' not in t2)
        toca(p, "[...document.querySelectorAll('#ntf-filtros .chip')].find(b=>/App/.test(b.textContent))", 400)
        t3 = p.evaluate(TXT)
        R.ok('filtro App: novidades e avisos', 'Novidades no ForgeX' in t3 and 'Manutenção' in t3 and 'curtiram' not in t3)
        toca(p, "[...document.querySelectorAll('#ntf-filtros .chip')].find(b=>/Você/.test(b.textContent))", 400)
        t4 = p.evaluate(TXT)
        R.ok('filtro Você: resumo, relatorio e recordes', 'Sua semana' in t4 and 'recordes' in t4 and 'curtiram' not in t4)
        toca(p, "[...document.querySelectorAll('#ntf-filtros .chip')].find(b=>/Tudo/.test(b.textContent))", 400)
        # acoes na propria linha
        toca(p, "[...document.querySelectorAll('#ntf-lista .ntf-it')].find(e=>/@rafa começou/.test(e.textContent)).querySelector('button')", 1500)
        R.ok('"Seguir de volta" segue na hora', A.fb.get('/seguidores/RAFA/CHRIS') is True and (A.fb.get('/seguindo/CHRIS/RAFA') or {}).get('user') == 'rafa')
        toca(p, "[...document.querySelectorAll('#ntf-lista .ntf-it')].find(e=>/@pedro quer/.test(e.textContent)).querySelector('button')", 600)
        ok_ap = espera(p, "!(S.fila||[]).length", 8)
        R.ok('"Aprovar" aprova o pedido e tira ele da lista', ok_ap and A.fb.get('/aprovados/CHRIS/PEDRO') is True and A.fb.get('/pedidos/CHRIS/PEDRO') is None
             and '@pedro quer te seguir' not in p.evaluate(TXT))
        R.ok('...e os destaques da visita continuam', p.evaluate("document.querySelectorAll('#ntf-lista .ntf-it.nova').length") >= 5)
        toca(p, "[...document.querySelectorAll('#ntf-lista .ntf-it')].find(e=>/curtiram Treino A/.test(e.textContent))", 900)
        R.ok('tocar na curtida abre o treino', p.evaluate("UI.telaAtual==='treinoDet' && UI.args && UI.args.id==='t1'"))
        p.evaluate("UI.vai('inicio')"); p.wait_for_timeout(700)
        R.ok('depois da visita o sino apaga', p.evaluate(CONT) == '')
        # chega uma curtida nova com o app aberto (push em primeiro plano)
        p.evaluate("S.social.notifVisto=Date.now()-5000; salva('social');")
        A.fb.put('/curtidas/CHRIS/t1/CARLA', int(p.evaluate("Date.now()")) + 1000)
        p.evaluate("navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{tipo:'push-fg', k:'curtida', title:'@carla curtiu Treino A', body:''}}))")
        R.ok('curtida nova com o app aberto acende o sino', espera(p, CONT + "==='1'", 10), p.evaluate(CONT))
        # tocou numa notificacao de comentario com o app aberto
        p.evaluate("navigator.serviceWorker.dispatchEvent(new MessageEvent('message',{data:{tipo:'notifClick', data:{tipo:'comentario', url:'./'}}}))"); p.wait_for_timeout(900)
        R.ok('tocar na notificacao de comentario abre a central', p.evaluate(ABERTA))
        R.ok('...com a curtida da @carla em destaque', espera(p, "!!document.querySelector('#ntf-lista .ntf-it.nova') && /@carla/.test(document.querySelector('#ntf-lista .ntf-it.nova').textContent)", 8))
        # recusar o duelo pela central
        toca(p, "[...document.querySelectorAll('#ntf-lista .ntf-it')].find(e=>/te desafiou/.test(e.textContent)).querySelectorAll('button')[1]", 900)
        espera(p, "!(S.fila||[]).length", 8)
        R.ok('"Recusar" o duelo pela central', A.fb.get('/duelos/dc1/j/CHRIS/estado') == 'recusou' and 'te desafiou' not in p.evaluate(TXT))
        # novidades: abre a folha da versao
        toca(p, "[...document.querySelectorAll('#ntf-lista .ntf-it')].find(e=>/Retrospectiva 2026 e notifica/.test(e.textContent))", 700)
        fol = p.evaluate("document.getElementById('folha').classList.contains('on') ? document.getElementById('folha').innerText : ''")
        R.ok('tocar na novidade abre o que mudou naquela versao', 'Versão 11.48' in fol and 'Notificações num lugar só' in fol, fol[:200])
        p.evaluate("UI.fechaFolha()")
        # aviso geral (Ajustes do dono): fica guardado pro sino
        p.evaluate("ADMIN.broadcast()"); p.wait_for_timeout(400)
        toca(p, "[...document.querySelectorAll('#folha button')].find(b=>/Enviar agora/.test(b.textContent))", 1500)
        av = A.fb.get('/config/avisos') or {}
        R.ok('aviso geral enviado fica guardado pra central (e o push sai igual)', len(av) == 2 and len(A.fb.get('/broadcast') or {}) == 1, list(av))
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
        anot = p.evaluate("localStorage.getItem('tg_errpego')||''")
        R.ok('sem erro tratado da central', 'notif' not in anot, anot[:300])
        # app fechado: o toque na notificacao abre em #notif
        p.goto('about:blank'); p.goto(A.srv.url + '/index.html#notif'); p.wait_for_timeout(4000)
        R.ok('notificacao tocada com o app fechado abre direto a central', p.evaluate("UI.telaAtual==='notificacoes' && location.hash===''"))
    finally:
        A.fecha()
    # sem conta: a tela abre, explica e nao quebra
    A = Ambiente(pw)
    try:
        q = A.celular({'tg_cfg': cfg_base(), 'tg_perfil': {'nome': 'Novo', 'criado': AGORA}})
        q.evaluate("UI.vai('notificacoes')"); q.wait_for_timeout(800)
        tq = q.evaluate("document.getElementById('main').innerText")
        R.ok('quem nao tem conta ve a tela vazia explicando o que aparece ali', 'Novidades no ForgeX' in tq or 'Nada por aqui ainda' in tq)
        R.ok('sem erros de JavaScript (sem conta)', not q.erros, q.erros[:2])
    finally:
        A.fecha()
