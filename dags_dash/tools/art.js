// Dag's Dash art: every sprite, tile and background is drawn here with canvas vector shapes,
// then tools/export_art.py renders it all to PNG strips in assets/gfx for the game to load.
// Lifted from the browser version (pips_dash/Pips-Dash.html) and grown from there.
'use strict';
const W=320,H=240,T=16;
let S=4,camX=0;
const TAU=Math.PI*2,OUT='#1c1030';
function mkCanvas(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c}
function rng(a){return()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const h1=n=>{const x=Math.sin(n*127.1+311.7)*43758.5453;return x-Math.floor(x)};
function grad(g,x0,y0,x1,y1,cols){const gr=g.createLinearGradient(x0,y0,x1,y1);cols.forEach((c,i)=>gr.addColorStop(i/(cols.length-1),c));return gr}
function rgrad(g,x,y,r,cols){const gr=g.createRadialGradient(x,y,0,x,y,r);cols.forEach((c,i)=>gr.addColorStop(i/(cols.length-1),c));return gr}
function ell(g,x,y,rx,ry,rot=0){g.beginPath();g.ellipse(x,y,Math.abs(rx),Math.abs(ry),rot,0,TAU)}
function rrect(g,x,y,w,h,r){r=Math.min(r,w/2,h/2);g.beginPath();g.moveTo(x+r,y);g.arcTo(x+w,y,x+w,y+h,r);g.arcTo(x+w,y+h,x,y+h,r);g.arcTo(x,y+h,x,y,r);g.arcTo(x,y,x+w,y,r);g.closePath()}
function poly(g,pts){g.beginPath();pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath()}
// fill the current path, then outline it
function fs(g,fill,stroke=OUT,lw=0.55){g.fillStyle=fill;g.fill();if(stroke){g.strokeStyle=stroke;g.lineWidth=lw;g.stroke()}}
// k<0 darkens a #rrggbb colour, k>0 lightens it
function shade(c,k){const n=parseInt(c.slice(1),16),f=v=>Math.round(k<0?v*(1+k):v+(255-v)*k);
  return '#'+[n>>16,n>>8&255,n&255].map(v=>f(v).toString(16).padStart(2,'0')).join('')}

const PAL_HERO={skin:'#f6c9a0',beard:'#f2cd6a',beardD:'#c8963a',wool:'#24386e',woolD:'#16224a',yoke:'#f4efe2',hat:'#f4efe2',hatD:'#2f7f7a',pants:'#7a5a3c',sock:'#e6dcc8',boot:'#3a2418'};
const PAL_LEAF={skin:'#f6c9a0',beard:'#f2cd6a',beardD:'#c8963a',wool:'#3f9a44',woolD:'#22632e',yoke:'#e8f2b0',hat:'#e8f2b0',hatD:'#3f9a44',pants:'#6a4a30',sock:'#fff4e2',boot:'#2a1830'};
// Dag, a little Norwegian man, with feet at (0,0), facing +x. pose: stand|walk|jump|skid; t: stride phase; k: frame count for idle motion
function drawHero(g,pose,t,k,pal){
  g.lineJoin=g.lineCap='round';
  const sw=pose==='walk'?Math.sin(t):0,air=pose==='jump';
  const bob=pose==='walk'?-Math.abs(Math.cos(t))*0.5:pose==='stand'?Math.sin(k*0.06)*0.15:0;
  const leg=(x,a,far)=>{g.save();g.translate(x,-4.4+bob);g.rotate(a);
    rrect(g,-1.5,-0.4,3,3,1);fs(g,far?shade(pal.pants,-0.3):pal.pants);
    rrect(g,-1.15,1.9,2.3,1.4,0.4);fs(g,far?shade(pal.sock,-0.2):pal.sock,null);
    rrect(g,-1.3,3,3.5,1.5,0.7);fs(g,pal.boot);g.restore()};
  const arm=(x,a,far)=>{g.save();g.translate(x,-7.8+bob);g.rotate(a);
    rrect(g,-1.1,-0.4,2.2,4,1);fs(g,far?pal.woolD:pal.wool);
    ell(g,0,3.8,1.2,1.15);fs(g,far?shade(pal.hatD,-0.3):pal.hatD);g.restore()};
  const A=air?[0.8,-0.7]:pose==='skid'?[0.35,-0.55]:[sw*0.65,-sw*0.65];
  const H=air?[-2.3,1.9]:pose==='skid'?[-1.1,1.1]:[-sw*0.8,sw*0.8];
  arm(2.6,H[1],1);leg(1,-A[0],1);
  // knitted sweater: dark wool with a pale patterned yoke and hem
  const body=()=>rrect(g,-4.3,-9.6+bob,8.6,6.4,2.6);
  body();fs(g,grad(g,0,-9.6,0,-3.2,[pal.wool,pal.woolD]));
  g.save();body();g.clip();g.fillStyle=pal.yoke;g.fillRect(-5,-10+bob,10,3);g.fillRect(-5,-4.2+bob,10,1.1);
  g.fillStyle=pal.wool;for(let x=-4;x<=4;x+=2){poly(g,[[x,-7.9+bob],[x+0.7,-7.2+bob],[x,-6.5+bob],[x-0.7,-7.2+bob]]);g.fill()}
  g.restore();body();g.strokeStyle=OUT;g.lineWidth=0.55;g.stroke();
  leg(-1,A[0],0);arm(-1.8,H[0],0);
  // head
  g.save();g.translate(1.2,-11+bob*1.2);if(air)g.rotate(-0.08);
  // long knitted hat flopping out behind, with a pompom on the end
  const fl=Math.sin(k*0.25)*0.7,lift=air?-2.6:pose==='walk'?-0.7:1.2;
  const hx=-8.2,hy=-1.4+lift+fl;
  g.beginPath();g.moveTo(1,-5.6);g.quadraticCurveTo(-5,-6.4,hx,hy);g.quadraticCurveTo(-4.6,-2.2,-3.6,-1.8);g.closePath();
  fs(g,grad(g,1,0,hx,0,[pal.hat,pal.hatD,pal.hat,pal.hatD]));
  ell(g,hx,hy,1.5,1.5);fs(g,'#fff');
  // face and big beard
  ell(g,0.2,-0.6,3.5,3.2);fs(g,pal.skin);
  g.beginPath();g.moveTo(-3.3,-0.5);g.bezierCurveTo(-3.6,3.4,-0.8,5.6,2.4,5.2);g.bezierCurveTo(4.6,4.2,4.8,1.6,3.8,0.6);g.quadraticCurveTo(0.6,1.5,-0.5,-0.4);g.quadraticCurveTo(-1.8,-1,-3.3,-0.5);g.closePath();
  fs(g,grad(g,0,-0.5,0,5.4,[pal.beard,pal.beardD]));
  g.strokeStyle=pal.beardD;g.lineWidth=0.35;for(const [x,y] of [[-1.2,2.2],[0.6,3.2],[2.2,2.4]]){g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+0.3,y+0.8,x+0.1,y+1.3);g.stroke()}
  ell(g,3.5,0,1.2,1);fs(g,'#ee9a7c');
  if(k%220<6){g.beginPath();g.moveTo(0.8,-1.2);g.quadraticCurveTo(1.5,-0.7,2.2,-1.2);g.strokeStyle=OUT;g.lineWidth=0.5;g.stroke()}
  else{ell(g,1.6,-1.2,0.65,0.9);g.fillStyle=OUT;g.fill();ell(g,1.8,-1.55,0.25,0.3);g.fillStyle='#fff';g.fill()}
  // hat crown and folded brim
  g.beginPath();g.moveTo(-3.6,-2.8);g.bezierCurveTo(-3.6,-7.2,3.4,-7.2,3.8,-2.8);g.closePath();fs(g,grad(g,0,-6,0,-2,[pal.hatD,shade(pal.hatD,-0.25)]));
  rrect(g,-4,-4,8.2,1.8,0.8);fs(g,pal.hat);
  g.restore();
}
function drawBeetle(g,k,flat){
  g.save();if(flat)g.scale(1.15,0.45);
  const st=Math.sin(k*0.3);
  if(!flat)for(const [x,p] of [[-4,0],[0,1],[4,0]]){g.save();g.translate(x,-3);g.rotate((p?st:-st)*0.35);
    g.beginPath();g.moveTo(0,0);g.lineTo(0.8,3);g.lineTo(2,3);g.strokeStyle=OUT;g.lineWidth=0.9;g.stroke();g.restore()}
  g.beginPath();g.moveTo(-7,-2.6);g.bezierCurveTo(-7,-10,-2,-12.4,1,-12.2);g.bezierCurveTo(5,-12,7.4,-8,7,-3.4);g.quadraticCurveTo(0,-1.2,-7,-2.6);g.closePath();
  fs(g,rgrad(g,-1.5,-10,11,['#e2b8ff','#9a5ce0','#5a2a98']));
  g.beginPath();g.moveTo(0.6,-12.1);g.quadraticCurveTo(-0.4,-7,0.4,-2.2);g.strokeStyle='#3a1a68';g.lineWidth=0.5;g.stroke();
  for(const [x,y,r] of [[-3.6,-6,1.1],[-1.6,-9.4,0.8],[3,-7.2,1],[4.4,-4.4,0.7]]){ell(g,x,y,r,r);g.fillStyle='#c89af0';g.fill()}
  ell(g,-2.4,-10,2,0.9,-0.5);g.fillStyle='rgba(255,255,255,.55)';g.fill();
  // head in front of the shell
  ell(g,6.4,-4,2.6,2.5);fs(g,'#2a1a40');
  ell(g,6.9,-4.7,1.2,1.35);fs(g,'#ffe45a',OUT,0.4);ell(g,7.3,-4.8,0.55,0.75);g.fillStyle=OUT;g.fill();ell(g,7.5,-5.2,0.22,0.25);g.fillStyle='#fff';g.fill();
  g.beginPath();g.moveTo(8.6,-3.2);g.quadraticCurveTo(9.8,-2.6,9.2,-1.6);g.strokeStyle=OUT;g.lineWidth=0.6;g.stroke();
  g.restore();
}
// a snail shell, sitting on (0,0)
function drawShell(g,rot){
  g.save();g.translate(0,-5.4);g.rotate(rot);
  ell(g,0,0,5.4,5.4);fs(g,rgrad(g,-1.6,-1.8,7,['#ffd890','#f0a040','#9a4a18']));
  g.beginPath();for(let a=0;a<4.5*Math.PI;a+=0.2){const r=4.6-a*0.3;g.lineTo(Math.cos(a)*r,Math.sin(a)*r)}g.strokeStyle='#7a3a18';g.lineWidth=0.7;g.stroke();
  ell(g,-2,-2.6,1.6,0.8,-0.6);g.fillStyle='rgba(255,255,255,.5)';g.fill();
  g.restore();
}
function drawSnail(g,k){
  const s=Math.sin(k*0.2)*0.4;
  g.beginPath();g.moveTo(-7,0);g.lineTo(5.5+s,0);g.quadraticCurveTo(8.2,0,7.8,-3);g.lineTo(7.2,-7.4);g.quadraticCurveTo(6,-9.4,4.2,-7.6);g.lineTo(3.4,-2.6);g.quadraticCurveTo(-3,-3.2,-7,0);g.closePath();
  fs(g,grad(g,0,-9,0,0,['#c4f090','#8ad060','#4e9a36']));
  for(const [x,y] of [[6.2,-12],[8.6,-11]]){g.beginPath();g.moveTo(6.2,-8);g.quadraticCurveTo(x-0.4,y+2,x,y+s);g.strokeStyle='#4e9a36';g.lineWidth=0.8;g.stroke();
    ell(g,x,y+s,1.15,1.15);fs(g,'#fff',OUT,0.4);ell(g,x+0.35,y+s,0.5,0.6);g.fillStyle=OUT;g.fill()}
  g.beginPath();g.moveTo(6.4,-4.8);g.quadraticCurveTo(7.2,-4.2,7.8,-4.8);g.strokeStyle=OUT;g.lineWidth=0.4;g.stroke();
  g.save();g.translate(-1.4,-1.2);drawShell(g,0);g.restore();
}
function drawSpiky(g,k){
  const st=Math.sin(k*0.3);
  for(const [x,p] of [[-3.5,0],[3,1]]){ell(g,x+(p?st:-st)*0.8,-1,2.2,1.3);fs(g,'#f2c68a')}
  for(let i=0;i<5;i++){const a=Math.PI*(1.12+i*0.19),nx=Math.cos(a),ny=Math.sin(a),cx=nx*6.4,cy=-4.5+ny*6.4;
    poly(g,[[cx-ny*1.5,cy+nx*1.5],[cx+nx*3.4,cy+ny*3.4],[cx+ny*1.5,cy-nx*1.5]]);fs(g,grad(g,cx,cy,cx+nx*3.4,cy+ny*3.4,['#d8cdb8','#fff8ea']),OUT,0.45)}
  g.beginPath();g.moveTo(-7,-2);g.bezierCurveTo(-7.4,-9,-3,-11.2,0.5,-11);g.bezierCurveTo(4.6,-10.8,7.6,-7.6,7,-2.4);g.quadraticCurveTo(0,-0.4,-7,-2);g.closePath();
  fs(g,rgrad(g,-2,-8.5,11,['#ff9a90','#d8323c','#7a1420']));
  ell(g,4.4,-3.8,3,2.4);fs(g,'#f6d8a8');
  ell(g,5,-4.6,0.75,1);g.fillStyle=OUT;g.fill();ell(g,5.2,-5,0.28,0.3);g.fillStyle='#fff';g.fill();
  g.beginPath();g.moveTo(3.6,-6.4);g.lineTo(6,-5.8);g.strokeStyle=OUT;g.lineWidth=0.6;g.stroke();
  g.beginPath();g.moveTo(5.2,-2.6);g.lineTo(6.6,-2.9);g.lineWidth=0.45;g.stroke();
  ell(g,-2.6,-8.6,2.2,1,-0.4);g.fillStyle='rgba(255,255,255,.4)';g.fill();
}
function drawBerry(g){
  ell(g,0,-5.6,5.4,5.2);fs(g,rgrad(g,-1.8,-7.6,7.5,['#f0b0ff','#a43cc8','#561670']));
  for(const [x,y] of [[-2,-4],[1.6,-3],[0.4,-6.4],[2.8,-6],[-2.8,-7]]){ell(g,x,y,0.35,0.5);g.fillStyle='#ffd8ff';g.fill()}
  ell(g,-2,-7.8,1.6,1,-0.6);g.fillStyle='rgba(255,255,255,.7)';g.fill();
  g.beginPath();g.moveTo(0,-10.4);g.quadraticCurveTo(-2.2,-14.4,-5,-12);g.quadraticCurveTo(-2.8,-9.4,0,-10.4);fs(g,'#5ec05a',OUT,0.45);
  g.beginPath();g.moveTo(0,-10.4);g.quadraticCurveTo(2,-14.8,4.8,-12.6);g.quadraticCurveTo(2.8,-9.6,0,-10.4);fs(g,'#3aa84a',OUT,0.45);
}
// a thrown leaf, centred on (0,0), rocking as it flies
function drawLeaf(g,k){
  g.save();g.rotate(Math.sin(k*0.3)*0.8);
  g.beginPath();g.moveTo(-4.4,0);g.quadraticCurveTo(-0.6,-3.8,4.2,0);g.quadraticCurveTo(-0.6,3.8,-4.4,0);g.closePath();
  fs(g,grad(g,0,-2.6,0,2.6,['#c8f07a','#4ec04a','#2f8a36']),OUT,0.45);
  g.beginPath();g.moveTo(-5.6,0.5);g.lineTo(3,0);g.strokeStyle='#22632e';g.lineWidth=0.4;g.stroke();
  g.restore();
}
function drawFlower(g,k){
  g.beginPath();g.moveTo(0,0);g.lineTo(0,-6);g.strokeStyle='#2f8a36';g.lineWidth=1.1;g.stroke();
  for(const s of [-1,1]){g.beginPath();g.moveTo(0,-2);g.quadraticCurveTo(s*4.6,-4.6,s*5,-1.6);g.quadraticCurveTo(s*2.4,-0.8,0,-2);fs(g,'#4ec04a',OUT,0.45)}
  const alt=Math.floor(k/6)%2;
  g.save();g.translate(0,-9);
  for(let i=0;i<8;i++){g.save();g.rotate(k*0.05+i*TAU/8);ell(g,0,-3.4,1.7,2.4);fs(g,(i+alt)%2?'#4ec04a':'#b6ec6a',OUT,0.4);g.restore()}
  ell(g,0,0,2.9,2.9);fs(g,rgrad(g,-0.8,-0.8,3.6,['#fffbe0','#ffe07a']));
  ell(g,-0.9,-0.3,0.4,0.7);g.fillStyle=OUT;g.fill();ell(g,0.9,-0.3,0.4,0.7);g.fill();
  g.beginPath();g.arc(0,0.6,1,0.2,Math.PI-0.2);g.strokeStyle=OUT;g.lineWidth=0.4;g.stroke();
  g.restore();
}
// a spinning golden gem centred on (x,y)
function drawGem(g,x,y,t,sc=1){
  const sx=Math.cos(t);
  g.save();g.translate(x,y);g.scale(sc*Math.max(0.12,Math.abs(sx)),sc);
  poly(g,[[-4,-2.2],[-2,-5],[2,-5],[4,-2.2],[0,5.2]]);fs(g,grad(g,-4,-5,4,5,['#fff6b0','#ffcc2a','#c07a10']),'#6a3a08',0.5);
  poly(g,[[-2,-5],[2,-5],[1.2,-2.2],[-1.2,-2.2]]);g.fillStyle=sx>=0?'#fff8d0':'#ffe680';g.fill();
  poly(g,[[-4,-2.2],[4,-2.2],[0,5.2]]);g.fillStyle='rgba(176,110,16,.35)';g.fill();
  poly(g,[[-1.2,-2.2],[1.2,-2.2],[0,5.2]]);g.fillStyle='rgba(255,255,255,.35)';g.fill();
  g.restore();
  if(sx>0.75){g.save();g.translate(x-1.6*sc,y-3.4*sc);g.rotate(t*0.6);g.fillStyle='rgba(255,255,255,.9)';g.fillRect(-0.3,-1.4,0.6,2.8);g.fillRect(-1.4,-0.3,2.8,0.6);g.restore()}
}
// background pieces
const CLOUD=[[-14,0,7],[-5,-5,9],[7,-4,8],[16,1,6],[0,2,8]];
function cloud(g,x,y,s){g.save();g.translate(x,y);g.scale(s,s);
  g.fillStyle='rgba(140,180,225,.45)';for(const [cx,cy,r] of CLOUD){ell(g,cx,cy+2.2,r,r);g.fill()}
  g.fillStyle='#ffffff';for(const [cx,cy,r] of CLOUD){ell(g,cx,cy,r,r);g.fill()}g.restore()}
