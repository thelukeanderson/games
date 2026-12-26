// The giants of the outer realms, what they throw, Dag's outfits and Bestefar's cabin.
'use strict';

/* ---------- the Deep Fjord: the Kraken ---------- */
// pose: 'swim', 'drink' (mouth wide open) or 'full' (swollen, lying on the bottom)
function drawKraken(g,k,pose){
  const full=pose==='full',drink=pose==='drink';
  const arm=(x,len,far,i)=>{const s=Math.sin(k*0.22+i*1.3)*(full?1:4);
    g.beginPath();g.moveTo(x-3,-13);g.bezierCurveTo(x-5+s*0.4,-6,x*1.35-3+s,-4,x*1.5+s,-13+len);
    g.bezierCurveTo(x*1.5+s+3,-9+len,x*1.3+4+s*0.5,-5,x+3.4,-13);g.closePath();
    fs(g,grad(g,0,-14,0,0,far?['#6a2240','#43142c']:['#c24a64','#7c2444']),OUT,0.5);
    if(!far){g.fillStyle='#f6b8b0';for(let j=1;j<4;j++){ell(g,x*(1+j*0.13)+s*j*0.2,-13+len*j/4.6,0.9,0.8);g.fill()}}};
  [[-13,9],[-4,11],[6,11],[14,9]].forEach(([x,l],i)=>arm(x,l,true,i));
  // the great soft head
  const w=full?23:18,h=full?15:19,top=full?-31:-38;
  g.beginPath();g.moveTo(-w,-13);g.bezierCurveTo(-w-5,top+6,-w*0.6,top,0,top);g.bezierCurveTo(w*0.6,top,w+5,top+6,w,-13);
  g.quadraticCurveTo(0,-7,-w,-13);g.closePath();fs(g,rgrad(g,-5,top+9,34,['#f07a80','#b83e5c','#6c1e40']),OUT,0.7);
  g.fillStyle='rgba(255,210,200,.35)';for(const [x,y,r] of [[-9,top+8,2.4],[-3,top+5,1.6],[8,top+7,2],[-13,top+14,1.5]]){ell(g,x,y,r,r*0.7);g.fill()}
  if(full){g.fillStyle='rgba(120,200,255,.28)';ell(g,0,-18,16,7);g.fill()}
  [[-9,11],[1,12],[10,11]].forEach(([x,l],i)=>arm(x,l,false,i+4));
  // eyes and mouth
  const ey=full?-20:-21;
  eyeAngry(g,4,ey,3.4,'#ffe45a',full,k*0.2);eyeAngry(g,13,ey+0.4,3,'#ffe45a',full,k*0.2);
  if(!full){g.strokeStyle='#5a1634';g.lineWidth=1.6;g.beginPath();g.moveTo(0,ey-5.4);g.lineTo(7.4,ey-3);g.moveTo(16.6,ey-4.8);g.lineTo(10.6,ey-3);g.stroke()}
  if(drink){ell(g,9,-12.6,6,4.4+Math.sin(k*0.5)*0.6);fs(g,'#2a0a1c',OUT,0.6);g.strokeStyle='rgba(150,220,255,.8)';g.lineWidth=0.7;
    for(let i=0;i<3;i++){const a=((k*0.06+i/3)%1);g.beginPath();g.arc(9,-12.6,5+(1-a)*9,-0.6,0.7);g.stroke()}}
  else{g.beginPath();g.arc(9,full?-12:-13.4,2.8,full?Math.PI*1.1:0.1,full?Math.PI*1.9:Math.PI-0.1);g.strokeStyle=OUT;g.lineWidth=0.8;g.stroke()}
  if(full){g.save();g.translate(2,-36);dazeStars(g,k*0.12,11);g.restore()}
}
// one arm of it, straight up out of the sand, 80 tall; sways with k
function drawTentacle(g,k){
  const L=[],R=[];for(let i=0;i<=16;i++){const t=i/16,w=6.4*(1-t*0.72),x=Math.sin(k+t*4)*2.6*t;L.push([x-w,-80*t]);R.unshift([x+w,-80*t])}
  poly(g,[...L,[Math.sin(k+4)*2.6,-83],...R]);fs(g,grad(g,-6,0,6,0,['#7c2444','#d2566c','#8a2a4c']),OUT,0.6);
  for(let i=1;i<9;i++){const t=i/10,x=Math.sin(k+t*4)*2.6*t;ell(g,x+1.4,-80*t,2.1*(1-t*0.6),1.7*(1-t*0.5));fs(g,'#ffd0c4',OUT,0.3)}
}
function drawInk(g){ell(g,0,-5,5,4.8);fs(g,rgrad(g,-1.6,-7,7,['#6a5a9a','#2c2050','#140c28']),OUT,0.5);ell(g,-1.8,-7,1.3,0.8,-0.5);g.fillStyle='rgba(255,255,255,.6)';g.fill()}

