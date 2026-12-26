// Dag's Dash art: every sprite, tile and background is drawn here with canvas vector shapes,
// then tools/export_art.py renders it all to PNG strips in assets/gfx for the game to load.
// Lifted from the browser version (pips_dash/Pips-Dash.html) and grown from there.
'use strict';
const W=320,H=240,T=16;
let S=6,camX=0;     // export scale: pixels per game unit (the game's highest detail)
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

let PAL_HERO={skin:'#f6c9a0',beard:'#f2cd6a',beardD:'#c8963a',wool:'#1d2f63',woolD:'#111c40',yoke:'#f4efe2',hat:'#f4efe2',hatD:'#c8202e',pants:'#4a4038',sock:'#e6dcc8',boot:'#3a2418'};
let PAL_FROST={skin:'#f6c9a0',beard:'#f2cd6a',beardD:'#c8963a',wool:'#eef4fa',woolD:'#bccde2',yoke:'#c8202e',hat:'#ffffff',hatD:'#2f6fd0',pants:'#33415e',sock:'#ffffff',boot:'#2a1830'};
// Dagny, his sister: the same little body, but plaits for a beard and a skirt over her breeches
const DAGNY={plaits:1,skin:'#f8d0aa',beard:'#f0b850',beardD:'#b8782a',wool:'#b8283c',woolD:'#7a1428',yoke:'#f4efe2',hat:'#f4efe2',hatD:'#2f7ac8',pants:'#3a3450',sock:'#f4efe2',boot:'#3a2418',skirt:'#24407a',ribbon:'#e8384a'};
const DAGNY_FROST={...DAGNY,wool:'#eef4fa',woolD:'#bccde2',yoke:'#2f7ac8',skirt:'#8fb4dc',hatD:'#58b0e8',sock:'#ffffff',ribbon:'#2f6fd0'};
// one plait, hanging from (x,y) and swinging by a, tied with a ribbon
function drawPlait(g,x,y,a,pal){
  g.save();g.translate(x,y);g.rotate(a);
  for(let i=0;i<4;i++){ell(g,i%2?0.35:-0.35,0.7+i*1.35,1.25-i*0.08,0.95);fs(g,i%2?pal.beard:shade(pal.beard,-0.12),OUT,0.35)}
  ell(g,0,6.6,0.8,1.1);fs(g,pal.beard,OUT,0.35);
  rrect(g,-1.2,5.1,2.4,0.95,0.4);fs(g,pal.ribbon,OUT,0.35);g.restore()}
