/* Quem recebe aviso de um comentario novo (v11.49): o dono do treino (como antes) e quem ja comentou nele, a
   "conversa". Logica pura, sem banco: o index.js passa os dados e as consultas (e os testes passam de mentira).
   Fica de fora: quem escreveu, quem silenciou a conversa, quem tem bloqueio com quem escreveu ou com o dono e,
   em conta privada, quem nao e' mais seguidor aprovado. */
const LIMITE = 60;

async function destinatarios(o) {
  const { dono, tid, cid, c, todos, tituloFeed, arroba, arrobaDono, privado, mudo, bloqueio, aprovado } = o;
  if (!c || !c.uid) return [];
  const body = String(c.txt || '').slice(0, 120);
  const chave = dono + '_' + tid;
  const out = [];
  if (c.uid !== dono && !(await mudo(dono, chave)) && !(await bloqueio(dono, c.uid))) {
    out.push({ uid: dono, data: { tipo: 'comentario', tid, title: `${arroba} comentou em ${tituloFeed || 'seu treino'}`, body } });
  }
  const ja = new Set([c.uid, dono]);
  const ordem = Object.entries(todos || {})
    .filter(([k, v]) => k !== cid && v && typeof v.uid === 'string')
    .sort((a, b) => (Number(a[1].ts) || 0) - (Number(b[1].ts) || 0));
  let vistos = 0;
  for (const [, v] of ordem) {
    const p = v.uid;
    if (ja.has(p)) continue;
    ja.add(p);
    if (++vistos > LIMITE) break;
    if (await mudo(p, chave)) continue;
    if ((await bloqueio(p, c.uid)) || (await bloqueio(p, dono))) continue;
    if (privado && !(await aprovado(dono, p))) continue;
    const title = c.uid === dono
      ? `${arroba} respondeu na conversa ${tituloFeed ? 'de ' + tituloFeed : 'do treino'}`
      : `${arroba} também comentou no treino de ${arrobaDono || 'um amigo'}`;
    out.push({ uid: p, data: { tipo: 'comentario', tid, dono, title, body } });
  }
  return out;
}

module.exports = { destinatarios, LIMITE };
