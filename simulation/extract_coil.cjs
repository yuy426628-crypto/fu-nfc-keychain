// Free-space magnetoquasistatic inductance of the as-routed 1-up JLCEDA assembly.
// All lengths in mm. DC copper resistivity in ohm mm, at 20 C.
const fs = require('node:fs');
const path = require('node:path');
const board = process.argv.slice(2).find(x => !x.startsWith('--')) ||
  path.join(__dirname,'..','hardware','新春福字钥匙扣_三阳开泰', 'pcb', 'PCB1.epcb2');
const copperThickness = .035;
const viaPlating = .020;
const rho = 1.724e-5;
const layerSpacing = 1.6 - copperThickness;
const millimetres = mils => mils * .0254;
const point = (x, y, layer) => [millimetres(x), millimetres(y), layer === 1 ? layerSpacing : 0];
const delta = (a, b) => a.map((v, i) => b[i] - v);
const length = v => Math.hypot(...v);
const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
const key = p => p.map(v => Math.round(v * 1e4)).join('/');
const lines = [];
let isPCB = false, bridge = null;
const source = fs.readFileSync(board);
console.log('PCB1.epcb2 SHA-256', require('node:crypto').createHash('sha256').update(source).digest('hex').toUpperCase());
for (const row of source.toString('utf8').trim().split(/\r?\n/)) {
  const sep = row.indexOf('||');
  const header = JSON.parse(row.slice(0, sep));
  const b = JSON.parse(row.slice(sep + 2).replace(/\|$/, ''));
  if (header.type === 'DOCHEAD') isPCB = b.docType === 'PCB';
  if (!isPCB) continue;
  if (header.type === 'LINE' && [1, 2].includes(b.layerId)) {
    const w = millimetres(b.width);
    const role = b.layerId === 2 && Math.abs(w - .40) < .001 ? 'coil' : 'feed';
    lines.push({a:point(b.startX, b.startY, b.layerId), b:point(b.endX, b.endY, b.layerId),
      w, role, layer:b.layerId, net:b.netName});
  }
  if (header.type === 'VIA') lines.push({a:point(b.centerX, b.centerY, 1), b:point(b.centerX,b.centerY,2),
    w:millimetres(b.holeDiameter), role:'via', net:b.netName});
  if (header.type === 'FILL' && b.isBridgingCopper) {
    const xy = b.path[0].filter(v => typeof v==='number').map(millimetres);
    bridge = [Math.min(...xy.filter((_,i)=>i%2===0)),Math.min(...xy.filter((_,i)=>i%2===1)),
      Math.max(...xy.filter((_,i)=>i%2===0)),Math.max(...xy.filter((_,i)=>i%2===1))];
  }
}
const ends = lines.filter(l=>l.role==='coil').flatMap(l=>[l.a,l.b]);
const socket = ends.filter(([x,y]) => x>=bridge[0] && y>=bridge[1] && x<=bridge[2] && y<=bridge[3]);
if (socket.length!==2) throw Error('Expected exactly two track ends at copper bridging fill');
lines.push({a:socket[0], b:socket[1],w:.40,role:'coil', layer:2,net:'bridge'});
function orientedPath(edges, start, finish) {
  const neighbours = new Map();
  for (const e of edges) for (const [a,b] of [[e.a,e.b],[e.b,e.a]]) {
    if (!neighbours.has(key(a))) neighbours.set(key(a),[]);
    neighbours.get(key(a)).push({...e,a,b});
  }
  const seen=new Set(), route=[];
  function walk(id) {
    if (id===key(finish)) return true;
    seen.add(id);
    for (const e of neighbours.get(id)||[]) {
      if (seen.has(key(e.b))) continue;
      route.push(e);
      if (walk(key(e.b))) return true;
      route.pop();
    }
    return false;
  }
  if (!walk(key(start))) throw Error('Disconnected conductor');
  return route;
}
const feedA = lines.find(e=>e.net==='RF_A'&&e.layer===2&&Math.abs(e.w-.16)<.001);
const feedB = lines.find(e=>e.net==='RF_B'&&e.layer===2&&Math.abs(e.w-.16)<.001);
const coilEdges = lines.filter(e=>e.role==='coil');
const trackEnds = new Map();
for (const e of coilEdges) for (const p of [e.a,e.b]) {
  const k=key(p); if (trackEnds.has(k)) trackEnds.delete(k); else trackEnds.set(k,p);
}
if (trackEnds.size!==2) throw Error('Spiral must have two unmatched ends');
const winding=orientedPath(coilEdges,...trackEnds.values());
const series=orientedPath(lines,feedA.a,feedB.a);
if (series.filter(e=>e.role==='coil').length!==coilEdges.length) throw Error('Spiral has been bypassed');
function asSegments(route,aScale=1) {
  return route.map(e=>{
    const vec = delta(e.a,e.b), len=length(vec), dir=vec.map(v=>v/len);
    // Geometric mean distance of a thin strip (~0.223 x width), finite
    // thickness included. For the via barrel use its thin-wall radius.
    const gmd = aScale * (e.role==='via' ? (e.w + viaPlating) / 2 : .2235*(e.w + copperThickness));
    return {...e,len,dir,gmd};
  });
}
const abscissae=[-.8611363115940526,-.3399810435848563,.3399810435848563,.8611363115940526];
const weights=[.3478548451374538,.6521451548625461,.6521451548625461,.3478548451374538];
// Neumann integral. Integrate the straight source segment analytically and
// average along the other using 4-point Gauss-Legendre subintervals. The
// signed direction cosine accounts for cancellation in the feed and turns.
function inductance(route,step=1,aScale=1) {
  const segs=asSegments(route,aScale); let integral=0;
  for (const p of segs) {
    const n=Math.ceil(p.len/step), half=p.len/(2*n);
    for (const q of segs) {
      const cos=dot(p.dir,q.dir);
      if (Math.abs(cos)<1e-12) continue;
      for(let i=0;i<n;i++) for(let j=0;j<4;j++){
        const u=(2*i+1+abscissae[j])*half;
        const rel=p.a.map((x,k)=>x+u*p.dir[k]-q.a[k]);
        const t=dot(rel,q.dir);
        const r=Math.sqrt(Math.max(0,dot(rel,rel)-t*t)+p.gmd*q.gmd);
        integral+=cos*half*weights[j]*(Math.asinh((q.len-t)/r)+Math.asinh(t/r));
      }
    }
  }
  return integral*1e-4; // mu0/(4*pi), mm to m, H to uH
}
function totals(route){
  let R=0,mm=0;for(const e of asSegments(route)){
    mm+=e.len;
    const A=e.role==='via'?Math.PI*(e.w+viaPlating)*viaPlating:e.w*copperThickness;
    R+=rho*e.len/A;
  }return {mm,R};
}
const loop=[...series,{a:feedB.a,b:feedA.a,w:.18,role:'port'}];
const turnAngle=winding.reduce((s,e)=>{
  const a=Math.atan2(e.a[1]-30,e.a[0]-30), b=Math.atan2(e.b[1]-30,e.b[0]-30);
  return s+Math.atan2(Math.sin(b-a),Math.cos(b-a));
},0);
console.log('spiral',winding.length,'edges; signed end-to-end turns',turnAngle/(2*Math.PI),totals(winding));
console.log('U1 port series',series.length,'edges; via count',series.filter(e=>e.role==='via').length,totals(series));
console.log('partial spiral L (uH)',inductance(winding,1));
for(const s of [1.5,.75,.375]) console.log('closed chip-port L, quadrature interval mm',s,inductance(loop,s));
for(const a of [.8,1.2])console.log('closed chip-port L, GMD scaled by',a,inductance(loop,.75,a));
const chipL=inductance(loop,.75);
const omega=2*Math.PI*13.56e6;
const cap=1e12/(omega*omega*chipL*1e-6);
console.log('total C for 13.56 MHz (pF)',cap);
for(const cp of [0,2,5,8]){
  const c=50+8.2+cp;
  console.log('stray pF, total pF, LC f MHz',cp,c,1e3/(2*Math.PI*Math.sqrt(chipL*c)));
}