function tree(g,x,base,s,col){g.fillStyle='#7a4a2a';g.fillRect(x-0.8*s,base-6*s,1.6*s,6*s);
  ell(g,x,base-8*s,4.4*s,4.2*s);g.fillStyle=col;g.fill();ell(g,x-1.4*s,base-9.4*s,2*s,1.6*s);g.fillStyle=shade(col,0.25);g.fill()}
function pine(g,x,base,h,col,snow){g.fillStyle=shade(col,-0.3);g.fillRect(x-h*0.05,base-h*0.18,h*0.1,h*0.18);
  for(let i=0;i<3;i++){const w=h*(0.42-i*0.1),y0=base-h*0.12-i*h*0.25,y1=y0-h*0.42;
    poly(g,[[x-w,y0],[x,y1],[x+w,y0]]);g.fillStyle=col;g.fill();poly(g,[[x,y1],[x+w,y0],[x+w*0.2,y0]]);g.fillStyle=shade(col,-0.25);g.fill();
    if(snow){poly(g,[[x-w*0.5,y1+h*0.2],[x,y1],[x+w*0.5,y1+h*0.2],[x+w*0.18,y1+h*0.15],[x,y1+h*0.22],[x-w*0.18,y1+h*0.15]]);g.fillStyle='#f4fbff';g.fill()}}}

