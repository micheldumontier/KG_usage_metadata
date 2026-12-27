// Variant of classvalue_worker.js for the P279-subproperty check (wd_p279_subproperty_check.py).
// With EXT=1, parent taxon (wdt:P171), the only declared subproperty of P279 in the 2017
// dump, is treated exactly like P279: its object (and subject) count as class-position.
// With EXT unset/0 it behaves identically to classvalue_worker.js.
const readline = require('readline');
const { Parser } = require('sparqljs');
const parser = new Parser({ baseIRI: 'http://www.wikidata.org/' });
const EXT = process.env.EXT === '1';
const P171 = 'http://www.wikidata.org/prop/direct/P171';
const TYPEPROPS = new Set([
  'http://www.wikidata.org/prop/direct/P31',
  'http://www.wikidata.org/prop/direct/P279',
  ...(EXT ? [P171] : []),
]);
const SUBS = new Set(['http://www.wikidata.org/prop/direct/P279', ...(EXT ? [P171] : [])]);
function pathHas(p, set) {
  if (!p) return false;
  if (p.termType === 'NamedNode') return set.has(p.value);
  if (p.items) return p.items.some(x => pathHas(x, set));
  return false;
}
function firstSub(p) {          // path STARTS with a subclass step -> its subject is a class
  if (!p) return false;
  if (p.termType === 'NamedNode') return SUBS.has(p.value);
  if (p.pathType === '/') return firstSub(p.items[0]);
  if (p.pathType === '|') return p.items.some(firstSub);
  if (p.pathType === '*' || p.pathType === '+' || p.pathType === '?') return firstSub(p.items[0]);
  return false;
}
function qid(t){ const m=t&&t.value&&t.value.match(/\/entity\/(Q\d+)$/); return m?m[1]:null; }
function walk(node, triples){
  if (Array.isArray(node)){ for(const n of node) walk(n,triples); return; }
  if (node && typeof node==='object'){
    if (Array.isArray(node.triples)) for(const t of node.triples) triples.push(t);
    if (Array.isArray(node.template)) for(const t of node.template) triples.push(t);
    for(const k of Object.keys(node)){ if(k==='triples'||k==='template') continue; walk(node[k],triples); }
  }
}
function extract(query){
  let parsed; try{ parsed=parser.parse(query);}catch(e){ return {v:0,cls:[],ents:[]}; }
  const triples=[]; walk(parsed,triples);
  const cls=new Set(), ents=new Set();
  for(const t of triples){
    const so=qid(t.subject), oo=qid(t.object);
    if(so) ents.add(so); if(oo) ents.add(oo);
    const p=t.predicate;
    const isPath = p&&(p.type==='path'||p.pathType);
    const isType = (p&&p.termType==='NamedNode'&&TYPEPROPS.has(p.value)) || (isPath&&pathHas(p,TYPEPROPS));
    const isSub  = (p&&p.termType==='NamedNode'&&SUBS.has(p.value)) || (isPath&&firstSub(p));
    if(isType && oo) cls.add(oo);
    if(isSub && so) cls.add(so);
  }
  return {v:1, cls:[...cls], ents:[...ents]};
}
const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
const out=[];
rl.on('line',l=>{ let q; try{q=JSON.parse(l)}catch(e){out.push('{"v":0,"cls":[],"ents":[]}');return;}
  out.push(JSON.stringify(extract(q)));
  if(out.length>=5000){process.stdout.write(out.join('\n')+'\n');out.length=0;} });
rl.on('close',()=>{ if(out.length)process.stdout.write(out.join('\n')+'\n'); });