// Optional electrostatic cross-check on the winding itself. Resample the
// sampled copper centreline by arc length. Assume an approximately linear
// near-open-circuit voltage along the winding and neutral total charge.
// This estimates differential C by field energy, not the sum of all gaps'
// capacitance. Dielectric image series represents an infinite 1.6 mm FR4
// slab in air. Ignores the front-side feed, discrete IC and nearby metal.
function windingCapacitance(step, er) {
  const edges=asSegments(winding), total=edges.reduce((n,e)=>n+e.len,0);
  const count=Math.round(total/step), nodes=[]; let which=0, before=0;
  for(let i=0;i<=count;i++){
    const s=total*i/count;
    while(which<edges.length-1&&s>before+edges[which].len){
      before+=edges[which].len;which++;
    }
    const e=edges[which]; nodes.push(e.a.map((v,k)=>v+(s-before)*e.dir[k]));
  }
  const panels=asSegments(nodes.slice(1).map((b,i)=>({a:nodes[i],b,w:.40,role:'coil'})));
  const mids=panels.map(e=>e.a.map((v,k)=>v+e.dir[k]*e.len*.5));
  const reflect=(1-er)/(1+er), images=[[0,1+reflect]];
  for(let n=1;n<=9;n++) images.push([2*1.6*n,reflect*(reflect*reflect-1)*reflect**(2*(n-1))]);
  const m=count+1, matrix=Array.from({length:m},()=>new Float64Array(m+1));
  for(let i=0;i<count;i++){
    for(let j=0;j<count;j++){
      const q=panels[j], r=delta(q.a,mids[i]), t=dot(r,q.dir);
      const r2=Math.max(0,dot(r,r)-t*t)+.10**2;
      let value=0;
      for(const [z,coeff] of images){
        const rad=Math.sqrt(r2+z*z);
        value+=coeff*(Math.asinh((q.len-t)/rad)+Math.asinh(t/rad));
      }
      matrix[i][j]=8.9875517923*value/q.len; // V per pC, lengths in mm
    }
    matrix[i][count]=1;
    matrix[i][m]=.5-(i+.5)/count;
    matrix[count][i]=1;
  }
  for(let k=0;k<m;k++){
    let pivot=k;
    for(let i=k+1;i<m;i++)if(Math.abs(matrix[i][k])>Math.abs(matrix[pivot][k]))pivot=i;
    [matrix[k],matrix[pivot]]=[matrix[pivot],matrix[k]];
    const row=matrix[k];
    for(let i=k+1;i<m;i++){
      const next=matrix[i], f=next[k]/row[k];
      for(let j=k+1;j<=m;j++)next[j]-=f*row[j];
    }
  }
  const x=new Float64Array(m);
  for(let i=m-1;i>=0;i--){
    let v=matrix[i][m];for(let j=i+1;j<m;j++)v-=matrix[i][j]*x[j];
    x[i]=v/matrix[i][i];
  }
  let energy2=0;
  for(let i=0;i<count;i++)energy2+=x[i]*(.5-(i+.5)/count);
  return energy2;
}
if(process.argv.includes('--cap')){
  for(const [step,er] of [[2,4.2],[1.2,4.2],[.85,4.2],[.85,3.8],[.85,4.6]]){
    console.log('mesh mm, dielectric constant, winding-only distributed C estimate (pF)',step,er,windingCapacitance(step,er));
  }
}