/* ---------- themes & tiles ---------- */
const THEMES={
 meadow:{sky:['#6fc2f2','#d4f0ff'],ground:'#c26a34',gDark:'#7d3a18',gLight:'#e0915a',grass:'#5cc24a',grassDark:'#2f8a36',grassLight:'#9be36e',
   brick:'#c9552a',brickLight:'#ec8a5a',mortar:'#5a2412',pillar:'#7fb0a8',pDark:'#3f6a66',pLight:'#c6e6de',stone:'#a0764e',sDark:'#5a3e24',sLight:'#d2a878',hut:'#e8c890',roof:'#b8402c',banner:'#ff5a3c',song:0,label:'SUNNY MEADOW'},
 cave:{sky:['#0c0a1e','#1e1a42'],ground:'#4a5aa0',gDark:'#262e60',gLight:'#7a8ad0',grass:null,
   brick:'#5a6cc0',brickLight:'#8a9ce8',mortar:'#1a1f48',pillar:'#7a64b0',pDark:'#3e2e6a',pLight:'#b8a4ec',stone:'#58608e',sDark:'#2c3058',sLight:'#8c94c4',hut:'#8c94c4',roof:'#3e2e6a',banner:'#5ef0d0',song:1,label:'CRYSTAL CAVERN'},
 dusk:{sky:['#3a2466','#ff9a5a'],ground:'#8c4a5a',gDark:'#4e2234',gLight:'#c07a80',grass:'#e8b040',grassDark:'#a86a20',grassLight:'#ffe08a',
   brick:'#b4506a',brickLight:'#e08aa0',mortar:'#3e1426',pillar:'#d8906a',pDark:'#8a4a3a',pLight:'#ffc8a0',stone:'#9a6070',sDark:'#4e2a38',sLight:'#d09aa8',hut:'#f0d0a0',roof:'#6a2a5a',banner:'#ffe05a',song:2,label:'SUNSET HEIGHTS'},
 night:{sky:['#0a0f2e','#2c2a6a'],ground:'#5a4a3a',gDark:'#2e241c',gLight:'#8a7458',grass:'#2f7a52',grassDark:'#1a4a34',grassLight:'#5ec08a',
   brick:'#6a5a8c',brickLight:'#9a8ac0',mortar:'#24183a',pillar:'#5a7a6a',pDark:'#2a3e36',pLight:'#9ac0aa',stone:'#6a6480',sDark:'#34304a',sLight:'#a09ab8',hut:'#c8a878',roof:'#3a2a5a',banner:'#b8f060',song:3,label:'MOONLIT WOODS'},
 snow:{sky:['#8ab8e8','#eaf6ff'],ground:'#6a7fa8',gDark:'#3a4a70',gLight:'#9ab0d8',grass:'#f4fbff',grassDark:'#b8d0e8',grassLight:'#ffffff',
   brick:'#5a8ac0',brickLight:'#9ac4f0',mortar:'#22406a',pillar:'#a8c8e0',pDark:'#5a7a9a',pLight:'#e8f4ff',stone:'#7a8aa8',sDark:'#3e4a66',sLight:'#c0cce0',hut:'#e8dcc8',roof:'#c03a3a',banner:'#3a7af0',song:4,label:'FROSTBITE PEAKS'}
};
// tiles are pre-drawn once per theme and screen scale; G and Gtop come in three variants to break up repeats
const tileCache={};
function tilesFor(name){
  const key=name+'@'+S;if(tileCache[key])return tileCache[key];
  const th=THEMES[name],t={},N=Math.ceil(16*S);
  const mk=f=>{const c=mkCanvas(N,N),g=c.getContext('2d');g.scale(N/16,N/16);g.lineJoin='round';f(g);return c};
  const dirt=(g,v)=>{
    g.fillStyle=th.ground;g.fillRect(0,0,16,16);
    const r=rng(v*7919+name.length*31+1);
    g.strokeStyle=shade(th.ground,-0.2);g.lineWidth=0.4;g.globalAlpha=0.5;
    for(let i=0;i<3;i++){const y=2+r()*12;g.beginPath();g.moveTo(0,y);g.bezierCurveTo(5,y+r()*2-1,11,y+r()*2-1,16,y);g.stroke()}
    g.globalAlpha=1;
    for(let i=0;i<6;i++){const x=1.8+r()*12.4,y=1.8+r()*12.4,rx=0.6+r()*1.3,ry=rx*(0.6+r()*0.3);
      ell(g,x,y+0.35,rx,ry);g.fillStyle=th.gDark;g.fill();
      ell(g,x,y,rx,ry);g.fillStyle=r()<0.5?th.gLight:shade(th.ground,0.1);g.fill();
      ell(g,x-rx*0.3,y-ry*0.35,rx*0.4,ry*0.3);g.fillStyle='rgba(255,255,255,.35)';g.fill()}};
  t.G=[0,1,2].map(v=>mk(g=>dirt(g,v)));
  t.Gtop=[0,1,2].map(v=>mk(g=>{dirt(g,v);
    if(!th.grass){g.fillStyle=grad(g,0,0,0,3.5,[th.gLight,th.ground]);g.fillRect(0,0,16,3.5);g.fillStyle='rgba(255,255,255,.45)';g.fillRect(0,0,16,0.6);return}
    const r=rng(v*104729+7);
    g.beginPath();g.moveTo(0,0);g.lineTo(16,0);g.lineTo(16,4.4);for(let x=16;x>0;x-=2)g.quadraticCurveTo(x-1,6.4+r()*1.2,x-2,4.4+r()*0.6);g.closePath();
    g.fillStyle=th.grassDark;g.fill();
    g.beginPath();g.moveTo(0,0);g.lineTo(16,0);g.lineTo(16,3.6);for(let x=16;x>0.1;x-=16/6)g.quadraticCurveTo(x-4/3,5.4,x-8/3,3.6);g.closePath();
    g.fillStyle=grad(g,0,0,0,5,[th.grassLight,th.grass]);g.fill();
    g.fillStyle='rgba(255,255,255,.45)';g.fillRect(0,0,16,0.7);
    g.strokeStyle=th.grassDark;g.lineWidth=0.35;for(let i=0;i<5;i++){const x=1+r()*14;g.beginPath();g.moveTo(x,2.8);g.lineTo(x+0.5,0.9);g.stroke()}
    if(v===2&&name!=='snow'){ell(g,10,1.8,0.95,0.95);g.fillStyle='#fff';g.fill();ell(g,10,1.8,0.4,0.4);g.fillStyle='#ffd040';g.fill()}}));
  t.B=mk(g=>{g.fillStyle=th.mortar;g.fillRect(0,0,16,16);
    for(const [x,y,w] of [[0,0,8],[8,0,8],[-4,8,8],[4,8,8],[12,8,8]]){
      rrect(g,x+0.45,y+0.45,w-0.9,7.1,1);g.fillStyle=grad(g,0,y,0,y+8,[th.brickLight,th.brick,shade(th.brick,-0.22)]);g.fill();
      g.fillStyle='rgba(255,255,255,.28)';g.fillRect(x+1.2,y+0.9,w-2.4,0.6);g.fillStyle='rgba(0,0,0,.18)';g.fillRect(x+1,y+6.6,w-2,0.5);
      const r=rng(x*13+y*7+50);g.fillStyle='rgba(0,0,0,.16)';for(let i=0;i<3;i++)g.fillRect(x+1.5+r()*(w-3),y+2+r()*4,0.5,0.5)}});
  const box=(g,base,used)=>{
    rrect(g,0.3,0.3,15.4,15.4,2.2);g.fillStyle=used?'#4a2a12':'#6a3a0c';g.fill();
    rrect(g,1,1,14,14,1.6);g.fillStyle=used?grad(g,0,1,0,15,['#a87848','#8a5a30','#6a4220']):grad(g,0,1,0,15,[shade(base,0.45),base,shade(base,-0.25)]);g.fill();
    g.fillStyle='rgba(255,255,255,.4)';g.fillRect(2,1.6,12,0.8);g.fillStyle='rgba(0,0,0,.2)';g.fillRect(2,13.6,12,0.8);
    for(const [x,y] of [[3,3],[13,3],[3,13],[13,13]]){ell(g,x,y,0.75,0.75);g.fillStyle=used?'#4a2a10':'#8a4a10';g.fill();ell(g,x-0.25,y-0.25,0.3,0.3);g.fillStyle='rgba(255,255,255,.6)';g.fill()}
    // a small Norwegian flag, faded into the metal so it stays subtle
    const flag=(red,pale,blue)=>{const x=3.3,y=4.6,w=9.4,h=6.8,cx=x+w*8/22,cy=y+h/2;
      rrect(g,x,y,w,h,0.7);g.fillStyle=red;g.fill();
      g.fillStyle=pale;g.fillRect(cx-w*2/22,y,w*4/22,h);g.fillRect(x,cy-h*2/16,w,h*4/16);
      g.fillStyle=blue;g.fillRect(cx-w/22,y,w*2/22,h);g.fillRect(x,cy-h/16,w,h*2/16)};
    g.globalAlpha=used?0.3:0.6;if(used)flag('#4a2a12','#c8a070','#3a2010');else flag('#b8492e','#f8e4a8','#3a4a78');g.globalAlpha=1};
  t.Q=['#e8a018','#f8c030','#ffd860'].map(b=>mk(g=>box(g,b,false)));
  t.U=mk(g=>box(g,null,true));
  t.S=mk(g=>{g.fillStyle=th.sDark;g.fillRect(0,0,16,16);
    poly(g,[[0,0],[16,0],[14,2],[2,2],[2,14],[0,16]]);g.fillStyle=th.sLight;g.fill();
    poly(g,[[16,0],[16,16],[0,16],[2,14],[14,14],[14,2]]);g.fillStyle=shade(th.sDark,-0.15);g.fill();
    g.fillStyle=grad(g,2,2,14,14,[shade(th.stone,0.14),th.stone,shade(th.stone,-0.08)]);g.fillRect(2,2,12,12);
    g.strokeStyle=th.sDark;g.lineWidth=0.4;g.beginPath();g.moveTo(5,2);g.lineTo(6.5,5.5);g.lineTo(5.6,8);g.moveTo(6.5,5.5);g.lineTo(9,6.4);g.moveTo(14,10);g.lineTo(11.4,11);g.lineTo(10.8,14);g.stroke()});
  t.I=mk(g=>{rrect(g,0.25,0.25,15.5,15.5,1.5);fs(g,grad(g,0,0,16,16,['#e8fbff','#9fe0ff','#5ab4e8']),'#3a8ac0',0.5);
    g.save();g.clip();g.fillStyle='rgba(255,255,255,.5)';poly(g,[[3,16],[9,0],[11,0],[5,16]]);g.fill();poly(g,[[9,16],[15,0],[15.8,0],[10,16]]);g.fill();g.restore();
    g.fillStyle='#ffffff';g.fillRect(0.8,0.6,14.4,1.2);
    g.strokeStyle='rgba(58,138,192,.6)';g.lineWidth=0.35;g.beginPath();g.moveTo(3,8);g.lineTo(5.4,10);g.lineTo(4.6,12.4);g.stroke()});
  // pillars are two tiles wide; each half draws its share of one rounded column
  const pil=(g,left,top)=>{const ox=left?0:-16;
    g.fillStyle=grad(g,ox,0,ox+32,0,[th.pDark,th.pillar,th.pLight,th.pillar,th.pDark]);g.fillRect(0,0,16,16);
    g.fillStyle='rgba(255,255,255,.18)';for(const x of [7,13,21,26]){const lx=x+ox;if(lx>=0&&lx<16)g.fillRect(lx,0,0.5,16)}
    g.fillStyle=OUT;g.fillRect(left?0:15.5,0,0.5,16);
    if(top){g.fillStyle=grad(g,ox,0,ox+32,0,[shade(th.pDark,-0.1),th.pillar,shade(th.pLight,0.25),th.pillar,shade(th.pDark,-0.1)]);g.fillRect(0,0,16,6);
      g.fillStyle='rgba(255,255,255,.45)';g.fillRect(0,0.6,16,0.8);g.fillStyle='rgba(0,0,0,.35)';g.fillRect(0,6,16,1.2);
      g.fillStyle=OUT;g.fillRect(0,0,16,0.5);g.fillRect(0,5.6,16,0.4)}};
  t['[']=mk(g=>pil(g,1,1));t[']']=mk(g=>pil(g,0,1));t['{']=mk(g=>pil(g,1,0));t['}']=mk(g=>pil(g,0,0));
  return tileCache[key]=t;
}