/* ---------- the Storm Isles: the Draug, a drowned sailor in half a boat ---------- */
function drawDraug(g,k,pose){
  const dazed=pose==='dazed',call=pose==='call',bob=dazed?0:Math.sin(k*0.2)*0.8;
  g.save();g.translate(0,bob);if(dazed)g.rotate(-0.1);
  if(!dazed){g.fillStyle=rgrad(g,0,-17,20,['rgba(120,255,220,.34)','rgba(120,255,220,0)']);g.fillRect(-28,-42,56,44)}
  // the sailor: oilskins, seaweed and two cold lights for eyes
  const sleeve=(x,a,far)=>{g.save();g.translate(x,-23);g.rotate(a);rrect(g,-2.4,-1,4.8,11,2.2);fs(g,far?'#7a6a1c':'#c0a42c',OUT,0.5);ell(g,0,11,2.4,2.2);fs(g,'#9ac8b4',OUT,0.4);g.restore()};
  sleeve(-6,call?2.75:0.7,true);
  g.beginPath();g.moveTo(-8,-8);g.lineTo(-7,-25);g.quadraticCurveTo(0,-29,7,-25);g.lineTo(9,-8);g.closePath();fs(g,grad(g,-8,0,9,0,['#8a7620','#e0c440','#a08a24']),OUT,0.6);
  ell(g,1,-31,6,5.6);fs(g,rgrad(g,-1,-33,8,['#d0f0e0','#8abcaa','#4e7e72']),OUT,0.5);
  g.beginPath();g.moveTo(-4.6,-30);g.quadraticCurveTo(-5,-21,0,-19);g.quadraticCurveTo(3,-21,4,-20);g.quadraticCurveTo(8,-25,6.4,-30);g.quadraticCurveTo(2,-27,-4.6,-30);g.closePath();fs(g,grad(g,0,-30,0,-19,['#4a8a54','#23523a']),OUT,0.45);
  g.beginPath();g.moveTo(-9.6,-32.4);g.quadraticCurveTo(-5,-33.6,-5,-35);g.bezierCurveTo(-4,-40.6,6,-40.6,6.6,-35);g.quadraticCurveTo(7,-33.6,10,-33);g.quadraticCurveTo(1,-31,-9.6,-32.4);g.closePath();fs(g,grad(g,0,-40,0,-32,['#ecd250','#9a8020']),OUT,0.5);
  if(dazed){for(const x of [0.4,4.4]){g.strokeStyle=OUT;g.lineWidth=0.6;g.beginPath();g.moveTo(x-1,-31.6);g.lineTo(x+1,-29.8);g.moveTo(x+1,-31.6);g.lineTo(x-1,-29.8);g.stroke()}}
  else for(const x of [0.4,4.4]){g.fillStyle=rgrad(g,x,-30.8,3,['rgba(160,255,230,.9)','rgba(160,255,230,0)']);g.fillRect(x-3,-34,6,6);ell(g,x,-30.8,1.1,1.2);fs(g,'#f0fffa',OUT,0.3)}
  sleeve(6.4,call?-2.75:-0.6,false);
  // half a boat: broken off behind him
  g.beginPath();g.moveTo(-18,-13);g.lineTo(-13,-10.5);g.lineTo(-16,-7.6);g.lineTo(-10.4,-5);g.lineTo(-12.6,-1.6);g.quadraticCurveTo(2,2,12,-2);g.quadraticCurveTo(19,-7,22,-17);g.quadraticCurveTo(6,-10.6,-18,-13);g.closePath();
  fs(g,grad(g,0,-16,0,1,['#8a6a4c','#5a4230','#33241c']),OUT,0.7);
  g.strokeStyle='rgba(30,18,12,.7)';g.lineWidth=0.5;for(const y of [-8.6,-5]){g.beginPath();g.moveTo(-13,y);g.quadraticCurveTo(6,y+2.6,17,y-3);g.stroke()}
  g.strokeStyle='#4a9a5c';g.lineWidth=1.1;for(const [x,l] of [[-6,6],[3,8],[12,5]]){g.beginPath();g.moveTo(x,-11);g.quadraticCurveTo(x+2*Math.sin(k*0.2+x),-11+l*0.6,x,-11+l);g.stroke()}
  g.restore();
  if(dazed){g.save();g.translate(1,-45);dazeStars(g,k*0.12,9);g.restore()}
}
function drawAnchor(g){
  g.strokeStyle=OUT;g.lineCap='round';
  const shape=()=>{g.beginPath();g.moveTo(0,-11);g.lineTo(0,-1.6);g.moveTo(-3.6,-8.4);g.lineTo(3.6,-8.4);g.moveTo(-5.4,-5);g.quadraticCurveTo(-4.4,-1,0,-1);g.quadraticCurveTo(4.4,-1,5.4,-5);g.stroke();g.beginPath();g.arc(0,-12.4,1.6,0,TAU);g.stroke()};
  g.lineWidth=3;shape();g.strokeStyle='#9aa6b8';g.lineWidth=1.7;shape()}