// Dag, a little Norwegian man, with feet at (0,0), facing +x. pose: stand|walk|jump|skid; t: stride phase; k: frame count for idle motion
function drawHero(g,pose,t,k,pal){
  g.lineJoin=g.lineCap='round';
  const swim=pose==='swim',sw=pose==='walk'||swim?Math.sin(t):0,air=pose==='jump',crouch=pose==='crouch';
  // crouching lowers everything and folds the legs out to the sides in a squat
  const bob=crouch?3.3:pose==='walk'?-Math.abs(Math.cos(t))*0.5:pose==='stand'?Math.sin(k*0.06)*0.15:0;
  const leg=(x,a,far)=>{g.save();g.translate(x,-4.4+bob);g.rotate(a);
    rrect(g,-1.5,-0.4,3,3,1);fs(g,far?shade(pal.pants,-0.3):pal.pants);
    rrect(g,-1.15,1.9,2.3,1.4,0.4);fs(g,far?shade(pal.sock,-0.2):pal.sock,null);
    rrect(g,-1.3,3,3.5,1.5,0.7);fs(g,pal.boot);g.restore()};
  const arm=(x,a,far)=>{g.save();g.translate(x,-7.8+bob);g.rotate(a);
    rrect(g,-1.1,-0.4,2.2,4,1);fs(g,far?pal.woolD:pal.wool);
    ell(g,0,3.8,1.2,1.15);fs(g,far?shade(pal.hatD,-0.3):pal.hatD);g.restore()};
  // swimming: arms sweep from overhead down to the sides, legs flutter-kick behind
  const A=swim?[0.5+sw*0.45,0.5-sw*0.45]:crouch?[1.25,-1.25]:air?[0.8,-0.7]:pose==='skid'?[0.35,-0.55]:[sw*0.65,-sw*0.65];
  const H=swim?[-2.6+sw*1.1,-2.6-sw*1.1]:crouch?[-1.3,-0.9]:air?[-2.3,1.9]:pose==='skid'?[-1.1,1.1]:[-sw*0.8,sw*0.8];
  arm(2.6,H[1],1);leg(1,-A[0],1);
  // knitted sweater: dark wool with a pale patterned yoke and hem
  const body=()=>rrect(g,-4.3,-9.6+bob,8.6,6.4,2.6);
  body();fs(g,grad(g,0,-9.6,0,-3.2,[pal.wool,pal.woolD]));
  g.save();body();g.clip();g.fillStyle=pal.yoke;g.fillRect(-5,-10+bob,10,3);g.fillRect(-5,-4.2+bob,10,1.1);
  g.fillStyle=pal.wool;for(let x=-4;x<=4;x+=2){poly(g,[[x,-7.9+bob],[x+0.7,-7.2+bob],[x,-6.5+bob],[x-0.7,-7.2+bob]]);g.fill()}
  g.restore();body();g.strokeStyle=OUT;g.lineWidth=0.55;g.stroke();
  leg(-1,A[0],0);
  if(pal.plaits){const f=air||swim?1.1:Math.abs(sw)*0.5;
    poly(g,[[-3.9,-4.9+bob],[3.9,-4.9+bob],[5+f,-1.9+bob*0.6],[-5-f,-1.9+bob*0.6]]);fs(g,pal.skirt,OUT,0.5);
    g.strokeStyle=pal.yoke;g.lineWidth=0.6;g.beginPath();g.moveTo(-4.5-f,-2.6+bob*0.6);g.lineTo(4.5+f,-2.6+bob*0.6);g.stroke()}
  arm(-1.8,H[0],0);
  // head
  g.save();g.translate(1.2,-11+bob*1.2);if(air)g.rotate(-0.08);
  // long knitted hat flopping out behind, with a pompom on the end
  const fl=Math.sin(k*0.25)*0.7,lift=air||swim?-2.6:pose==='walk'?-0.7:crouch?2.4:1.2;
  const hx=-8.2,hy=-1.4+lift+fl;
  g.beginPath();g.moveTo(1,-5.6);g.quadraticCurveTo(-5,-6.4,hx,hy);g.quadraticCurveTo(-4.6,-2.2,-3.6,-1.8);g.closePath();
  fs(g,grad(g,1,0,hx,0,[pal.hat,pal.hatD,pal.hat,pal.hatD]));
  ell(g,hx,hy,1.5,1.5);fs(g,'#fff');
  // face and big beard, or plaits
  const swing=Math.sin(k*0.25+0.8)*0.12+(air?1.15:swim?1.3:pose==='walk'?0.4+sw*0.18:pose==='skid'?-0.35:crouch?1.25:0.08);
  if(pal.plaits)drawPlait(g,1.4,0.6,swing*0.8,pal);
  ell(g,0.2,-0.6,3.5,3.2);fs(g,pal.skin);
  if(pal.plaits){
    ell(g,0.3,0.2,3.6,3.1);fs(g,pal.skin);
    g.fillStyle='rgba(238,110,100,.55)';ell(g,1.2,0.9,0.95,0.65);g.fill();
    g.beginPath();g.moveTo(1.7,1.6);g.quadraticCurveTo(2.5,2.3,3.2,1.5);g.strokeStyle=OUT;g.lineWidth=0.45;g.stroke();
    g.beginPath();g.moveTo(-3.6,-2.6);g.quadraticCurveTo(-4,1.6,-2.2,2.4);g.quadraticCurveTo(-1.6,-0.6,1.8,-2.6);g.closePath();fs(g,pal.beard,OUT,0.4);
    drawPlait(g,-2.4,1.2,swing,pal);
  }else{
  g.beginPath();g.moveTo(-3.3,-0.5);g.bezierCurveTo(-3.6,3.4,-0.8,5.6,2.4,5.2);g.bezierCurveTo(4.6,4.2,4.8,1.6,3.8,0.6);g.quadraticCurveTo(0.6,1.5,-0.5,-0.4);g.quadraticCurveTo(-1.8,-1,-3.3,-0.5);g.closePath();
  fs(g,grad(g,0,-0.5,0,5.4,[pal.beard,pal.beardD]));
  g.strokeStyle=pal.beardD;g.lineWidth=0.35;for(const [x,y] of [[-1.2,2.2],[0.6,3.2],[2.2,2.4]]){g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(x+0.3,y+0.8,x+0.1,y+1.3);g.stroke()}
  }
  ell(g,3.5,0,pal.plaits?0.9:1.2,pal.plaits?0.8:1);fs(g,'#ee9a7c');
  if(k%220<6){g.beginPath();g.moveTo(0.8,-1.2);g.quadraticCurveTo(1.5,-0.7,2.2,-1.2);g.strokeStyle=OUT;g.lineWidth=0.5;g.stroke()}
  else{ell(g,1.6,-1.2,0.65,0.9);g.fillStyle=OUT;g.fill();ell(g,1.8,-1.55,0.25,0.3);g.fillStyle='#fff';g.fill()}
  // hat crown and folded brim
  g.beginPath();g.moveTo(-3.6,-2.8);g.bezierCurveTo(-3.6,-7.2,3.4,-7.2,3.8,-2.8);g.closePath();fs(g,grad(g,0,-6,0,-2,[pal.hatD,shade(pal.hatD,-0.25)]));
  rrect(g,-4,-4,8.2,1.8,0.8);fs(g,pal.hat);
  g.restore();
}
// a lemming: a round little rodent in black and gold, scurrying right; flat when stomped
function drawLemming(g,k,flat){
  g.save();if(flat)g.scale(1.15,0.45);
  const st=Math.sin(k*0.3);
  if(!flat)for(const [x,p] of [[-3.6,0],[3.4,1]]){ell(g,x+(p?st:-st)*0.9,-0.8,1.7,1.1);fs(g,'#e8b48a',OUT,0.35)}
  g.beginPath();g.moveTo(-7,-2);g.bezierCurveTo(-7.6,-9.6,-2,-11.6,1.4,-11.2);g.bezierCurveTo(5.6,-10.8,8,-7.4,7.4,-3);g.quadraticCurveTo(0,-0.6,-7,-2);g.closePath();
  fs(g,grad(g,0,-11,0,-1,['#c8903e','#a06a28','#7a4a1a']),OUT,0.5);
  // black saddle over the head and shoulders
  g.beginPath();g.moveTo(-2,-10.8);g.bezierCurveTo(3,-11.8,7.4,-8.6,7.4,-4.6);g.quadraticCurveTo(4,-6,2.6,-8.6);g.quadraticCurveTo(0,-7.6,-2,-10.8);g.closePath();g.fillStyle='#1e1612';g.fill();
  ell(g,4.8,-3.2,2.6,1.8);g.fillStyle='#f4dcb4';g.fill();
  ell(g,1.6,-10.4,1.4,1.2);fs(g,'#1e1612');
  ell(g,5.2,-6.4,0.9,1.05);g.fillStyle='#fff';g.fill();ell(g,5.5,-6.4,0.55,0.75);g.fillStyle=OUT;g.fill();
  ell(g,7.5,-4.2,0.6,0.5);g.fillStyle='#ff9aa8';g.fill();
  g.strokeStyle='rgba(255,255,255,.6)';g.lineWidth=0.25;for(const d of [-0.4,0.4]){g.beginPath();g.moveTo(7.2,-3.8);g.lineTo(9.6,-3.8+d*2);g.stroke()}
  ell(g,-3,-8.6,2.2,0.9,-0.4);g.fillStyle='rgba(255,255,255,.35)';g.fill();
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
// a hedgehog: all prickles on top, so never stomp it
function drawHedgehog(g,k){
  const st=Math.sin(k*0.3);
  for(const [x,p] of [[-3.5,0],[3,1]]){ell(g,x+(p?st:-st)*0.8,-1,2,1.2);fs(g,'#3a2a20')}
  for(let i=0;i<9;i++){const a=Math.PI*(1.0+i*0.115),nx=Math.cos(a),ny=Math.sin(a),cx=nx*6,cy=-4.4+ny*6;
    poly(g,[[cx-ny*1.4,cy+nx*1.4],[cx+nx*3.6,cy+ny*3.6],[cx+ny*1.4,cy-nx*1.4]]);fs(g,grad(g,cx,cy,cx+nx*3.6,cy+ny*3.6,['#5a4030','#e8dcc4']),OUT,0.4)}
  g.beginPath();g.moveTo(-7,-2);g.bezierCurveTo(-7.4,-9,-3,-11.2,0.5,-11);g.bezierCurveTo(4.6,-10.8,7.6,-7.6,7,-2.4);g.quadraticCurveTo(0,-0.4,-7,-2);g.closePath();
  fs(g,rgrad(g,-2,-8.5,11,['#a08468','#6a5040','#3a2a20']));
  g.strokeStyle='rgba(240,230,210,.5)';g.lineWidth=0.4;for(let i=0;i<7;i++){const x=-5+i*1.6;g.beginPath();g.moveTo(x,-3.4-i%2);g.lineTo(x+1.4,-8.6+Math.abs(i-3)*0.7);g.stroke()}
  g.beginPath();g.moveTo(2.6,-6.8);g.quadraticCurveTo(7,-6.6,9.4,-3);g.quadraticCurveTo(6,-1.4,3,-1.8);g.closePath();fs(g,'#d8bc98',OUT,0.4);
  ell(g,9.4,-3.1,0.8,0.7);g.fillStyle=OUT;g.fill();
  ell(g,5.6,-4.8,0.7,0.9);g.fillStyle=OUT;g.fill();ell(g,5.8,-5.1,0.25,0.28);g.fillStyle='#fff';g.fill();
}
// the power-up that makes Dag big: a Norwegian waffle heart (vaffelhjerte), dusted with sugar.
// (The game still calls it a berry.)
function drawBerry(g){
  const heart=()=>{g.beginPath();g.moveTo(0,0);g.bezierCurveTo(-3,-2.6,-7.2,-5.4,-6.4,-9.4);g.bezierCurveTo(-5.8,-12.6,-1.6,-13,0,-10);
    g.bezierCurveTo(1.6,-13,5.8,-12.6,6.4,-9.4);g.bezierCurveTo(7.2,-5.4,3,-2.6,0,0);g.closePath()};
  heart();fs(g,rgrad(g,-1.6,-9,9,['#ffe29a','#f0b04a','#b8701e']));
  // the waffle grid, pressed in a little darker
  g.save();heart();g.clip();
  g.strokeStyle='rgba(140,76,16,.55)';g.lineWidth=0.55;
  for(let d=-14;d<=14;d+=2.6){g.beginPath();g.moveTo(d-8,0);g.lineTo(d+8,-14);g.stroke();g.beginPath();g.moveTo(d+8,0);g.lineTo(d-8,-14);g.stroke()}
  g.fillStyle='rgba(255,236,170,.35)';ell(g,-3.4,-9.4,1.8,1.2,-0.6);g.fill();
  g.restore();
  heart();g.strokeStyle='#6a3a08';g.lineWidth=0.5;g.stroke();
  // a dusting of sugar
  g.fillStyle='rgba(255,255,255,.85)';for(const [x,y] of [[-3.6,-10],[-2,-8.4],[2.4,-10.4],[3.8,-8],[0.6,-6.6],[-1,-4.2],[1.8,-3.6]]){ell(g,x,y,0.4,0.4);g.fill()}
}
// a thrown leaf, centred on (0,0), rocking as it flies
// a thrown snowball, centred on (0,0), turning as it flies
function drawSnowShot(g,rot){
  g.save();g.rotate(rot);
  ell(g,0,0,3.6,3.6);fs(g,rgrad(g,-1.2,-1.2,4.6,['#ffffff','#e4f2ff','#9ab8d8']),OUT,0.45);
  g.fillStyle='rgba(120,160,200,.6)';for(const [x,y] of [[1.2,0.8],[-0.6,1.6],[1.6,-1]]){ell(g,x,y,0.5,0.4);g.fill()}
  g.restore();
}
// a spinning golden gem centred on (x,y)
// the collectible: a gold krone coin with a hole through the middle, spinning on its edge,
// centred on (x,y). (The game still calls it a gem; save files count "gems".)
function drawGem(g,x,y,t,sc=1){
  const sx=Math.cos(t),w=Math.max(0.14,Math.abs(sx)),front=sx>=0;
  g.save();g.translate(x,y);g.scale(sc,sc);
  // the coin's edge, seen as it turns
  const th=1.1*(1-w)+0.35;
  g.save();g.translate(front?th:-th,0);g.scale(w,1);ell(g,0,0,5.4,5.4);fs(g,'#a8700e','#5a3606',0.5);g.restore();
  g.save();g.scale(w,1);
  ell(g,0,0,5.4,5.4);fs(g,grad(g,-5,-5,5,5,front?['#fff4a8','#ffcc2a','#c8860e']:['#ffe680','#e8aa1a','#a86a0a']),'#5a3606',0.5/w>1.6?0.3:0.5);
  ell(g,0,0,3.9,3.9);g.strokeStyle='rgba(120,70,8,.55)';g.lineWidth=0.5;g.stroke();
  // little dots around the rim, like the pattern on a real krone
  g.fillStyle='rgba(255,250,210,.8)';for(let a=0;a<8;a++){const r=4.65;ell(g,Math.cos(a*TAU/8)*r,Math.sin(a*TAU/8)*r,0.32,0.32);g.fill()}
  // the hole
  g.save();g.globalCompositeOperation='destination-out';ell(g,0,0,1.5,1.5);g.fill();g.restore();
  ell(g,0,0,1.5,1.5);g.strokeStyle='#5a3606';g.lineWidth=0.45;g.stroke();
  ell(g,-2.2,-2.6,1.6,0.7,-0.7);g.fillStyle='rgba(255,255,255,.55)';g.fill();
  g.restore();g.restore();
  if(sx>0.75){g.save();g.translate(x-2.4*sc,y-3.4*sc);g.rotate(t*0.6);g.fillStyle='rgba(255,255,255,.9)';g.fillRect(-0.3,-1.4,0.6,2.8);g.fillRect(-1.4,-0.3,2.8,0.6);g.restore()}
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
let THEMES={
 meadow:{sky:['#4f9fe0','#d2ecff'],ground:'#7a5236',gDark:'#4a301e',gLight:'#a37653',grass:'#4cae4c',grassDark:'#2c7a32',grassLight:'#8fd66c',
   brick:'#a8322a',brickLight:'#d25a48',mortar:'#4a1410',pillar:'#ecebe4',pDark:'#aeab9c',pLight:'#ffffff',bark:'birch',stone:'#8a8c88',sDark:'#4e504c',sLight:'#c4c6c0',hut:'#a8322a',roof:'#4f8a36',banner:'#ba0c2f',song:0,label:'FJORD MEADOWS'},
 cave:{sky:['#080a14','#18202e'],ground:'#4e5a6e',gDark:'#262c3a',gLight:'#7e8aa0',grass:null,
   brick:'#5e6a80',brickLight:'#8c98ae',mortar:'#161a24',pillar:'#707a8c',pDark:'#3a4050',pLight:'#a8b2c4',bark:'stone',stone:'#5a6274',sDark:'#2c3140',sLight:'#8e96a8',hut:'#8a3a30',roof:'#4a6a3a',banner:'#ba0c2f',song:1,label:'TROLL CAVES'},
 dusk:{sky:['#5a6aa8','#ffd08a'],ground:'#6e6458',gDark:'#3a322a',gLight:'#9c9080',grass:'#9c5aa2',grassDark:'#68386e',grassLight:'#cc92d0',
   brick:'#8c4a3c',brickLight:'#b87262',mortar:'#2e1a16',pillar:'#b47a48',pDark:'#6a4424',pLight:'#e4b482',bark:'log',stone:'#7a7470',sDark:'#3e3a38',sLight:'#b0aaa4',hut:'#a8322a',roof:'#6a8a3a',banner:'#ba0c2f',song:2,label:'MIDNIGHT SUN CLIFFS'},
 night:{sky:['#04101e','#0f3442'],ground:'#4a3e30',gDark:'#261e16',gLight:'#7a6a54',grass:'#2a6a48',grassDark:'#17402c',grassLight:'#4eae7e',
   brick:'#6a3a34',brickLight:'#965a50',mortar:'#1e1010',pillar:'#6a523a',pDark:'#3a2a1c',pLight:'#a08060',bark:'log',stone:'#5e6470',sDark:'#30343c',sLight:'#9aa0aa',hut:'#8e2c24',roof:'#335a30',banner:'#ba0c2f',song:3,label:'NORTHERN LIGHTS FOREST'},
 snow:{sky:['#7eb2e4','#eaf6ff'],ground:'#6a7fa8',gDark:'#3a4a70',gLight:'#9ab0d8',grass:'#f4fbff',grassDark:'#b8d0e8',grassLight:'#ffffff',
   brick:'#4a6a9a',brickLight:'#7e9ed0',mortar:'#1c2e4e',pillar:'#ecebe4',pDark:'#aeab9c',pLight:'#ffffff',bark:'birch',snowcap:true,stone:'#7a8aa8',sDark:'#3e4a66',sLight:'#c0cce0',hut:'#a8322a',roof:'#f4fbff',banner:'#ba0c2f',song:4,label:'JOTUNHEIMEN'}
};
// tiles are pre-drawn once per theme and screen scale; G and Gtop come in three variants to break up repeats
const tileCache={};
function tilesFor(name){
  const key=(STYLE?STYLE.name:'')+name+'@'+S;if(tileCache[key])return tileCache[key];
  const th=THEMES[name],t={},N=Math.ceil(16*S);
  const mk=f=>{const c=mkCanvas(N,N),g=c.getContext('2d');g.scale(N/16,N/16);g.lineJoin='round';f(g);return tint(c,STYLE&&STYLE.tileTint)};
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
  const pil=(g,left,top)=>{const ox=left?0:-16,bark=th.bark;
    g.fillStyle=grad(g,ox,0,ox+32,0,[th.pDark,th.pillar,th.pLight,th.pillar,th.pDark]);g.fillRect(0,0,16,16);
    if(bark==='birch'){g.fillStyle='#2a2420';
      for(const [mx,my,mw] of (top?[[5,9,6],[20,12,5]]:[[4,2,6],[19,5,7],[10,9,4],[24,12,5],[7,14,3]]))g.fillRect(mx+ox,my,mw,0.9)}
    else if(bark==='log'){g.strokeStyle=shade(th.pDark,-0.25);g.lineWidth=0.5;g.globalAlpha=0.6;
      for(const mx of [3,8,13,19,24,29]){g.beginPath();g.moveTo(mx+ox,0);g.bezierCurveTo(mx+ox+1,5,mx+ox-1,11,mx+ox,16);g.stroke()}g.globalAlpha=1}
    else{g.fillStyle='rgba(0,0,0,.25)';g.fillRect(0,7.6,16,0.6);g.fillStyle='rgba(255,255,255,.2)';g.fillRect(0,8.2,16,0.4)}
    g.fillStyle=OUT;g.fillRect(left?0:15.5,0,0.5,16);
    if(top){
      if(bark==='stone'){g.fillStyle=grad(g,ox,0,ox+32,0,[shade(th.pDark,-0.1),th.pillar,shade(th.pLight,0.25),th.pillar,shade(th.pDark,-0.1)]);g.fillRect(0,0,16,6);
        g.fillStyle='rgba(255,255,255,.45)';g.fillRect(0,0.6,16,0.8);g.fillStyle='rgba(0,0,0,.35)';g.fillRect(0,6,16,1.2)}
      else{ // the sawn end of the trunk, with its growth rings
        g.fillStyle=grad(g,0,0,0,6,['#f4dcae','#d8b47e']);g.fillRect(0,0,16,6);
        g.save();g.beginPath();g.rect(0,0,16,6);g.clip();g.strokeStyle='#b08048';g.lineWidth=0.4;
        for(const [rx,ry] of [[12,2.3],[8,1.5],[4,0.8]]){ell(g,ox+16,3,rx,ry);g.stroke()}g.restore();
        g.fillStyle=th.pDark;g.fillRect(0,5,16,1.2)}
      if(th.snowcap){g.beginPath();g.moveTo(0,3.2);for(let x=0;x<=16;x+=2)g.quadraticCurveTo(x+1,4.6+((x+ox)%6===0?1.2:0),x+2,3.2);g.lineTo(16,0);g.lineTo(0,0);g.closePath();g.fillStyle='#ffffff';g.fill()}
      g.fillStyle=OUT;g.fillRect(0,0,16,0.5);g.fillRect(0,5.6,16,0.4)}};
  t['[']=mk(g=>pil(g,1,1));t[']']=mk(g=>pil(g,0,1));t['{']=mk(g=>pil(g,1,0));t['}']=mk(g=>pil(g,0,0));
  // a cellar hatch set into the ground: a wooden trapdoor with iron straps and a ring
  t.K=mk(g=>{dirt(g,1);
    g.fillStyle=th.gDark;g.fillRect(0.6,0,14.8,4.6);
    rrect(g,1.4,0.2,13.2,3.8,0.8);fs(g,grad(g,0,0,0,4,['#c08a52','#8a5a2e']),OUT,0.4);
    g.strokeStyle='rgba(60,30,10,.5)';g.lineWidth=0.35;for(const x of [4.6,8,11.4]){g.beginPath();g.moveTo(x,0.4);g.lineTo(x,3.8);g.stroke()}
    g.fillStyle='#4a4a52';g.fillRect(2.4,0.9,11.2,0.7);g.fillRect(2.4,2.6,11.2,0.7);
    ell(g,8,2.1,1.2,0.8);g.strokeStyle='#d0c8b0';g.lineWidth=0.45;g.stroke()});
  // the bonus room's door out: planks in a frame, the top half with a little window of daylight
  const door=(g,top)=>{g.fillStyle=th.sDark;g.fillRect(0,0,16,16);
    rrect(g,1.6,top?1.4:0,12.8,top?14.6:16,top?3:0);fs(g,grad(g,0,0,16,0,['#7a4a24','#a8703c','#7a4a24']),OUT,0.45);
    g.strokeStyle='rgba(50,24,8,.5)';g.lineWidth=0.4;for(const x of [4.8,8,11.2]){g.beginPath();g.moveTo(x,top?2:0);g.lineTo(x,16);g.stroke()}
    if(top){rrect(g,5.4,4,5.2,4.4,1);fs(g,rgrad(g,8,6.2,4,['#fff8d0','#ffd060']),OUT,0.35);g.fillStyle=OUT;g.fillRect(7.8,4,0.4,4.4);g.fillRect(5.4,6,5.2,0.4)}
    else{g.fillStyle='#3a3a42';g.fillRect(1.6,3,12.8,0.9);ell(g,12,8,0.9,0.9);g.fillStyle='#ffd040';g.fill()}};
  t.Dt=mk(g=>door(g,true));t.D=mk(g=>door(g,false));
  return tileCache[key]=t;
}

const hillTop=(cx,cy,rx,ry,x)=>cy-ry*Math.sqrt(Math.max(0,1-((x-cx)/rx)**2));
// Each theme's background: a fixed sky, parallax layers and a few animated touches.
// A layer repeats every span*m units (m copies with their own variation) and scrolls at f times the camera;
// its piece(g,x,id) draws one copy whose left edge is at x. Sky and layers are pre-drawn once per scale.
// a birch: white trunk with black marks and a light, airy crown
function birch(g,x,base,s){
  g.fillStyle='#f4f2ea';g.fillRect(x-0.7*s,base-9*s,1.4*s,9*s);
  g.fillStyle='#2a2420';for(const y of [2,4.5,7])g.fillRect(x-0.7*s,base-y*s,(0.6+((y*7)%3)*0.3)*s,0.35*s);
  for(const [dx,dy,r] of [[0,-11,3.4],[-2.2,-9.4,2.6],[2.3,-9.6,2.6],[0,-13.4,2.2]]){ell(g,x+dx*s,base+dy*s,r*s,r*0.9*s);g.fillStyle='#6cb84e';g.fill()}
  ell(g,x-1*s,base-12.4*s,1.6*s,1.1*s);g.fillStyle='#9ad874';g.fill()}
// a little red boathouse / cabin seen from afar, its left edge and the ground at (x,base)
function redHouse(g,x,base,s,turf){
  g.fillStyle='#a8322a';g.fillRect(x,base-5*s,8*s,5*s);
  poly(g,[[x-0.8*s,base-5*s],[x+4*s,base-8.6*s],[x+8.8*s,base-5*s]]);g.fillStyle=turf||'#3e6e2e';g.fill();
  g.fillStyle='#f4efe2';g.fillRect(x,base-5*s,0.5*s,5*s);g.fillRect(x+7.5*s,base-5*s,0.5*s,5*s);g.fillRect(x+2.6*s,base-3.6*s,1.6*s,1.6*s)}
// a stave church silhouette: stacked steep roofs, a spire, and dragon heads on the gables
function stave(g,x,base,s){
  const wood='#3a2418',roof='#24140e';
  g.fillStyle=wood;g.fillRect(x-7*s,base-7*s,14*s,7*s);
  for(const [w,y,h] of [[10,-7,5],[7.5,-11,4.5],[5,-14.6,4],[2.6,-17.8,3.4]]){
    poly(g,[[x-w*s,base+y*s],[x,base+(y-h)*s],[x+w*s,base+y*s]]);g.fillStyle=roof;g.fill();
    g.fillStyle=wood;g.fillRect(x-w*0.62*s,base+(y-h*0.55)*s,w*1.24*s,h*0.55*s)}
  poly(g,[[x-0.8*s,base-21*s],[x,base-27*s],[x+0.8*s,base-21*s]]);g.fillStyle=roof;g.fill();
  g.strokeStyle=roof;g.lineWidth=0.5*s;for(const [w,y,h] of [[7.5,-11,4.5],[5,-14.6,4]])for(const d of [-1,1]){
    g.beginPath();g.moveTo(x+d*w*0.5*s,base+(y-h*0.5)*s);g.quadraticCurveTo(x+d*w*0.9*s,base+(y-h*1.2)*s,x+d*w*1.05*s,base+(y-h*0.9)*s);g.stroke()}
  g.fillStyle='#ffd890';g.fillRect(x-1*s,base-4*s,2*s,4*s)}
let BG={
  // Fjord Meadows: steep blue mountains with snow on top, a fjord with red boathouses, birch hills
  meadow:{
    sky(g){g.fillStyle=rgrad(g,64,46,60,['rgba(255,252,220,.95)','rgba(255,246,200,.35)','rgba(255,246,200,0)']);g.fillRect(0,0,140,120);
      ell(g,64,46,12,12);g.fillStyle='#fffbea';g.fill()},
    layers:[
      {span:130,f:0.1,m:3,y0:0,y1:100,piece:(g,x,id)=>cloud(g,x+60,26+h1(id)*34,0.75+h1(id+3)*0.5)},
      {span:200,f:0.16,m:3,y0:H-178,y1:H-40,piece:(g,x,id)=>{
        const pk=[0,1,2,3].map(j=>[x+j*55+h1(id*5+j)*22,H-118-h1(id*7+j)*52]);
        g.beginPath();g.moveTo(x-40,H-40);for(const [px,py] of pk){g.lineTo(px-18,py+30+h1(px)*8);g.lineTo(px,py)}g.lineTo(x+240,H-70);g.lineTo(x+240,H-40);g.closePath();
        g.fillStyle=grad(g,0,H-170,0,H-40,['#6a88aa','#3e5a7a']);g.fill();
        for(const [px,py] of pk){if(py>H-135)continue;poly(g,[[px-9,py+14],[px-4,py+10],[px-1,py+15],[px,py],[px+3,py+12],[px+7,py+9],[px+10,py+15],[px,py]]);
          poly(g,[[px,py],[px+10,py+16],[px+5,py+11],[px+1,py+16],[px-3,py+11],[px-9,py+16]]);g.fillStyle='#f4fbff';g.fill()}}},
      {span:260,f:0.3,m:2,y0:H-104,y1:H,piece:(g,x,id)=>{
        g.fillStyle=grad(g,0,H-84,0,H,['#4e86b4','#2e5e8a']);g.fillRect(x-2,H-84,264,84);
        g.fillStyle='rgba(255,255,255,.35)';for(let j=0;j<9;j++)g.fillRect(x+h1(id*9+j)*240,H-78+j*7,8+h1(j)*14,0.6);
        g.beginPath();g.moveTo(x-2,H-84);for(let xx=0;xx<=264;xx+=22)g.quadraticCurveTo(x+xx+11,H-92-h1(id+xx)*4,x+xx+22,H-84);g.lineTo(x+264,H-80);g.lineTo(x-2,H-80);g.closePath();
        g.fillStyle='#3e7a3e';g.fill();
        for(const [hx,s2] of [[30,1],[44,0.8],[150,1.1],[200,0.9]])redHouse(g,x+hx+h1(id+hx)*12,H-82,s2);
        // a little boat
        const bx=x+100+h1(id)*40;poly(g,[[bx,H-70],[bx+14,H-70],[bx+11,H-67],[bx+3,H-67]]);g.fillStyle='#f4efe2';g.fill();
        g.fillStyle='#a8322a';g.fillRect(bx+6,H-76,0.8,6)}},
      {span:180,f:0.6,m:2,y0:H-96,y1:H,piece:(g,x,id)=>{const cx=x+60,cy=H-26,rx=66,ry=46;ell(g,cx,cy,rx,ry);g.fillStyle=grad(g,0,cy-ry,0,cy,['#6cc456','#3f9640']);g.fill();
        for(const d of [-38,-8,26]){const tx=cx+d+h1(id+d)*8;birch(g,tx,hillTop(cx,cy,rx,ry,tx)+2,0.9+h1(id*3+d)*0.3)}
        for(let j=0;j<5;j++){const fx=cx-45+j*22;ell(g,fx,hillTop(cx,cy,rx,ry,fx)+5+h1(id+j)*8,1.1,1.1);g.fillStyle=j%2?'#ffffff':'#ffd84a';g.fill()}}}]},
  // Troll Caves: cold granite with teal troll-crystals
  cave:{
    layers:[
      {span:90,f:0.25,m:4,y0:0,y1:H,piece:(g,x,id)=>{g.beginPath();g.moveTo(x,0);g.quadraticCurveTo(x+20+h1(id)*20,H*0.5,x+6,H);g.lineTo(x+40,H);g.quadraticCurveTo(x+50,H*0.5,x+34+h1(id+1)*20,0);g.closePath();
        g.fillStyle='rgba(30,38,56,.8)';g.fill()}},
      {span:56,f:0.35,m:6,y0:20,y1:90,piece:(g,x,id)=>{poly(g,[[x,24],[x+12+h1(id+2)*4,24+26+h1(id)*34],[x+28,24]]);g.fillStyle=grad(g,x,0,x+28,0,['#1e2636','#3c4860','#1a2030']);g.fill()}},
      {span:110,f:0.5,m:3,y0:H-62,y1:H-24,piece:(g,x)=>{const cx=x+50,by=H-30;
        for(const [dx,hg,a] of [[-6,16,-0.35],[0,24,0],[6,13,0.4],[10,8,0.6]]){g.save();g.translate(cx+dx,by);g.rotate(a);
          poly(g,[[-2.6,0],[-2.6,-hg*0.75],[0,-hg],[2.6,-hg*0.75],[2.6,0]]);g.fillStyle=grad(g,-2.6,0,2.6,0,['#2fb0a0','#9ffcf0','#4ad0c0']);g.fill();
          g.strokeStyle='rgba(20,60,80,.6)';g.lineWidth=0.5;g.stroke();g.restore()}}}]},
  // Midnight Sun Cliffs: the sun hangs low over the sea all night; flat-topped cliffs and heather
  dusk:{
    sky(g){g.fillStyle=grad(g,0,0,0,150,['#5868a8','#b08ab8','#ffb888','#ffe0a0']);g.fillRect(0,0,W,150);
      g.fillStyle=rgrad(g,210,140,110,['rgba(255,236,170,.75)','rgba(255,200,140,.25)','rgba(255,190,130,0)']);g.fillRect(90,30,240,120);
      g.save();g.beginPath();g.rect(0,0,W,150);g.clip();ell(g,210,140,22,22);g.fillStyle=grad(g,0,118,0,150,['#fffbe0','#ffe08a','#ffb060']);g.fill();g.restore();
      g.fillStyle=grad(g,0,150,0,H,['#7884b4','#3a4678','#262e58']);g.fillRect(0,150,W,H-150);
      for(let i=0;i<26;i++){const y=152+i*3.4,w=26-i*0.7+((i*7)%5);g.fillStyle=`rgba(255,226,150,${0.75-i*0.022})`;g.fillRect(210-w/2+((i*13)%7-3),y,w,0.9)}
      g.fillStyle='rgba(255,255,255,.5)';g.fillRect(0,150,W,0.6)},
    layers:[
      {span:170,f:0.1,m:2,y0:30,y1:110,piece:(g,x,id)=>{g.fillStyle='rgba(255,214,190,.5)';ell(g,x+60,46+h1(id)*40,40,3);g.fill();ell(g,x+92,54+h1(id)*40,24,2.2);g.fill()}},
      {span:200,f:0.3,m:2,y0:H-150,y1:H,piece:(g,x,id)=>{for(const [x0,w,hg] of [[x+6,84,96+h1(id)*36],[x+120,58,66+h1(id+1)*30]]){
        poly(g,[[x0,H],[x0+4,H-hg+8],[x0+10,H-hg],[x0+w-4,H-hg-2],[x0+w,H-hg+10],[x0+w+4,H]]);g.fillStyle=grad(g,0,H-hg,0,H,['#58628e','#343c66']);g.fill();
        g.strokeStyle='rgba(30,30,60,.35)';g.lineWidth=0.6;for(let c=1;c<4;c++){g.beginPath();g.moveTo(x0+c*w/4,H-hg+4);g.lineTo(x0+c*w/4+3,H);g.stroke()}
        g.fillStyle='rgba(255,210,150,.7)';g.fillRect(x0+10,H-hg-1.2,w-14,1.2)}}},
      {span:150,f:0.55,m:3,y0:H-94,y1:H,piece:(g,x,id)=>{g.fillStyle=grad(g,0,H-84,0,H,['#3a3050','#1c1628']);
        const a=H-62-h1(id)*20,b=H-46;
        poly(g,[[x,H],[x+8,a],[x+50,a-2],[x+60,H]]);g.fill();poly(g,[[x+80,H],[x+88,b],[x+120,b-2],[x+126,H]]);g.fill();
        g.fillStyle='#9c5aa2';for(const [x0,x1,y] of [[x+8,x+50,a],[x+88,x+120,b]])for(let xx=x0;xx<x1;xx+=4){ell(g,xx+2,y-0.4,2.4,1.3);g.fill()}}}],
    // the gulls fly between the far and the near cliffs
    liveFirst:2},
  // Northern Lights Forest: dark spruce under the aurora (the aurora and stars are drawn live)
  night:{
    sky(g){ell(g,262,40,10,10);g.fillStyle=rgrad(g,258,36,12,['#fffff0','#dcd8c0']);g.fill()},
    layers:[
      {span:48,f:0.35,m:8,y0:H-140,y1:H-24,piece:(g,x,id)=>pine(g,x+24,H-30,60+h1(id)*40,'#123248')},
      {span:320,f:0,m:1,y0:H-90,y1:H-30,piece:(g,x)=>{g.fillStyle=grad(g,0,H-90,0,H-30,['rgba(60,200,150,0)','rgba(60,200,150,.18)']);g.fillRect(x,H-90,320,60)}},
      {span:64,f:0.6,m:6,y0:H-110,y1:H-20,piece:(g,x,id)=>pine(g,x+30,H-28,48+h1(id)*30,'#0a1e2a')}]},
  // Jotunheimen: the giants' mountains, with a stave church on a snowy hill
  snow:{
    layers:[
      {span:150,f:0.2,m:3,y0:H-180,y1:H-24,piece:(g,x,id)=>{const px=x+75,top=H-150-h1(id)*20,b=H-30,sy=top+(b-top)*0.28,sl=(px-x)*0.28;
        poly(g,[[x,b],[px,top],[x+150,b]]);g.fillStyle='#9ab2d4';g.fill();
        poly(g,[[px,top],[x+150,b],[px+10,b]]);g.fillStyle='#7a94bc';g.fill();
        poly(g,[[px-sl,sy],[px,top],[px+sl,sy],[px+sl*0.5,sy-4],[px+sl*0.1,sy+3],[px-sl*0.35,sy-3]]);g.fillStyle='#f4fbff';g.fill();
        poly(g,[[px,top],[px+sl,sy],[px+sl*0.5,sy-4],[px+sl*0.1,sy+3],[px+2,sy]]);g.fillStyle='#d4e4f6';g.fill()}},
      {span:110,f:0.45,m:3,y0:H-140,y1:H,piece:(g,x,id)=>{const cx=x+55,cy=H-30,rx=62,ry=42+h1(id)*14;ell(g,cx,cy,rx,ry);g.fillStyle=grad(g,0,cy-ry,0,cy,['#f4faff','#c4d6ee']);g.fill();
        if(id===1)stave(g,cx,hillTop(cx,cy,rx,ry,cx)+3,1.1);
        else redHouse(g,cx-6,hillTop(cx,cy,rx,ry,cx)+3,1.1,'#f4fbff');
        pine(g,x+30,hillTop(cx,cy,rx,ry,x+30)+3,30,'#2e5a5a',true);pine(g,x+82,hillTop(cx,cy,rx,ry,x+82)+3,24,'#2e5a5a',true)}}]}
};
// calls fn for each on-screen copy of a repeating piece, with the same variation id the cached strip gave it
function copies(span,f,m,fn){const o=camX*f,n0=Math.floor(o/span);for(let i=-1;i*span-o%span<W+span;i++)fn(i*span-o%span,(((n0+i)%m)+m)%m)}
const bgCache={};
function bgFor(name){
  const key=(STYLE?STYLE.name:'')+name+'@'+S;if(bgCache[key])return bgCache[key];
  const th=THEMES[name],def=BG[name],out={};
  const mk=(w,h,y0,f)=>{const c=mkCanvas(Math.ceil(w*S),Math.ceil(h*S)),g=c.getContext('2d');g.scale(S,S);g.translate(0,-y0);g.lineJoin='round';f(g);return tint(c,STYLE&&STYLE.bgTint)};
  out.sky=mk(W,H,0,g=>{g.fillStyle=grad(g,0,0,0,H,th.sky);g.fillRect(0,0,W,H);def.sky&&def.sky(g)});
  out.layers=def.layers.map(l=>{const P=l.span*l.m;
    return {l,P,c:mk(P,l.y1-l.y0,l.y0,g=>{for(let i=-2;i<=l.m+1;i++)l.piece(g,i*l.span,((i%l.m)+l.m)%l.m)})}});
  return bgCache[key]=out;
}

/* ---------- pieces drawn at their own origin for export ---------- */
// the frost crystal power-up: a slowly turning six-armed snowflake of ice
function drawCrystalF(g,rot,alt){
  g.save();g.translate(0,-8);
  g.fillStyle=rgrad(g,0,0,8,['rgba(180,230,255,.7)','rgba(180,230,255,0)']);g.fillRect(-8,-8,16,16);
  g.rotate(rot);
  for(let i=0;i<6;i++){g.save();g.rotate(i*TAU/6);
    poly(g,[[-0.9,0],[0,-6.6],[0.9,0]]);fs(g,grad(g,0,0,0,-6.6,[alt?'#7ec8f4':'#b8e4ff','#ffffff']),'#2a5a8a',0.35);
    for(const y of [-2.6,-4.4]){g.beginPath();g.moveTo(0,y);g.lineTo(-1.6,y-1.4);g.moveTo(0,y);g.lineTo(1.6,y-1.4);g.strokeStyle='#ffffff';g.lineWidth=0.5;g.stroke()}
    g.restore()}
  ell(g,0,0,1.9,1.9);fs(g,'#ffffff','#2a5a8a',0.35);
  g.restore();
}
// the goal pole, foot at (0,0), ten tiles tall
function drawPole(g){
  g.fillStyle=grad(g,-1.2,0,1.2,0,['#8a8aa0','#ffffff','#b8b8cc','#5a5a70']);g.fillRect(-1.2,-10*T,2.4,10*T);
  ell(g,0,-10*T-3,3.2,3.2);fs(g,rgrad(g,-1,-10*T-4,4.5,['#fffbe0','#ffd040','#b07a10']),OUT,0.5);
}
// the Norwegian flag hanging from the pole at (0,0), waving with phase k; banner is its red
function drawPennant(g,k,banner){
  const wv=n=>Math.sin(k+n)*1.2;
  const shape=()=>{g.beginPath();g.moveTo(-1.2,0);g.quadraticCurveTo(-10,wv(0),-20,wv(1)*0.8);g.lineTo(-20,13+wv(1)*0.8);g.quadraticCurveTo(-10,14+wv(2),-1.2,13.6);g.closePath()};
  shape();fs(g,banner);
  g.save();shape();g.clip();
  // the Nordic cross, nearer the hoist: white, with a navy cross inside
  const y=6.8+wv(0.5)*0.6;
  g.fillStyle='#ffffff';g.fillRect(-9.6,-4,4.4,22);g.fillRect(-22,y-2.2,22,4.4);
  g.fillStyle='#00205b';g.fillRect(-8.5,-4,2.2,22);g.fillRect(-22,y-1.1,22,2.2);
  g.fillStyle=grad(g,-20,0,0,0,['rgba(0,0,0,.18)','rgba(255,255,255,.12)','rgba(0,0,0,.1)']);g.fillRect(-22,-4,22,22);
  g.restore();
  shape();g.strokeStyle=OUT;g.lineWidth=0.5;g.stroke();
}
// Dag's hytte: a red board-and-batten cabin with white trim and a turf roof; its left edge and
// the ground at (0,0). The chimney smoke is drawn live by the game.
function drawHut(g,th){
  const hx=0,hy=0;
  rrect(g,hx+44,hy-72,8,18,1);fs(g,grad(g,hx+44,0,hx+52,0,[th.sLight,th.stone,th.sDark]));
  rrect(g,hx+4,hy-44,56,44,1);fs(g,grad(g,0,hy-44,0,hy,[shade(th.hut,0.1),th.hut,shade(th.hut,-0.18)]));
  g.strokeStyle='rgba(40,10,6,.35)';g.lineWidth=0.5;for(let x=hx+8;x<hx+60;x+=4){g.beginPath();g.moveTo(x,hy-44);g.lineTo(x,hy-6);g.stroke()}
  for(let x=hx+5;x<hx+59;x+=7){rrect(g,x,hy-6,6.4,6,1.6);fs(g,grad(g,0,hy-6,0,hy,[th.sLight,th.stone]),th.sDark,0.4)}
  g.fillStyle='#f4efe2';g.fillRect(hx+4,hy-44,2,38);g.fillRect(hx+58,hy-44,2,38);
  // turf roof: dark boards under a thick layer of grass (or snow), with tufts and flowers
  const turf=th.roof;
  // the gable end under the roof, then a thick roof of turf over the boards
  poly(g,[[hx+4,hy-44],[hx+32,hy-64],[hx+60,hy-44]]);fs(g,shade(th.hut,-0.12));
  g.beginPath();g.moveTo(hx-8,hy-38);g.lineTo(hx+32,hy-72);g.lineTo(hx+72,hy-38);g.lineTo(hx+66,hy-38);g.lineTo(hx+32,hy-64);g.lineTo(hx-2,hy-38);g.closePath();
  fs(g,grad(g,0,hy-72,0,hy-38,[shade(turf,0.25),turf,shade(turf,-0.25)]));
  g.fillStyle='#3a2418';poly(g,[[hx-8,hy-38],[hx-2,hy-38],[hx-1,hy-36.6],[hx-8,hy-36.6]]);g.fill();poly(g,[[hx+66,hy-38],[hx+72,hy-38],[hx+72,hy-36.6],[hx+65,hy-36.6]]);g.fill();
  g.fillStyle=shade(turf,0.3);for(let i=0;i<14;i++){const t=i/13,x=hx-8+t*80,y=hy-38-(1-Math.abs(t-0.5)*2)*34-1;
    poly(g,[[x-1.4,y+1],[x-0.4,y-2.4],[x+0.4,y+0.6],[x+1.2,y-1.8],[x+1.6,y+1]]);g.fill()}
  if(!th.snowcap)for(const [x,c] of [[12,'#ffe45a'],[24,'#ffffff'],[44,'#ffe45a'],[56,'#ffffff']]){const t=(x+8)/80,y=hy-38-(1-Math.abs(t-0.5)*2)*34-1.6;ell(g,hx+x,y,0.9,0.9);g.fillStyle=c;g.fill()}
  // white barge boards
  g.beginPath();g.moveTo(hx-2,hy-38);g.lineTo(hx+32,hy-64);g.lineTo(hx+66,hy-38);g.strokeStyle='#f4efe2';g.lineWidth=1.4;g.stroke();
  g.beginPath();g.moveTo(hx+24,hy);g.lineTo(hx+24,hy-24);g.lineTo(hx+40,hy-24);g.lineTo(hx+40,hy);g.closePath();fs(g,grad(g,0,hy-24,0,hy,['#1d2f63','#111c40']));
  g.strokeStyle='#f4efe2';g.lineWidth=1;g.strokeRect(hx+24,hy-24,16,24);
  ell(g,hx+37,hy-12,0.9,0.9);g.fillStyle='#ffd040';g.fill();
  for(const wx of [hx+10,hx+45]){g.fillStyle=rgrad(g,wx+4.5,hy-29.5,14,['rgba(255,220,120,.4)','rgba(255,220,120,0)']);g.fillRect(wx-10,hy-44,29,29);
    rrect(g,wx,hy-34,9,9,0.5);fs(g,rgrad(g,wx+4.5,hy-29.5,7,['#fff6c0','#ffc050']));
    g.beginPath();g.moveTo(wx+4.5,hy-34);g.lineTo(wx+4.5,hy-25);g.moveTo(wx,hy-29.5);g.lineTo(wx+9,hy-29.5);g.strokeStyle='#f4efe2';g.lineWidth=0.8;g.stroke();
    g.strokeRect(wx-0.4,hy-34.4,9.8,9.8)}
}
function drawDebris(g,th){rrect(g,-3,-2.5,6,5,1);fs(g,grad(g,0,-2.5,0,2.5,[th.brickLight,th.brick]),th.mortar,0.5)}
// a soft round glow centred on (0,0); the game tints its strength with alpha
function drawGlow(g,r,rgb){g.fillStyle=rgrad(g,0,0,r,[`rgba(${rgb},1)`,`rgba(${rgb},.45)`,`rgba(${rgb},0)`]);g.fillRect(-r,-r,2*r,2*r)}
