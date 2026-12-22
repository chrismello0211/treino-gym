# -*- coding: utf-8 -*-
"""Busca de academia: varios servidores ao mesmo tempo; Nominatim e busca salva quando o Overpass cai."""
import json, time
from urllib.parse import unquote
from base import Ambiente, semente, treino, serie, ex_de_peso

NOME = 'Busca de academia (servidores instaveis)'
OVERPASS = {"elements": [{"type": "node", "id": 1, "lat": -7.2140, "lon": -39.3120, "tags": {"name": "Academia Esbelt", "leisure": "fitness_centre"}},
                         {"type": "way", "id": 2, "center": {"lat": -7.2200, "lon": -39.3200}, "tags": {"name": "Fit Juazeiro", "amenity": "gym"}},
                         {"type": "node", "id": 3, "lat": -7.2050, "lon": -39.3000, "tags": {"name": "Box CrossFit", "sport": "fitness"}},
                         # ~5 km ao norte: entra pela folga da consulta arredondada, mas fica fora do raio de 4 km
                         {"type": "node", "id": 4, "lat": -7.1681, "lon": -39.3153, "tags": {"name": "Academia Longe", "leisure": "fitness_centre"}}]}
NOMINATIM = [{"name": "Academia Esbelt", "lat": "-7.2140", "lon": "-39.3120", "osm_type": "node", "osm_id": 1, "category": "leisure", "type": "fitness_centre"}]


def rodar(pw, R):
    cen = {'v': 'lentos'}
    enviados = []                                # o que sai do aparelho pros servidores do mapa
    def externo(route, req):
        u = req.url
        if 'nominatim' in u or 'interpreter' in u:
            enviados.append(unquote(u) + ' ' + unquote(req.post_data or ''))
        if 'nominatim' in u:
            if cen['v'] == 'overpass_fora': return route.fulfill(status=200, content_type='application/json', body=json.dumps(NOMINATIM))
            return route.abort()
        if 'interpreter' in u:
            if cen['v'] == 'lentos':
                if 'private.coffee' in u: return route.fulfill(status=200, content_type='application/json', body=json.dumps(OVERPASS))
                return None                      # os outros ficam travados (nao respondem), como hoje
            return route.abort()
        return A.fb.rota(route, req)
    geo = {'geolocation': {'latitude': -7.2131, 'longitude': -39.3153}, 'permissions': ['geolocation']}
    tr = {'t1': treino('t1', 3, 'Peito', [(ex_de_peso(1)[0], [serie(40, 10)])], academia={'n': 'Academia Conhecida', 'lat': -7.21, 'lon': -39.31})}
    A = Ambiente(pw)
    try:
        p = A.celular(semente(None, tg_treinos=tr), externo=externo, ctx_extra=geo)
        def busca():
            p.evaluate("UI.fechaFolha(); ACAD.folha(null, ()=>{})"); p.wait_for_timeout(500)
            p.evaluate("[...document.querySelectorAll('#folha button')].find(b=>/📍/.test(b.textContent)).click()")
        def espera_lista(seg):
            t0 = time.time()
            while time.time() - t0 < seg:
                txt = p.evaluate("document.getElementById('folha').textContent")
                if 'Perto de você' in txt or 'Não consegui buscar' in txt: return txt, time.time() - t0
                p.wait_for_timeout(250)
            return p.evaluate("document.getElementById('folha').textContent"), time.time() - t0
        busca(); txt, dt = espera_lista(25)
        R.ok('servidores principais travados: a busca responde em poucos segundos pelo que responde', 'Perto de você' in txt and 'Fit Juazeiro' in txt and dt < 8, 'demorou %.1f s' % dt)
        R.ok('academia que so entrou pela folga da consulta (5 km) fica fora da lista', 'Academia Longe' not in txt, txt[:200])
        cen['v'] = 'overpass_fora'; busca(); txt, dt = espera_lista(30)
        R.ok('todo o Overpass fora: a busca por nome (Nominatim) mostra o que acha', 'Academia Esbelt' in txt and 'Perto de você' in txt, txt[:160])
        cen['v'] = 'tudo_fora'; busca(); txt, dt = espera_lista(30)
        R.ok('tudo fora, mas ja houve busca nesta regiao: mostra a busca salva, com aviso', 'busca salva' in txt and 'Academia Esbelt' in txt, txt[:200])
        p.evaluate("localStorage.removeItem('tg_acadCache'); try{ LS.set('acadCache', {}); }catch(e){}")
        busca(); txt, dt = espera_lista(30)
        R.ok('tudo fora e sem busca salva: a mensagem aparece e as academias ja usadas continuam na lista', 'Não consegui buscar' in txt and 'Academia Conhecida' in txt, txt[:200])
        tudo = ' '.join(enviados)
        R.ok('a posicao exata nunca sai do aparelho (Overpass e Nominatim)', enviados and '7.2131' not in tudo and '39.3153' not in tudo, tudo[:300])
        R.ok('o Overpass recebe a posicao arredondada e o raio com folga', 'around:6000,-7.225,-39.325' in tudo, tudo[:300])
        R.ok('o Nominatim recebe a caixa em volta da posicao arredondada', 'viewbox=-39.3825,-7.1675,-39.2675,-7.2825' in tudo, [e for e in enviados if 'nominatim' in e][:1])
        R.ok('sem erros de JavaScript', not p.erros, p.erros[:2])
    finally:
        A.fecha()