/* ---------- Moon Mountain: Hati, the wolf who chases the moon ---------- */
// pose: 'run', 'crouch', 'leap', 'howl' or 'pant'
function drawWolf(g,k,pose){
  const st=pose==='run'?Math.sin(k*0.3):0,low=pose==='crouch'?5:pose==='pant'?3:0,leap=pose==='leap';
  g.fillStyle=rgrad(g,0,-17,20,['rgba(190,210,255,.30)','rgba(190,210,255,0)']);g.fillRect(-32,-46,64,48);
  const leg=(x,a,far)=>{g.save();g.translate(x,-12+low);g.rotate(a);const l=12-low;rrect(g,-1.9,-2,3.8,l+1,1.8);fs(g,far?'#4c5478':'#8a94bc',OUT,0.45);
    rrect(g,-1.9,l-2.6,5,2.6,1.2);fs(g,far?'#5c6488':'#dfe6fa',OUT,0.4);g.restore()};
  const A=leap?[1.05,-1.05]:[st*0.6,-st*0.6];
  leg(-11,A[0]+(leap?0:0.1),true);leg(11,A[1]-(leap?0:0.1),true);
  g.save();g.translate(0,low);
  // tail
  const tw=Math.sin(k*0.25)*2;
  g.beginPath();g.moveTo(-15,-19);g.quadraticCurveTo(-24,-24+tw,-28,-17+tw);g.quadraticCurveTo(-24,-14+tw,-15,-13);g.closePath();fs(g,grad(g,-28,0,-14,0,['#f0f4ff','#7680a8']),OUT,0.5);
  // body, with a ruff
  g.beginPath();g.moveTo(-17,-16);g.bezierCurveTo(-17,-25,-6,-24,4,-25);g.bezierCurveTo(14,-27,18,-20,16,-12);g.bezierCurveTo(8,-7,-12,-8,-17,-16);g.closePath();fs(g,rgrad(g,-2,-24,26,['#c4cef0','#7e88b2','#454c72']),OUT,0.6);
  g.beginPath();g.moveTo(6,-25);g.lineTo(9,-9);g.lineTo(12,-11.6);g.lineTo(14.6,-8);g.lineTo(17,-11.6);g.quadraticCurveTo(21,-20,15,-27);g.closePath();fs(g,grad(g,0,-26,0,-8,['#f4f7ff','#aab4da']),OUT,0.5);
  // a moon on its side
  g.save();g.beginPath();g.arc(-3,-17,3.4,0.6,5.2);g.quadraticCurveTo(-2.6,-17,-0.3,-15);g.closePath();g.fillStyle='rgba(250,250,220,.9)';g.fill();g.restore();
  g.save();g.translate(15,-25);g.rotate(pose==='howl'?-0.95:pose==='pant'?0.35:leap?-0.1:0.05);
  for(const x of [-3.2,1.4]){poly(g,[[x-2.2,-4],[x-0.6,-11],[x+2.6,-4.4]]);fs(g,'#6a749c',OUT,0.45)}
  g.beginPath();g.moveTo(-6,0);g.bezierCurveTo(-6,-7,3,-8,6,-4);g.lineTo(13,-1.4);g.quadraticCurveTo(14.4,0.6,12.4,2);g.lineTo(5,3.6);g.quadraticCurveTo(-3,6,-6,0);g.closePath();fs(g,grad(g,0,-7,0,5,['#b4bee4','#7680aa']),OUT,0.55);
  if(pose==='howl'||pose==='pant'||leap){poly(g,[[5,3],[12,3],[10,6.6],[5,6]]);fs(g,'#4a1830',OUT,0.4);
    if(pose==='pant'){g.beginPath();g.moveTo(8,4.4);g.quadraticCurveTo(11.6,6,10.6,10+Math.sin(k*0.5));g.quadraticCurveTo(7.6,10.6,7.4,5);g.closePath();fs(g,'#ff8aa0',OUT,0.35)}}
  for(const x of [7,9.4]){poly(g,[[x,2.6],[x+1.5,2.4],[x+0.8,4.6]]);g.fillStyle='#fff';g.fill()}
  ell(g,13,-0.6,1.3,1.1);fs(g,'#241830',OUT,0.3);
  eyeAngry(g,4,-2.6,1.7,'#bff0ff',pose==='pant',k*0.2);
  if(pose!=='pant'){g.strokeStyle=OUT;g.lineWidth=0.8;g.beginPath();g.moveTo(1.4,-5.2);g.lineTo(6.2,-3.8);g.stroke()}
  g.restore();g.restore();
  leg(-8,-A[0]*0.8-(leap?-0.2:0),false);leg(14,-A[1]*0.8,false);
  if(pose==='pant'){g.save();g.translate(17,-37);dazeStars(g,k*0.12,8);g.restore()}
}
function drawMoonrock(g){ell(g,0,-6,6,5.8);fs(g,rgrad(g,-2,-8.4,8,['#ffffff','#ccd2ea','#858cb4']),OUT,0.5);
  g.fillStyle='rgba(90,98,140,.55)';for(const [x,y,r] of [[-1.8,-4,1.5],[2.4,-7,1.2],[1.8,-3,0.8]]){ell(g,x,y,r,r*0.85);g.fill()}}