const hillTop=(cx,cy,rx,ry,x)=>cy-ry*Math.sqrt(Math.max(0,1-((x-cx)/rx)**2));
// Each theme's background: a fixed sky, parallax layers and a few animated touches.
// A layer repeats every span*m units (m copies with their own variation) and scrolls at f times the camera;
// its piece(g,x,id) draws one copy whose left edge is at x. Sky and layers are pre-drawn once per scale.
const BG={
  meadow:{
    sky(g){g.fillStyle=rgrad(g,64,46,60,['rgba(255,252,210,.95)','rgba(255,244,180,.35)','rgba(255,244,180,0)']);g.fillRect(0,0,140,120);
      ell(g,64,46,12,12);g.fillStyle='#fffbe6';g.fill()},
    layers:[
      {span:130,f:0.12,m:3,y0:0,y1:100,piece:(g,x,id)=>cloud(g,x+60,30+h1(id)*36,0.8+h1(id+3)*0.5)},
      {span:220,f:0.22,m:2,y0:H-140,y1:H,piece:(g,x,id)=>{const hg=70+h1(id)*40;g.beginPath();g.moveTo(x-40,H);g.quadraticCurveTo(x+40,H-hg*2,x+110,H-hg*0.6);g.quadraticCurveTo(x+160,H-hg*1.3,x+260,H);g.closePath();
        g.fillStyle=grad(g,0,H-150,0,H,['#b4d8ec','#d2ecf4']);g.fill()}},
      {span:260,f:0.4,m:2,y0:H-140,y1:H,piece:(g,x,id)=>{const cx=x+130,cy=H-26,rx=130,ry=86;ell(g,cx,cy,rx,ry);g.fillStyle=grad(g,0,cy-ry,0,cy,['#a6e08e','#78c068']);g.fill();
        for(const d of [-80,-36,22,64]){const tx=cx+d+h1(id+d)*10;tree(g,tx,hillTop(cx,cy,rx,ry,tx)+3,0.9+h1(id*3+d)*0.4,'#4e9e4a')}}},
      {span:180,f:0.6,m:2,y0:H-80,y1:H,piece:(g,x,id)=>{const cx=x+60,cy=H-28,rx=62,ry=46;ell(g,cx,cy,rx,ry);g.fillStyle=grad(g,0,cy-ry,0,cy,['#78d066','#4aa548']);g.fill();
        for(let j=0;j<5;j++){const fx=cx-45+j*22;ell(g,fx,hillTop(cx,cy,rx,ry,fx)+4+h1(id+j)*8,1.1,1.1);g.fillStyle=j%2?'#fff6f0':'#ffb0d0';g.fill()}}}]},
  cave:{
    layers:[
      {span:90,f:0.25,m:4,y0:0,y1:H,piece:(g,x,id)=>{g.beginPath();g.moveTo(x,0);g.quadraticCurveTo(x+20+h1(id)*20,H*0.5,x+6,H);g.lineTo(x+40,H);g.quadraticCurveTo(x+50,H*0.5,x+34+h1(id+1)*20,0);g.closePath();
        g.fillStyle='rgba(34,30,78,.75)';g.fill()}},
      {span:56,f:0.35,m:6,y0:20,y1:90,piece:(g,x,id)=>{poly(g,[[x,24],[x+12+h1(id+2)*4,24+26+h1(id)*34],[x+28,24]]);g.fillStyle=grad(g,x,0,x+28,0,['#2a2660','#4a44a0','#221e52']);g.fill()}},
      {span:110,f:0.5,m:3,y0:H-62,y1:H-24,piece:(g,x)=>{const cx=x+50,by=H-30;
        for(const [dx,hg,a] of [[-6,16,-0.35],[0,24,0],[6,13,0.4],[10,8,0.6]]){g.save();g.translate(cx+dx,by);g.rotate(a);
          poly(g,[[-2.6,0],[-2.6,-hg*0.75],[0,-hg],[2.6,-hg*0.75],[2.6,0]]);g.fillStyle=grad(g,-2.6,0,2.6,0,['#2fb0a0','#9ffcf0','#4ad0c0']);g.fill();
          g.strokeStyle='rgba(20,60,80,.6)';g.lineWidth=0.5;g.stroke();g.restore()}}}],
    live(g,k){
      copies(56,0.35,6,(x,id)=>{const dt=(k*0.006+h1(id))%1;if(dt<0.8){ell(g,x+13,24+26+h1(id)*34+dt*120,0.7,1.1);g.fillStyle='rgba(140,220,255,.7)';g.fill()}});
      g.fillStyle=grad(g,0,0,0,32,['#0a0818','rgba(10,8,24,0)']);g.fillRect(0,0,W,32);
      copies(110,0.5,3,(x,id)=>{const cx=x+50,by=H-30,glow=0.25+Math.sin(k*0.04+id)*0.1;
        g.fillStyle=rgrad(g,cx,by-10,30,[`rgba(94,240,208,${glow})`,'rgba(94,240,208,0)']);g.fillRect(cx-30,by-40,60,40)});
      for(let i=0;i<16;i++){const x=((i*97-camX*0.5)%(W+40)+W+40)%(W+40)-20,y=40+(i*53)%140,tw=(Math.sin(k/20+i)+1)/2;
        ell(g,x,y,1.4,1.4);g.fillStyle=`rgba(160,255,235,${tw*0.5})`;g.fill();ell(g,x,y,0.6,0.6);g.fillStyle=`rgba(220,255,250,${tw})`;g.fill()}}},
  dusk:{
    sky(g){g.fillStyle=grad(g,0,0,0,H,['#3a2466','#b04a86','#ff9a5a']);g.fillRect(0,0,W,H);
      g.fillStyle=rgrad(g,230,122,80,['rgba(255,220,140,.6)','rgba(255,160,120,0)']);g.fillRect(150,40,160,170);
      g.save();ell(g,230,122,34,34);g.clip();g.fillStyle=grad(g,0,88,0,156,['#fff4c0','#ffc060','#ff7a50']);g.fillRect(190,80,80,80);
      g.fillStyle='rgba(176,74,134,.55)';for(let i=0;i<6;i++)g.fillRect(190,124+i*6,80,1+i*0.5);g.restore()},
    layers:[
      {span:170,f:0.1,m:2,y0:30,y1:100,piece:(g,x,id)=>{g.fillStyle='rgba(255,180,210,.45)';ell(g,x+60,40+h1(id)*40,40,3.5);g.fill();ell(g,x+90,48+h1(id)*40,26,2.5);g.fill()}},
      {span:200,f:0.3,m:2,y0:H-140,y1:H,piece:(g,x,id)=>{for(const [x0,w,hg] of [[x+10,80,100+h1(id)*30],[x+110,60,70+h1(id+1)*30]]){
        poly(g,[[x0,H],[x0+6,H-hg],[x0+w-6,H-hg],[x0+w,H]]);g.fillStyle=grad(g,0,H-hg,0,H,['#9a4a80','#5a2458']);g.fill();
        g.fillStyle='rgba(255,170,150,.5)';g.fillRect(x0+6,H-hg,w-12,1)}}},
      {span:150,f:0.55,m:3,y0:H-90,y1:H,piece:(g,x,id)=>{g.fillStyle=grad(g,0,H-80,0,H,['#5a2a5a','#2e1438']);
        poly(g,[[x,H],[x+8,H-60-h1(id)*20],[x+50,H-62-h1(id)*20],[x+60,H]]);g.fill();poly(g,[[x+80,H],[x+88,H-44],[x+120,H-46],[x+126,H]]);g.fill()}}],
    live(g,k){for(let i=0;i<3;i++){const bx=((k*0.3+i*90-camX*0.15)%(W+40)+W+40)%(W+40)-20,by=60+i*14+Math.sin(k*0.05+i)*3,f=Math.sin(k*0.2+i)*2;
      g.beginPath();g.moveTo(bx-4,by-f);g.quadraticCurveTo(bx-2,by-1,bx,by);g.quadraticCurveTo(bx+2,by-1,bx+4,by-f);g.strokeStyle='#3a1838';g.lineWidth=0.7;g.stroke()}},
    // the near mesas belong in front of the birds
    liveFirst:2},
  night:{
    sky(g){g.fillStyle=rgrad(g,250,52,50,['rgba(240,240,200,.35)','rgba(240,240,200,0)']);g.fillRect(190,0,130,110);
      ell(g,250,52,18,18);g.fillStyle=rgrad(g,244,46,22,['#fffff0','#e8e4c0']);g.fill();
      g.fillStyle='rgba(180,176,140,.5)';for(const [x,y,r] of [[244,46,3.5],[256,58,2.6],[255,44,1.6],[243,59,1.4]]){ell(g,x,y,r,r);g.fill()}},
    layers:[
      {span:48,f:0.35,m:8,y0:H-140,y1:H-24,piece:(g,x,id)=>pine(g,x+24,H-30,60+h1(id)*40,'#1c2c52')},
      {span:320,f:0,m:1,y0:H-90,y1:H-30,piece:(g,x)=>{g.fillStyle=grad(g,0,H-90,0,H-30,['rgba(80,90,160,0)','rgba(80,90,160,.35)']);g.fillRect(x,H-90,320,60)}},
      {span:64,f:0.6,m:6,y0:H-110,y1:H-20,piece:(g,x,id)=>pine(g,x+30,H-28,48+h1(id)*30,'#0f1c36')}],
    live(g,k){
      for(let i=0;i<10;i++){const x=((i*113-camX*0.6+Math.sin(k/40+i)*10)%(W+20)+W+20)%(W+20)-10,y=110+(i*37)%80+Math.cos(k/30+i)*6,on=(Math.sin(k/25+i*3)+1)/2;
        g.fillStyle=rgrad(g,x,y,5,[`rgba(232,255,122,${on*0.9})`,'rgba(232,255,122,0)']);g.fillRect(x-5,y-5,10,10)}},
    // stars twinkle behind everything
    under(g,k){for(let i=0;i<40;i++){const x=((i*73-camX*0.05)%(W+20)+W+20)%(W+20)-10,y=8+(i*41)%120,r=i%5?0.5:0.9;
      ell(g,x,y,r,r);g.fillStyle=`rgba(255,255,240,${0.4+0.6*Math.abs(Math.sin(k/40+i*2))})`;g.fill()}}},
  snow:{
    layers:[
      {span:150,f:0.2,m:3,y0:H-180,y1:H-24,piece:(g,x,id)=>{const px=x+75,top=H-150-h1(id)*20,b=H-30,sy=top+(b-top)*0.28,sl=(px-x)*0.28;
        poly(g,[[x,b],[px,top],[x+150,b]]);g.fillStyle='#9ab2d4';g.fill();
        poly(g,[[px,top],[x+150,b],[px+10,b]]);g.fillStyle='#7a94bc';g.fill();
        poly(g,[[px-sl,sy],[px,top],[px+sl,sy],[px+sl*0.5,sy-4],[px+sl*0.1,sy+3],[px-sl*0.35,sy-3]]);g.fillStyle='#f4fbff';g.fill();
        poly(g,[[px,top],[px+sl,sy],[px+sl*0.5,sy-4],[px+sl*0.1,sy+3],[px+2,sy]]);g.fillStyle='#d4e4f6';g.fill()}},
      {span:110,f:0.45,m:3,y0:H-130,y1:H,piece:(g,x,id)=>{const cx=x+55,cy=H-30,rx=62,ry=42+h1(id)*14;ell(g,cx,cy,rx,ry);g.fillStyle=grad(g,0,cy-ry,0,cy,['#f4faff','#c4d6ee']);g.fill();
        pine(g,x+30,hillTop(cx,cy,rx,ry,x+30)+3,30,'#2e5a5a',true);pine(g,x+78,hillTop(cx,cy,rx,ry,x+78)+3,24,'#2e5a5a',true)}}],
    live(g,k){g.fillStyle='rgba(255,255,255,.9)';
      for(let i=0;i<40;i++){const x=(((i*67+Math.sin(k/50+i)*12-camX*0.5)%W)+W)%W,y=(i*29+k*(0.3+(i%3)*0.15))%H,r=i%4?0.7:1.2;ell(g,x,y,r,r);g.fill()}}}
};
// calls fn for each on-screen copy of a repeating piece, with the same variation id the cached strip gave it
function copies(span,f,m,fn){const o=camX*f,n0=Math.floor(o/span);for(let i=-1;i*span-o%span<W+span;i++)fn(i*span-o%span,(((n0+i)%m)+m)%m)}
const bgCache={};
function bgFor(name){
  const key=name+'@'+S;if(bgCache[key])return bgCache[key];
  const th=THEMES[name],def=BG[name],out={};
  const mk=(w,h,y0,f)=>{const c=mkCanvas(Math.ceil(w*S),Math.ceil(h*S)),g=c.getContext('2d');g.scale(S,S);g.translate(0,-y0);g.lineJoin='round';f(g);return c};
  out.sky=mk(W,H,0,g=>{g.fillStyle=grad(g,0,0,0,H,th.sky);g.fillRect(0,0,W,H);def.sky&&def.sky(g)});
  out.layers=def.layers.map(l=>{const P=l.span*l.m;
    return {l,P,c:mk(P,l.y1-l.y0,l.y0,g=>{for(let i=-2;i<=l.m+1;i++)l.piece(g,i*l.span,((i%l.m)+l.m)%l.m)})}});
  return bgCache[key]=out;
}

