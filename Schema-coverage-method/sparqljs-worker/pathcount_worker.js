// Property-path worker. NDJSON query in -> {"v":0|1,"any":0|1,"star":0|1}.
// any = 1 if a triple pattern of the query has a property path as predicate;
// star = 1 if such a path contains a * or + operator (transitive traversal).
// Base IRI from env BASEIRI (default Wikidata entity namespace, as pathanchor_worker.js).
const readline = require('readline');
const { Parser } = require('sparqljs');
const parser = new Parser({ baseIRI: process.env.BASEIRI || 'http://www.wikidata.org/entity/' });
function hasStar(p) {
  if (!p || typeof p !== 'object' || p.type !== 'path') return false;
  if (p.pathType === '*' || p.pathType === '+') return true;
  return (p.items || []).some(hasStar);
}
function walk(node, triples) {
  if (Array.isArray(node)) { for (const n of node) walk(n, triples); return; }
  if (node && typeof node === 'object') {
    if (Array.isArray(node.triples)) for (const t of node.triples) triples.push(t);
    if (Array.isArray(node.template)) for (const t of node.template) triples.push(t);
    for (const k of Object.keys(node)) { if (k === 'triples' || k === 'template') continue; walk(node[k], triples); }
  }
}
function extract(query) {
  let parsed; try { parsed = parser.parse(query); } catch (e) { return { v: 0, any: 0, star: 0 }; }
  const triples = []; walk(parsed, triples);
  let any = 0, star = 0;
  for (const t of triples) {
    const p = t.predicate;
    if (p && typeof p === 'object' && p.type === 'path') { any = 1; if (hasStar(p)) star = 1; }
  }
  return { v: 1, any, star };
}
const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
const out = [];
rl.on('line', l => {
  let q; try { q = JSON.parse(l); } catch (e) { out.push('{"v":0,"any":0,"star":0}'); return; }
  out.push(JSON.stringify(extract(q)));
  if (out.length >= 5000) { process.stdout.write(out.join('\n') + '\n'); out.length = 0; }
});
rl.on('close', () => { if (out.length) process.stdout.write(out.join('\n') + '\n'); });