/* ---------- the Troll Workshop: the Iron Troll ---------- */
// pose: 'walk', 'throw' (an arm up) or 'flat' (squashed by a press)
function drawIron(g,k,pose){
  const flat=pose==='flat',sw=pose==='walk'?Math.sin(k):0;
  g.save();if(flat)g.scale(1.22,0.62);
  const plate=(x,y,w,h,r,c)=>{rrect(g,x,y,w,h,r);fs(g,grad(g,x,y,x+w,y+h,c||['#c2ccd8','#7c8898','#48525f']),OUT,0.6)};
  const rivets=(ps)=>{g.fillStyle='#e8eef4';for(const [x,y] of ps){ell(g,x,y,0.7,0.7);g.fill()}};
  // smoke from the stack, legs on pistons
  if(!flat)for(let i=0;i<3;i++){const t=(k*0.12+i/3)%1;ell(g,-9-t*4,-43-t*8,1.6+t*2,1.4+t*1.8);g.fillStyle=`rgba(220,220,230,${0.55*(1-t)})`;g.fill()}
  plate(-11.4,-45,5,12,1,['#8a5a3a','#6a4028','#3e2416']);plate(-12.6,-46,7.4,2.6,1,['#c88a52','#8a5a36','#54341e']);
  for(const [x,s,far] of [[7,-sw,1],[-7,sw,0]]){const l=Math.max(0,s)*3;rrect(g,x-1.8,-14,3.6,11-l,1);fs(g,'#e0b050',OUT,0.4);plate(x-5,-5-l,11,5,1.6,far?['#8a94a2','#5c6674','#3a424e']:undefined)}
  const arm=(x,a,far)=>{g.save();g.translate(x,-30);g.rotate(a);rrect(g,-2,0,4,9,1.6);fs(g,'#e0b050',OUT,0.4);plate(-3.6,7,7.2,10,2.4,far?['#8a94a2','#5c6674','#3a424e']:undefined);
    for(const d of [-2.2,2.2]){rrect(g,d-1.4,15.6,2.8,4.4,1);fs(g,'#59636f',OUT,0.4)}g.restore()};
  arm(-15,0.2+sw*0.35,1);
  plate(-15,-35,30,24,5);
  // the furnace in its belly
  const f=0.65+0.25*Math.sin(k*1.7);
  rrect(g,-7.4,-25,14.8,10.6,2);fs(g,'#1e1410',OUT,0.6);g.fillStyle=flat?'rgba(140,70,40,.5)':`rgba(255,${130+Math.round(50*f)},50,${f})`;rrect(g,-6.4,-24,12.8,8.6,1.4);g.fill();
  g.strokeStyle='#59636f';g.lineWidth=1.1;for(const x of [-3.4,0,3.4]){g.beginPath();g.moveTo(x,-25);g.lineTo(x,-14.4);g.stroke()}
  rivets([[-12.6,-32.6],[12.6,-32.6],[-12.6,-13.6],[12.6,-13.6],[-12.6,-23],[12.6,-23]]);
  // a head like a kettle, with the trolls' nose on it
  plate(-5,-46,19,13.4,5);rivets([[-2.6,-43.6],[11.6,-43.6]]);
  g.fillStyle='#1e1410';rrect(g,-1.6,-42.4,14,4.6,2);g.fill();
  for(const x of [2,8.6]){if(flat){g.strokeStyle='#ffd27a';g.lineWidth=0.6;g.beginPath();g.moveTo(x-1.4,-41.4);g.lineTo(x+1.4,-39);g.moveTo(x+1.4,-41.4);g.lineTo(x-1.4,-39);g.stroke()}
    else{g.fillStyle=rgrad(g,x,-40.2,3.4,['rgba(255,190,70,.95)','rgba(255,120,40,0)']);g.fillRect(x-3.4,-43.6,6.8,6.8);ell(g,x,-40.2,1.4,1.4);g.fillStyle='#fff4c0';g.fill()}}
  ell(g,13.4,-36.8,3.6,3);fs(g,'#b87a48',OUT,0.5);
  g.strokeStyle=OUT;g.lineWidth=0.6;g.beginPath();g.moveTo(1,-35.2);g.lineTo(9,-35.2);g.stroke();
  arm(14,pose==='throw'?-2.7:-0.2-sw*0.35,0);
  g.restore();
  if(flat){g.save();g.translate(4,-35);dazeStars(g,k*0.12,11);g.restore()}
}
function drawGear(g,rot){g.save();g.translate(0,-6);g.rotate(rot);
  const p=[];for(let i=0;i<32;i++){const a=i*TAU/32,r=i%4<2?6.2:4.5;p.push([Math.cos(a)*r,Math.sin(a)*r])}
  poly(g,p);fs(g,rgrad(g,-2,-2,8,['#ffe0a0','#d09a44','#7a521c']),OUT,0.5);ell(g,0,0,1.9,1.9);fs(g,'#3a2a1c',OUT,0.4);g.restore()}