/* ---------- pieces drawn at their own origin for export ---------- */
// the flower power-up with its petal turn and colour swap given directly, so the animation loops cleanly
function drawFlowerF(g,rot,alt){
  g.beginPath();g.moveTo(0,0);g.lineTo(0,-6);g.strokeStyle='#2f8a36';g.lineWidth=1.1;g.stroke();
  for(const s of [-1,1]){g.beginPath();g.moveTo(0,-2);g.quadraticCurveTo(s*4.6,-4.6,s*5,-1.6);g.quadraticCurveTo(s*2.4,-0.8,0,-2);fs(g,'#4ec04a',OUT,0.45)}
  g.save();g.translate(0,-9);
  for(let i=0;i<8;i++){g.save();g.rotate(rot+i*TAU/8);ell(g,0,-3.4,1.7,2.4);fs(g,(i+alt)%2?'#4ec04a':'#b6ec6a',OUT,0.4);g.restore()}
  ell(g,0,0,2.9,2.9);fs(g,rgrad(g,-0.8,-0.8,3.6,['#fffbe0','#ffe07a']));
  ell(g,-0.9,-0.3,0.4,0.7);g.fillStyle=OUT;g.fill();ell(g,0.9,-0.3,0.4,0.7);g.fill();
  g.beginPath();g.arc(0,0.6,1,0.2,Math.PI-0.2);g.strokeStyle=OUT;g.lineWidth=0.4;g.stroke();
  g.restore();
}
// the goal pole, foot at (0,0), ten tiles tall
function drawPole(g){
  g.fillStyle=grad(g,-1.2,0,1.2,0,['#8a8aa0','#ffffff','#b8b8cc','#5a5a70']);g.fillRect(-1.2,-10*T,2.4,10*T);
  ell(g,0,-10*T-3,3.2,3.2);fs(g,rgrad(g,-1,-10*T-4,4.5,['#fffbe0','#ffd040','#b07a10']),OUT,0.5);
}
// the pennant hanging from the pole at (0,0), waving with phase k
function drawPennant(g,k,banner){
  const wv=n=>Math.sin(k+n)*1.4;
  g.beginPath();g.moveTo(-1.2,0);g.quadraticCurveTo(-9,1.5+wv(0),-19,7+wv(1));g.quadraticCurveTo(-9,12.5+wv(2),-1.2,14);g.closePath();
  fs(g,grad(g,-19,0,0,0,[shade(banner,-0.25),banner,shade(banner,0.25)]),OUT,0.5);
  const cy=7.4+wv(1)*0.5;g.fillStyle='rgba(255,255,255,.9)';ell(g,-7.5,cy+0.8,1.6,1.25);g.fill();
  for(const [dx,dy] of [[-1.6,-1],[0,-1.8],[1.6,-1]]){ell(g,-7.5+dx,cy+dy-0.4,0.6,0.7);g.fill()}
}
// Dag's hut, its left edge and the ground at (0,0); the chimney smoke is drawn live by the game
function drawHut(g,th){
  const hx=0,hy=0;
  rrect(g,hx+44,hy-72,8,18,1);fs(g,grad(g,hx+44,0,hx+52,0,[th.sLight,th.stone,th.sDark]));
  rrect(g,hx+4,hy-44,56,44,1);fs(g,grad(g,0,hy-44,0,hy,[shade(th.hut,0.1),th.hut,shade(th.hut,-0.18)]));
  g.strokeStyle='rgba(60,30,20,.25)';g.lineWidth=0.5;for(let y=hy-38;y<hy-6;y+=6){g.beginPath();g.moveTo(hx+4.5,y);g.lineTo(hx+59.5,y);g.stroke()}
  for(let x=hx+5;x<hx+59;x+=7){rrect(g,x,hy-6,6.4,6,1.6);fs(g,grad(g,0,hy-6,0,hy,[th.sLight,th.stone]),th.sDark,0.4)}
  poly(g,[[hx-6,hy-40],[hx+32,hy-70],[hx+70,hy-40]]);fs(g,grad(g,0,hy-70,0,hy-40,[shade(th.roof,0.2),th.roof,shade(th.roof,-0.25)]));
  g.save();poly(g,[[hx-6,hy-40],[hx+32,hy-70],[hx+70,hy-40]]);g.clip();g.strokeStyle=shade(th.roof,-0.35);g.lineWidth=0.5;
  for(let y=hy-64,r=0;y<hy-40;y+=5,r++)for(let x=hx-8+(r%2)*3;x<hx+72;x+=6){g.beginPath();g.arc(x,y,3,0,Math.PI);g.stroke()}g.restore();
  g.beginPath();g.moveTo(hx-6,hy-40);g.lineTo(hx+70,hy-40);g.strokeStyle=shade(th.roof,0.35);g.lineWidth=1.2;g.stroke();
  g.beginPath();g.moveTo(hx+24,hy);g.lineTo(hx+24,hy-20);g.arc(hx+32,hy-20,8,Math.PI,0);g.lineTo(hx+40,hy);g.closePath();fs(g,grad(g,0,hy-28,0,hy,['#8a5a32','#4a2a14']));
  g.strokeStyle='rgba(0,0,0,.3)';g.lineWidth=0.5;for(const x of [28,32,36]){g.beginPath();g.moveTo(hx+x,hy-25);g.lineTo(hx+x,hy);g.stroke()}
  ell(g,hx+37,hy-12,0.9,0.9);g.fillStyle='#ffd040';g.fill();
  for(const wx of [hx+10,hx+45]){g.fillStyle=rgrad(g,wx+4.5,hy-29.5,14,['rgba(255,220,120,.4)','rgba(255,220,120,0)']);g.fillRect(wx-10,hy-44,29,29);
    rrect(g,wx,hy-34,9,9,1);fs(g,rgrad(g,wx+4.5,hy-29.5,7,['#fff6c0','#ffc050']));
    g.beginPath();g.moveTo(wx+4.5,hy-34);g.lineTo(wx+4.5,hy-25);g.moveTo(wx,hy-29.5);g.lineTo(wx+9,hy-29.5);g.strokeStyle=OUT;g.lineWidth=0.6;g.stroke()}
}
function drawDebris(g,th){rrect(g,-3,-2.5,6,5,1);fs(g,grad(g,0,-2.5,0,2.5,[th.brickLight,th.brick]),th.mortar,0.5)}
// a soft round glow centred on (0,0); the game tints its strength with alpha
function drawGlow(g,r,rgb){g.fillStyle=rgrad(g,0,0,r,[`rgba(${rgb},1)`,`rgba(${rgb},.45)`,`rgba(${rgb},0)`]);g.fillRect(-r,-r,2*r,2*r)}