/* ---------- what mittens buy: outfits for Dag, the same in every look ---------- */
const DAG_SKIN={skin:'#f6c9a0',beard:'#f2cd6a',beardD:'#c8963a'};
const OUTFITS={
  forest:{...DAG_SKIN,wool:'#3f7a3a',woolD:'#23502a',yoke:'#e8dfa8',hat:'#e8dfa8',hatD:'#2f6a34',pants:'#5c4630',sock:'#c8b888',boot:'#33200f'},
  fisher:{...DAG_SKIN,wool:'#f0b41e',woolD:'#b87c0a',yoke:'#fff2b8',hat:'#fff2b8',hatD:'#e09a10',pants:'#d89a14',sock:'#f4efe2',boot:'#23425e'},
  selbu:{...DAG_SKIN,wool:'#22222a',woolD:'#0e0e14',yoke:'#ffffff',hat:'#ffffff',hatD:'#2c2c36',pants:'#d8dade',sock:'#22222a',boot:'#16161c'},
  aurora:{...DAG_SKIN,wool:'#5a2e9a',woolD:'#341a64',yoke:'#6affc0',hat:'#6affc0',hatD:'#7a3ac8',pants:'#2a2a5a',sock:'#8affd4',boot:'#1c1438'},
  royal:{...DAG_SKIN,wool:'#a01c34',woolD:'#640c20',yoke:'#ffd860',hat:'#ffffff',hatD:'#b01e3a',pants:'#f0ead8',sock:'#ffd860',boot:'#2a1418'},
  golden:{skin:'#f6c9a0',beard:'#fff4d0',beardD:'#d8c080',wool:'#ffcf3a',woolD:'#c88a10',yoke:'#fffbe0',hat:'#fffbe0',hatD:'#f0ac18',pants:'#b87a14',sock:'#fff0b0',boot:'#7a4a0c'}};

function giantSprites(sprite,range){
  const spin=TAU/0.12/8;
  const KB=[-34,-52,34,3];
  sprite('kraken_swim',KB,range(8,i=>g=>drawKraken(g,i*(TAU/0.22)/8,'swim')));
  sprite('kraken_drink',KB,range(6,i=>g=>drawKraken(g,i*(TAU/0.22)/6,'drink')));
  sprite('kraken_full',KB,range(8,i=>g=>drawKraken(g,i*spin,'full')));
  sprite('tentacle',[-12,-86,12,2],range(8,i=>g=>drawTentacle(g,i*TAU/8)));
  sprite('ink',[-7,-12,7,2],[g=>drawInk(g)]);
  const DB=[-30,-56,30,4];
  sprite('draug_fly',DB,range(6,i=>g=>drawDraug(g,i*(TAU/0.2)/6,'fly')));
  sprite('draug_call',DB,range(6,i=>g=>drawDraug(g,i*(TAU/0.2)/6,'call')));
  sprite('draug_dazed',DB,range(8,i=>g=>drawDraug(g,i*spin,'dazed')));
  sprite('anchor',[-8,-16,8,2],[g=>drawAnchor(g)]);
  const WB=[-34,-50,36,4];
  sprite('wolf_run',WB,range(6,i=>g=>drawWolf(g,i*(TAU/0.3)/6,'run')));
  sprite('wolf_leap',WB,[g=>drawWolf(g,0,'crouch'),g=>drawWolf(g,0,'leap')]);
  sprite('wolf_howl',WB,range(6,i=>g=>drawWolf(g,i*(TAU/0.25)/6,'howl')));
  sprite('wolf_pant',WB,range(8,i=>g=>drawWolf(g,i*spin,'pant')));
  sprite('moonrock',[-8,-14,8,2],[g=>drawMoonrock(g)]);
  const IB=[-30,-58,30,3];
  sprite('iron_walk',IB,range(8,i=>g=>drawIron(g,i*TAU/8,'walk')));
  sprite('iron_throw',IB,[g=>drawIron(g,0,'throw')]);
  sprite('iron_flat',IB,range(8,i=>g=>drawIron(g,i*spin,'flat')));
  sprite('gear',[-8,-14,8,2],range(8,i=>g=>drawGear(g,i*TAU/64)));
  for(const [look,pal] of Object.entries(OUTFITS))
    for(const [name,sc,box] of [['hero_small',0.92,[-10,-19,10,2]],['hero_big',1.4,[-14,-28,14,2]],['hero_card',1.8,[-18,-36,18,2]]])
      heroSprites(sprite,look+'_'+name,pal,sc,box,name==='hero_big');
  // Dagny, in the same poses; her snowball clothes are her own as well
  for(const [name,pal,sc,box] of [['hero_small',DAGNY,0.92,[-10,-19,10,2]],['hero_big',DAGNY,1.4,[-14,-28,14,2]],['hero_frost',DAGNY_FROST,1.4,[-14,-28,14,2]],['hero_card',DAGNY,1.8,[-18,-36,18,2]]])
    heroSprites(sprite,'dagny_'+name,pal,sc,box,name==='hero_big'||name==='hero_frost');
  sprite('cabin',[-17,-33,17,1],[g=>{g.translate(-13.5,0);g.scale(0.42,0.42);drawHut(g,THEMES_NORWAY.meadow)}]);
}
