// New art for the campaign version: collectibles, mechanics, bosses and the world map.
'use strict';
// one of Dag's lost knitted mittens, the hidden collectible (three per level), centred on (0,0)
function drawMitten(g,t){
  g.save();g.rotate(Math.sin(t)*0.18);
  g.beginPath();g.moveTo(-3.6,4.6);g.lineTo(-3.8,-1.6);g.bezierCurveTo(-4,-6.4,3.4,-6.8,3.6,-1.8);g.lineTo(3.4,4.6);g.closePath();
  fs(g,grad(g,0,-6,0,5,['#ff6a5a','#d8323c','#9a1828']));
  g.beginPath();g.moveTo(-3.7,0.4);g.bezierCurveTo(-7,-0.4,-7.2,-4,-5,-4.2);g.bezierCurveTo(-4,-4.2,-3.8,-2.6,-3.8,-1.6);fs(g,'#e8443c');
  rrect(g,-4.2,3,8,2.8,0.8);fs(g,'#f4efe2');
  g.fillStyle='#f4efe2';for(const [x,y] of [[-1.6,-2.4],[1.6,-2.4],[0,-0.4],[-1.6,1.4],[1.6,1.4]]){poly(g,[[x,y-0.9],[x+0.8,y],[x,y+0.9],[x-0.8,y]]);g.fill()}
  ell(g,-1.8,-4.2,1.4,0.7,-0.4);g.fillStyle='rgba(255,255,255,.45)';g.fill();
  g.restore();
}
// little stars circling a dazed head, centred on (0,0)
function dazeStars(g,t,r=8){for(let i=0;i<3;i++){const a=t+i*TAU/3,x=Math.cos(a)*r,y=Math.sin(a)*r*0.35;
  g.save();g.translate(x,y);g.rotate(t*2);poly(g,range5().map(([px,py])=>[px*2.2,py*2.2]));fs(g,'#ffe45a',OUT,0.35);g.restore()}}
function range5(){const p=[];for(let i=0;i<10;i++){const a=-Math.PI/2+i*Math.PI/5,r=i%2?0.45:1;p.push([Math.cos(a)*r,Math.sin(a)*r])}return p}
function eyeAngry(g,x,y,r,col='#ffe45a',dazed=false,t=0){
  ell(g,x,y,r,r*1.1);fs(g,col,OUT,0.4);
  if(dazed){g.beginPath();for(let a=0;a<4*Math.PI;a+=0.3){const rr=a/(4*Math.PI)*r*0.85;g.lineTo(x+Math.cos(a+t)*rr,y+Math.sin(a+t)*rr)}g.strokeStyle=OUT;g.lineWidth=0.4;g.stroke()}
  else{ell(g,x+r*0.3,y,r*0.45,r*0.6);g.fillStyle=OUT;g.fill();ell(g,x+r*0.45,y-r*0.3,r*0.18,r*0.2);g.fillStyle='#fff';g.fill()}
}

/* ---------- World 1: the Great Moose ---------- */
// mood: 0 walking, 1 charging (red-eyed), 2 dazed
// the Great Moose, facing right with its feet at (0,0). mood: 0 walking, 1 head down charging, 2 dazed
function drawMoose(g,k,mood){
  const st=Math.sin(k*0.3)*(mood===1?0.5:0.3);
  const leg=(x,a,far)=>{g.save();g.translate(x,-20);g.rotate(a);
    rrect(g,-1.8,0,3.6,12,1.6);fs(g,far?'#3a2414':'#5a3a22',OUT,0.4);
    rrect(g,-1.4,11,2.8,8,1.2);fs(g,far?'#5a4a3a':'#8a7a66',OUT,0.4);
    rrect(g,-1.8,18.4,3.8,1.8,0.6);fs(g,'#1e140c');g.restore()};
  leg(-12,st,true);leg(12,-st,true);
  // body with the shoulder hump
  g.beginPath();g.moveTo(-18,-22);g.bezierCurveTo(-20,-32,-10,-36,2,-35);g.bezierCurveTo(10,-40,18,-36,19,-28);g.bezierCurveTo(20,-20,14,-17,0,-17);g.bezierCurveTo(-12,-17,-17,-18,-18,-22);g.closePath();
  fs(g,rgrad(g,2,-34,26,['#8a5e3a','#5e3c22','#3a2414']),OUT,0.6);
  poly(g,[[-19,-28],[-22,-24],[-18,-23]]);fs(g,'#3a2414',OUT,0.4);
  leg(-9,-st,false);leg(15,st,false);
  // head: lowered for a charge
  g.save();g.translate(17,-30);g.rotate(mood===1?0.75:0.15);
  rrect(g,-2,-5,8,10,3);fs(g,'#5e3c22',OUT,0.5);
  g.beginPath();g.moveTo(3,-5);g.bezierCurveTo(10,-6,15,-2,15,3);g.bezierCurveTo(15,7,11,8,7,7);g.lineTo(3,5);g.closePath();fs(g,grad(g,0,-6,0,8,['#7a5232','#4a2e1a']),OUT,0.5);
  ell(g,13,4.4,1.1,0.8);g.fillStyle='#1e140c';g.fill();
  g.beginPath();g.moveTo(5,6);g.quadraticCurveTo(5.6,12,3.4,13);g.quadraticCurveTo(2.4,10,3,6);fs(g,'#4a2e1a',OUT,0.4);
  eyeAngry(g,7.6,-1.6,1.3,mood===1?'#ff4a3a':'#fff0c0',mood===2,k*0.2);
  // palmate antlers
  for(const far of [1,0]){g.save();g.translate(far?1:3,-5);g.scale(far?0.85:1,1);
    g.beginPath();g.moveTo(0,0);g.quadraticCurveTo(-3,-3,-8,-4);g.lineTo(-10,-8);g.lineTo(-8,-6.6);g.lineTo(-7,-10);g.lineTo(-5.6,-6.4);g.lineTo(-4,-9.6);g.lineTo(-3,-5.6);
    g.lineTo(-1,-8.4);g.lineTo(-0.4,-4.6);g.lineTo(1.6,-7);g.lineTo(1.4,-3);g.lineTo(3,-1.6);g.closePath();
    fs(g,far?'#b8a684':grad(g,0,-10,0,0,['#f4ead0','#d0bc94']),OUT,0.45);g.restore()}
  g.restore();
  if(mood===1){g.fillStyle='rgba(255,255,255,.7)';for(let i=0;i<3;i++){ell(g,-22-i*4,-4-((k*0.5+i)%3)*2,2+i*0.6,1.8+i*0.5);g.fill()}}
  if(mood===2){g.save();g.translate(22,-44);dazeStars(g,k*0.12,9);g.restore()}
}

/* ---------- World 2: Glimmer Mole, a miner mole with a crystal lamp ---------- */
// pose: 0 idle, 1 throwing; rise 0..1 is how far out of the ground it is
function drawMole(g,k,pose,dazed){
  const bob=Math.sin(k*0.15)*0.6;
  g.save();g.translate(0,bob);
  // body
  ell(g,0,-12,13,12);fs(g,rgrad(g,-4,-18,18,['#9a7a6a','#6a4a3e','#3e2a24']),OUT,0.6);
  ell(g,2,-8,8,7);fs(g,'#c8a890');
  // claws
  const arm=(x,up,far)=>{g.save();g.translate(x,-10);g.rotate(up?-2.2:0.5);
    rrect(g,-2.2,0,4.4,8,2);fs(g,far?'#5a3e34':'#7a5a4a');
    for(const dx of [-1.6,0,1.6]){poly(g,[[dx-0.8,7.4],[dx,11],[dx+0.8,7.4]]);fs(g,'#f4eee0',OUT,0.3)}g.restore()};
  arm(-10,false,true);arm(10,pose===1,false);
  // face
  ell(g,8,-14,4,3.2);fs(g,'#c8a890',OUT,0.4);
  ell(g,11.8,-14.4,2,1.7);fs(g,'#ff8aa8',OUT,0.4);
  for(const s of [-1,1]){g.beginPath();g.moveTo(10,-13+s*0.6);g.lineTo(15,-13+s*2.2);g.strokeStyle='#3e2a24';g.lineWidth=0.3;g.stroke()}
  if(dazed){g.save();g.translate(4,-20);dazeStars(g,k*0.12,8);g.restore();g.strokeStyle=OUT;g.lineWidth=0.5;
    for(const x of [4,7.4]){g.beginPath();g.moveTo(x-1,-18);g.lineTo(x+1,-16);g.moveTo(x+1,-18);g.lineTo(x-1,-16);g.stroke()}}
  else for(const x of [4.2,7.4]){ell(g,x,-17,0.9,0.6);g.fillStyle=OUT;g.fill()}
  // miner's helmet with a glowing crystal
  g.beginPath();g.moveTo(-9,-20);g.bezierCurveTo(-9,-30,9,-30,9,-20);g.closePath();fs(g,grad(g,0,-28,0,-20,['#ffd860','#c08a10']),OUT,0.5);
  rrect(g,-10.5,-21,21,2.4,1);fs(g,'#a8700c',OUT,0.4);
  const glow=0.55+Math.sin(k*0.2)*0.2;
  g.fillStyle=rgrad(g,4,-26,10,[`rgba(94,240,208,${glow})`,'rgba(94,240,208,0)']);g.fillRect(-6,-36,20,20);
  poly(g,[[2,-24],[4,-30],[6,-24],[4,-22]]);fs(g,grad(g,2,-30,6,-22,['#e0fff8','#5ef0d0','#2a9a8a']),OUT,0.4);
  g.restore();
}
function drawMound(g,k){
  const b=Math.sin(k)*0.8;
  g.beginPath();g.moveTo(-14,0);g.quadraticCurveTo(-8,-7-b,0,-8+b);g.quadraticCurveTo(8,-7-b,14,0);g.closePath();
  fs(g,grad(g,0,-8,0,0,['#8a9ad8','#4a5aa0','#262e60']),OUT,0.5);
  g.fillStyle='#262e60';for(const [x,y] of [[-6,-3],[3,-5],[7,-2]]){ell(g,x,y+b*0.3,1.2,0.9);g.fill()}
  g.fillStyle='rgba(200,210,255,.8)';for(let i=0;i<3;i++){const a=k+i*2.1;ell(g,Math.cos(a)*9,-4-Math.abs(Math.sin(a))*6,0.9,0.9);g.fill()}
}
function drawShard(g,rot){g.save();g.rotate(rot);poly(g,[[-1.6,0],[0,-4.4],[1.6,0],[0,4.4]]);fs(g,grad(g,-2,-4,2,4,['#e0fff8','#5ef0d0','#2a8a9a']),OUT,0.4);g.restore()}

/* ---------- World 3: the Sea Eagle ---------- */
// pose: 0..3 flapping, 4 swooping (wings swept back), 5 landed
function drawEagle(g,k,pose,dazed){
  g.save();g.translate(0,-14);
  const wingUp=pose<4?Math.sin(pose*TAU/4):0;
  const wing=(far)=>{g.save();g.translate(-2,-4);
    if(pose===4)g.rotate(far?2.6:2.8);else if(pose===5)g.rotate(far?2.2:2.4);else g.rotate(-0.4-wingUp*0.9+(far?-0.2:0));
    g.beginPath();g.moveTo(0,0);g.quadraticCurveTo(8,-10,18,-8);g.lineTo(15,-5);g.lineTo(17,-3);g.lineTo(13,-1);g.lineTo(14,1.5);g.quadraticCurveTo(6,2,0,3);g.closePath();
    fs(g,grad(g,0,-8,0,3,far?['#5a3e26','#2e1e12']:['#8a6440','#4a321e']),OUT,0.5);g.restore()};
  wing(true);
  // tail
  poly(g,[[-10,1],[-19,3],[-19,8],[-9,5]]);fs(g,'#f8f6ee',OUT,0.5);
  // body
  ell(g,0,0,11,7.5,pose===4?0.35:0);fs(g,rgrad(g,-2,-4,13,['#a88058','#6a4a2c','#3a2614']),OUT,0.6);
  ell(g,3,3,6,3.5,pose===4?0.35:0);fs(g,'#8a6a48');
  wing(false);
  // head
  ell(g,10,-5,5.5,5);fs(g,'#fbf8ec',OUT,0.5);
  g.beginPath();g.moveTo(14,-7);g.quadraticCurveTo(20,-7,20,-3);g.quadraticCurveTo(18.6,-3.6,17.6,-2.6);g.lineTo(14.6,-2);g.closePath();fs(g,'#ffc830',OUT,0.4);
  g.beginPath();g.moveTo(8.6,-8.6);g.lineTo(13.4,-7.4);g.strokeStyle=OUT;g.lineWidth=0.7;g.stroke();
  eyeAngry(g,12,-6,1.3,'#ffe45a',dazed,k*0.2);
  // talons
  if(pose===5||pose===4){for(const x of [-2,3]){g.beginPath();g.moveTo(x,6);g.lineTo(x,13);g.strokeStyle='#ffc040';g.lineWidth=1.2;g.stroke();
    for(const a of [-0.6,0,0.6]){g.beginPath();g.moveTo(x,13);g.lineTo(x+Math.sin(a)*2.4+1,13+Math.cos(a)*1.2);g.strokeStyle=OUT;g.lineWidth=0.6;g.stroke()}}}
  g.restore();
  if(dazed){g.save();g.translate(10,-28);dazeStars(g,k*0.12,8);g.restore()}
}
function drawEgg(g,cracked){ell(g,0,-4,3.2,4.2);fs(g,grad(g,0,-8,0,0,['#fff8e8','#e8d0b0']),OUT,0.45);
  g.fillStyle='#b07a60';for(const [x,y] of [[-1,-5],[1.2,-3],[0,-6.6],[-1.4,-2.4]]){ell(g,x,y,0.45,0.4);g.fill()}
  if(cracked){g.beginPath();g.moveTo(-3,-4);g.lineTo(-1.5,-5);g.lineTo(0,-3.6);g.lineTo(1.4,-5);g.lineTo(3,-4);g.strokeStyle=OUT;g.lineWidth=0.4;g.stroke()}}

/* ---------- Worlds 4 and 5: the trolls ---------- */
const TROLL={skin:'#8a7a62',skinD:'#54483a',skinL:'#b4a488',hair:'#3a3024',moss:'#5e9a44',cloth:'#6a4a30',clothD:'#3e2a1a',nose:'#9a8466',tusk:'#f4eedc',eye:'#ffe45a'};
const KING={skin:'#8a96a6',skinD:'#4e5868',skinL:'#c4ccd8',hair:'#f4fbff',moss:'#d8ecff',cloth:'#1d2f63',clothD:'#111c40',nose:'#9aa6b6',tusk:'#ffffff',eye:'#ff6a4a'};
// pose: 'walk' (t = stride), 'raise' (arms up holding something), 'pound' (crouched after landing), 'dazed'
function drawTroll(g,pose,t,k,pal,king){
  g.lineJoin=g.lineCap='round';
  const sw=pose==='walk'?Math.sin(t):0,crouch=pose==='pound'?5:0,bob=pose==='walk'?-Math.abs(Math.cos(t))*1.2:0;
  const leg=(x,a,far)=>{g.save();g.translate(x,-14+bob+crouch);g.rotate(a);
    rrect(g,-4,-1,8,13-crouch*0.6,3);fs(g,far?pal.skinD:pal.skin,OUT,0.6);
    ell(g,1.5,11.6-crouch*0.6,6,2.6);fs(g,far?pal.skinD:pal.skin,OUT,0.6);g.restore()};
  leg(5,-sw*0.4,1);
  // big belly body
  g.save();g.translate(0,bob+crouch);
  ell(g,0,-28,17,17);fs(g,rgrad(g,-4,-36,24,[pal.skinL,pal.skin,pal.skinD]),OUT,0.7);
  // loincloth / fur
  g.beginPath();g.moveTo(-16,-20);g.quadraticCurveTo(0,-14,16,-20);g.lineTo(15,-12);g.lineTo(9,-9);g.lineTo(4,-12);g.lineTo(-2,-8);g.lineTo(-8,-12);g.lineTo(-14,-10);g.closePath();
  fs(g,grad(g,0,-20,0,-8,[pal.cloth,pal.clothD]),OUT,0.6);
  if(king){g.beginPath();g.moveTo(-17,-40);g.quadraticCurveTo(-22,-20,-18,-6);g.lineTo(-12,-8);g.quadraticCurveTo(-15,-24,-11,-40);g.closePath();fs(g,grad(g,0,-40,0,-6,['#9a5ac8','#5a2a8a']),OUT,0.6);
    g.fillStyle='#fff';for(let y=-38;y<-8;y+=5){ell(g,-16.6+(y+38)*0.05,y,1.6,1.3);g.fill()}}
  g.restore();
  leg(-5,sw*0.4,0);
  // arms
  const arm=(x,a,far)=>{g.save();g.translate(x,-36+bob+crouch);g.rotate(a);
    rrect(g,-3.6,-1,7.2,20,3.5);fs(g,far?pal.skinD:pal.skin,OUT,0.6);
    ell(g,0,19,5,4.4);fs(g,far?pal.skinD:pal.skinL,OUT,0.6);g.restore()};
  const up=pose==='raise';
  arm(-14,up?2.7:0.25+sw*0.4,1);
  // head
  g.save();g.translate(4,-46+bob+crouch*1.2);
  ell(g,0,0,12,11);fs(g,rgrad(g,-3,-5,15,[pal.skinL,pal.skin,pal.skinD]),OUT,0.6);
  // hair and moss
  g.beginPath();g.moveTo(-12,-1);g.bezierCurveTo(-14,-14,8,-17,12,-6);g.quadraticCurveTo(4,-9,-2,-7);g.quadraticCurveTo(-8,-6,-12,-1);g.closePath();fs(g,pal.hair,OUT,0.5);
  g.fillStyle=pal.moss;for(const [x,y,r] of [[-6,-9,2.2],[1,-11,2.6],[7,-9,2]]){ell(g,x,y,r,r*0.7);g.fill()}
  // brow, eyes, nose, mouth, tusks
  g.beginPath();g.moveTo(-1,-4);g.lineTo(9,-3);g.strokeStyle=pal.skinD;g.lineWidth=2;g.stroke();
  if(pose==='dazed')eyeAngry(g,5.6,-0.6,2,pal.eye,true,k*0.2);else{eyeAngry(g,5.6,-0.6,2,pal.eye);eyeAngry(g,0.6,-0.4,1.7,pal.eye)}
  ell(g,11,3,4.6,3.6);fs(g,pal.nose,OUT,0.5);ell(g,12,2,1.4,1);g.fillStyle='rgba(255,255,255,.35)';g.fill();
  g.beginPath();g.moveTo(1,7);g.quadraticCurveTo(6,9.5,11,7.6);g.strokeStyle=OUT;g.lineWidth=0.8;g.stroke();
  for(const x of [3,9]){poly(g,[[x-1.1,7.6],[x,4.6],[x+1.1,7.6]]);fs(g,pal.tusk,OUT,0.35)}
  if(king){ // icy beard and a crown
    g.beginPath();g.moveTo(-6,5);g.quadraticCurveTo(0,20,6,14);g.quadraticCurveTo(10,18,12,9);g.quadraticCurveTo(4,12,-6,5);g.closePath();fs(g,grad(g,0,5,0,20,['#ffffff','#c8e4ff']),OUT,0.5);
    poly(g,[[-9,-12],[-8,-20],[-4,-15],[0,-22],[4,-15],[8,-20],[9,-12]]);fs(g,grad(g,0,-22,0,-12,['#fff6b0','#ffcc2a','#c07a10']),OUT,0.5);
    for(const [x,c] of [[-4,'#ff4a6a'],[0,'#5ef0d0'],[4,'#ff4a6a']]){ell(g,x,-14.4,1.1,1.1);fs(g,c,OUT,0.3)}}
  g.restore();
  arm(14,up?-2.7:-0.25-sw*0.4,0);
  if(pose==='dazed'){g.save();g.translate(4,-62);dazeStars(g,k*0.12,11);g.restore()}
}
function drawLog(g,rot){g.save();g.translate(0,-6);g.rotate(rot);
  rrect(g,-12,-5.6,24,11.2,5.6);fs(g,grad(g,0,-6,0,6,['#a87848','#7a4a2a','#4a2a14']),OUT,0.6);
  g.strokeStyle='rgba(40,20,8,.55)';g.lineWidth=0.5;for(const y of [-2.4,0.6,3.2]){g.beginPath();g.moveTo(-8,y);g.lineTo(6,y+0.4);g.stroke()}
  ell(g,10,0,2.6,5.4);fs(g,'#e8c890',OUT,0.5);g.beginPath();for(let a=0;a<3*Math.PI;a+=0.3){const r=a/(3*Math.PI)*2.2;g.lineTo(10+Math.cos(a)*r*0.5,Math.sin(a)*r)}g.strokeStyle='#a87848';g.lineWidth=0.35;g.stroke();
  g.fillStyle='#6ab04a';ell(g,-4,-5.2,2.6,1.2);g.fill();
  g.restore()}
function drawWave(g,k,col){const h=6+Math.sin(k)*1.5;
  g.beginPath();g.moveTo(-8,0);g.quadraticCurveTo(-4,-h,0,-h*1.15);g.quadraticCurveTo(4,-h,8,0);g.closePath();
  fs(g,grad(g,0,-h,0,0,['rgba(255,255,255,.95)',col]),OUT,0.45)}
function drawSnowball(g,rot){g.save();g.translate(0,-5);g.rotate(rot);ell(g,0,0,5,5);fs(g,rgrad(g,-1.5,-1.5,6,['#ffffff','#e0f0ff','#9ab8d8']),OUT,0.5);
  g.fillStyle='#b8d0e8';for(const [x,y] of [[-1.6,1.4],[1.8,-0.8],[0.4,2.6]]){ell(g,x,y,0.8,0.6);g.fill()}g.restore()}
function drawIcicle(g,cave){
  poly(g,[[-4,0],[4,0],[0.6,14],[-0.6,14]]);
  fs(g,cave?grad(g,-4,0,4,0,['#3e2e6a','#8a74d0','#3e2e6a']):grad(g,-4,0,4,0,['#9fd0f0','#ffffff','#7ab4e0']),OUT,0.45);
  poly(g,[[-1.4,1],[0,1],[-0.2,10]]);g.fillStyle='rgba(255,255,255,.55)';g.fill()}
function drawPlatform(g,th){
  rrect(g,0,0,48,8,2.5);fs(g,grad(g,0,0,0,8,[th.sLight,th.stone,th.sDark]),OUT,0.6);
  g.fillStyle='rgba(255,255,255,.4)';g.fillRect(2,1,44,0.8);
  g.fillStyle=th.sDark;for(const x of [8,24,40]){ell(g,x,4,1.1,1.1);g.fill()}}


/* ---------- classic platformer extras: star, extra life, springboard, salmon ---------- */
// the Selbu star (selburose): the eight-pointed rose from Norwegian knitting, in gold. It
// pulses with phase k. Its feet (bottom) are at (0,0).
function drawSelbuStar(g,k){
  g.save();g.translate(0,-7.5);
  const glow=0.5+0.5*Math.sin(k);
  g.fillStyle=rgrad(g,0,0,9,[`rgba(255,240,150,${0.55+0.3*glow})`,'rgba(255,220,90,0)']);g.fillRect(-9,-9,18,18);
  // eight diamond petals around the centre
  for(let i=0;i<8;i++){g.save();g.rotate(i*TAU/8);
    poly(g,[[0,-0.8],[-1.9,-3.6],[0,-7.2],[1.9,-3.6]]);fs(g,grad(g,0,-7,0,0,['#fff6c0','#ffd040','#d08a10']),'#6a3a08',0.45);
    g.restore()}
  // the knitted centre: a small square on its point with a dot
  poly(g,[[0,-2.2],[2.2,0],[0,2.2],[-2.2,0]]);fs(g,'#c8202e','#6a3a08',0.4);
  ell(g,0,0,0.8,0.8);g.fillStyle='#ffffff';g.fill();
  // a twinkle that moves round the tips
  const a=k*0.5;g.fillStyle=`rgba(255,255,255,${0.5+0.5*glow})`;ell(g,Math.sin(a)*5,-Math.cos(a)*5,0.9,0.9);g.fill();
  g.restore();
}
// an extra life: Dag's own red-and-white bobble hat, feet at (0,0)
function drawLifeHat(g){
  // the brim: a knitted white band with a red stripe
  rrect(g,-6.6,-4.6,13.2,4.4,1.6);fs(g,grad(g,0,-4.6,0,-0.2,['#ffffff','#dcd4c4']));
  g.fillStyle='#c8202e';g.fillRect(-6.2,-2.9,12.4,1);
  // the crown, falling over to one side
  g.beginPath();g.moveTo(-6,-4.4);g.bezierCurveTo(-6,-11,1,-13.6,6.4,-10.4);g.lineTo(5.6,-8.2);g.bezierCurveTo(4,-6.8,6,-5,6,-4.4);g.closePath();
  fs(g,grad(g,-6,-12,6,-4,['#e8414a','#c8202e','#8e1420']));
  // knitted ribs
  g.strokeStyle='rgba(90,10,20,.35)';g.lineWidth=0.45;for(const x of [-3,0,3]){g.beginPath();g.moveTo(x,-4.6);g.quadraticCurveTo(x+1,-8,x+2.6,-10.4);g.stroke()}
  // the bobble
  ell(g,6.8,-10.6,2.5,2.5);fs(g,rgrad(g,6,-11.4,3,['#ffffff','#e6e0d4']),OUT,0.45);
}
// a springboard: a wooden plank on a red coil, squashed by s (0 open .. 1 flat); feet at (0,0)
function drawSpring(g,s){
  const top=-14+s*7;
  rrect(g,-7,-3,14,3,1);fs(g,grad(g,0,-3,0,0,['#8a8c88','#4e504c']));
  const n=4,h=(top+2.4)-(-3);
  for(let i=0;i<n;i++){const y0=-3+h*(i/n),y1=-3+h*((i+1)/n);
    g.beginPath();g.moveTo(-5,y0);g.quadraticCurveTo(0,y0+(y1-y0)*0.5-1.2,5,y1);g.strokeStyle=OUT;g.lineWidth=2.2;g.stroke();
    g.strokeStyle=i%2?'#ffffff':'#c8202e';g.lineWidth=1.3;g.stroke()}
  rrect(g,-7.4,top,14.8,3,1);fs(g,grad(g,0,top,0,top+3,['#e0b070','#a06a30']));
  g.strokeStyle='rgba(80,40,10,.4)';g.lineWidth=0.4;g.beginPath();g.moveTo(-6,top+1.4);g.lineTo(6,top+1.4);g.stroke();
}
// a leaping salmon, nose up (up=true) or nose down, tail flicked by phase k; centred on (0,0)
function drawSalmon(g,k,up){
  g.save();g.rotate(up?-0.9:0.9);
  const flick=Math.sin(k)*1.6;
  // tail
  poly(g,[[-6,0],[-10.4,-3.2+flick],[-9.2,0],[-10.4,3.2+flick]]);fs(g,'#8e9aa8');
  // body: silver back, pink belly
  g.beginPath();g.moveTo(7.4,0);g.bezierCurveTo(5,-4.2,-3,-4.4,-6.6,0);g.bezierCurveTo(-3,4,5,4,7.4,0);g.closePath();
  fs(g,grad(g,0,-4,0,4,['#6e8296','#c8d4de','#f4a8a0','#e87e78']));
  // spots and a fin
  g.fillStyle='rgba(40,50,70,.55)';for(const [x,y] of [[-2,-2],[0.6,-2.6],[2.8,-1.8],[-0.8,-1.2]]){ell(g,x,y,0.45,0.45);g.fill()}
  poly(g,[[-1,-3.4],[1.4,-5.6],[2.4,-3.2]]);fs(g,'#8e9aa8',OUT,0.4);
  // eye and mouth
  ell(g,4.8,-0.9,0.9,0.9);g.fillStyle='#ffffff';g.fill();ell(g,5,-0.9,0.45,0.45);g.fillStyle='#1c1030';g.fill();
  g.beginPath();g.moveTo(7.2,0.4);g.lineTo(5.8,0.9);g.strokeStyle=OUT;g.lineWidth=0.4;g.stroke();
  g.restore();
}

// a lion's mane jellyfish (brennmanet): a pulsing orange-pink bell trailing stinging
// tentacles; pulse phase k; centred on (0,0)
function drawJelly(g,k){
  const p=Math.sin(k),w=6+p*0.8,h=4.6-p*0.6;
  g.strokeStyle='rgba(230,110,90,.8)';g.lineWidth=0.5;
  for(let i=0;i<6;i++){const x=-4+i*1.6;g.beginPath();g.moveTo(x,0.6);
    g.bezierCurveTo(x+Math.sin(k+i)*1.4,3.4,x-Math.sin(k+i)*1.4,5.6,x+Math.sin(k*0.7+i),8.4);g.stroke()}
  g.beginPath();g.moveTo(-w,1);g.bezierCurveTo(-w,-h*1.5,w,-h*1.5,w,1);g.quadraticCurveTo(0,-0.2,-w,1);g.closePath();
  fs(g,grad(g,0,-h,0,1,['rgba(255,190,160,.95)','rgba(240,110,80,.9)']),'#7a2a1c',0.45);
  g.fillStyle='rgba(255,255,255,.5)';ell(g,-2,-h*0.6,1.6,0.8,-0.4);g.fill();
  g.fillStyle='rgba(160,40,30,.55)';for(const x of [-3,0,3]){ell(g,x,-0.6,0.9,0.6);g.fill()}
}


/* ---------- the second batch of classics ---------- */
// an arctic fox (fjellrev) in its white winter coat, facing right, feet at (0,0); k turns its head
function drawFox(g,k){
  const look=Math.sin(k)*0.8;
  // bushy tail curled behind
  g.beginPath();g.moveTo(-5,-4);g.bezierCurveTo(-11,-3,-11,-10,-7,-11);g.bezierCurveTo(-8,-8,-6,-6,-3,-6);g.closePath();
  fs(g,grad(g,-10,-11,-4,-4,['#ffffff','#dfe6f0']),OUT,0.45);
  // body
  ell(g,0,-5.2,6.2,4.4);fs(g,grad(g,0,-9,0,-1,['#ffffff','#e4eaf2','#c4ccd8']),OUT,0.5);
  // legs
  for(const x of [-3.4,2.6]){rrect(g,x,-2.4,2,2.4,0.8);fs(g,'#e8eef4',OUT,0.35)}
  // head
  g.save();g.translate(4.6+look*0.4,-9);
  ell(g,0,0,4,3.4);fs(g,grad(g,0,-3,0,3,['#ffffff','#e0e6ee']),OUT,0.5);
  // short round ears
  for(const x of [-2.2,1.2]){poly(g,[[x-1.2,-2.2],[x,-5.2],[x+1.3,-2.2]]);fs(g,'#ffffff',OUT,0.4);
    poly(g,[[x-0.6,-2.4],[x,-4.2],[x+0.6,-2.4]]);g.fillStyle='#ffc0c8';g.fill()}
  // snout, nose and eyes
  ell(g,3.4,0.8,2,1.4);fs(g,'#ffffff',OUT,0.4);ell(g,5.2,0.4,0.8,0.7);g.fillStyle='#1c1030';g.fill();
  ell(g,0.8+look*0.3,-0.6,0.75,0.95);g.fillStyle='#1c1030';g.fill();ell(g,1+look*0.3,-0.9,0.3,0.3);g.fillStyle='#fff';g.fill();
  g.restore();
}
// the den: a dark hole in the ground with a rim of dug-up earth; its middle at (0,0)
function drawDen(g){
  ell(g,0,0.6,8.6,2.6);g.fillStyle='rgba(90,60,30,.85)';g.fill();
  ell(g,0,0.4,6.6,1.8);g.fillStyle='#1c1010';g.fill();
  for(const [x,y,r] of [[-7.6,-0.4,1.6],[-5,-1.2,1.2],[5.4,-1.1,1.3],[7.8,-0.3,1.5]]){ell(g,x,y,r,r*0.7);fs(g,'#8a5a30',OUT,0.3)}
}
// little white wings for a winged lemming, flapping with phase k; drawn behind the lemming, feet at (0,0)
function drawWings(g,k){
  const up=Math.sin(k);
  for(const side of [-1,1]){g.save();g.translate(-1+side*0.6,-9);g.rotate(-0.4-up*0.6*(side<0?1:0.8));g.scale(side<0?1:0.85,1);
    g.beginPath();g.moveTo(0,0);g.bezierCurveTo(-3,-7,-9,-7,-10,-3);g.quadraticCurveTo(-7,-3.4,-6.6,-1.4);g.quadraticCurveTo(-4,-2.2,-3.6,0.2);g.closePath();
    fs(g,grad(g,-9,-7,0,0,['#ffffff','#dde4f0']),OUT,0.45);g.restore()}
}
// a tørrfisk cannon: an iron barrel on a stone block, open both ways; a whole tile, feet at (0,0)
function drawCannon(g){
  rrect(g,-8,-8,16,8,1);fs(g,grad(g,0,-8,0,0,['#9a9488','#6e685e']),OUT,0.5);
  g.strokeStyle='rgba(0,0,0,.25)';g.lineWidth=0.4;g.beginPath();g.moveTo(-8,-4);g.lineTo(8,-4);g.moveTo(0,-8);g.lineTo(0,-4);g.moveTo(-4,-4);g.lineTo(-4,0);g.moveTo(4,-4);g.lineTo(4,0);g.stroke();
  rrect(g,-8,-15.4,16,7.8,3.4);fs(g,grad(g,0,-15.4,0,-7.6,['#4a4c58','#24262e','#121318']),OUT,0.55);
  for(const x of [-4.6,4.6]){g.fillStyle='#c89a3a';g.fillRect(x-0.7,-15.2,1.4,7.4)}
  for(const x of [-7.6,7.6]){ell(g,x,-11.5,1.2,2.6);g.fillStyle='#050508';g.fill()}
  ell(g,-2,-13.6,3,0.9);g.fillStyle='rgba(255,255,255,.18)';g.fill();
}
// a dried cod (tørrfisk), flat and stiff, nose to the right; centred on (0,0); k wobbles it
function drawFish(g,k){
  g.save();g.rotate(Math.sin(k)*0.06);
  poly(g,[[-6.4,0],[-8.6,-3.4],[-7.6,0],[-8.6,3.4]]);fs(g,'#a8946a',OUT,0.4);
  g.beginPath();g.moveTo(7.6,0.2);g.bezierCurveTo(5,-3.4,-3,-3.2,-6.6,0);g.bezierCurveTo(-3,3,5,3.4,7.6,0.2);g.closePath();
  fs(g,grad(g,0,-3,0,3,['#d8c49a','#b89c68','#8e7448']),OUT,0.45);
  g.strokeStyle='rgba(90,60,30,.5)';g.lineWidth=0.35;for(const x of [-3,-1,1,3]){g.beginPath();g.moveTo(x,-2);g.lineTo(x+0.6,2);g.stroke()}
  ell(g,5.4,-0.7,0.75,0.75);g.fillStyle='#fff';g.fill();ell(g,5.6,-0.7,0.35,0.35);g.fillStyle='#1c1030';g.fill();
  g.beginPath();g.moveTo(7.4,0.6);g.lineTo(6.2,1);g.strokeStyle=OUT;g.lineWidth=0.4;g.stroke();
  g.restore();
}
// a herring gull (måke) gliding to the right, wings by phase k; centred on (0,0)
function drawGull(g,k){
  const f=Math.sin(k);
  // far wing
  g.beginPath();g.moveTo(-1,-1);g.quadraticCurveTo(-4,-5-f*4,-9,-4-f*6);g.quadraticCurveTo(-5,-1-f*2,0,0);g.closePath();fs(g,'#b8c0cc',OUT,0.4);
  // body
  g.beginPath();g.moveTo(-9,0.6);g.quadraticCurveTo(-4,-3.6,4,-2.4);g.quadraticCurveTo(7,-2,7,0);g.quadraticCurveTo(2,3,-9,0.6);g.closePath();
  fs(g,grad(g,0,-3,0,2.6,['#ffffff','#e8ecf2']),OUT,0.45);
  poly(g,[[-9,0.6],[-11.4,-1.2],[-10.8,1.4]]);fs(g,'#2a2a34',OUT,0.3);
  // near wing
  g.beginPath();g.moveTo(-2,-1);g.quadraticCurveTo(0,-6-f*5,-6,-8-f*7);g.lineTo(-9,-7-f*7);g.quadraticCurveTo(-4,-3-f*2,-3,0);g.closePath();
  fs(g,grad(g,-6,-8,0,0,['#2a2a34','#9aa4b2','#c8d0da']),OUT,0.45);
  // head, beak with its red spot, eye
  ell(g,5.4,-2.4,2.4,2.1);fs(g,'#ffffff',OUT,0.4);
  poly(g,[[7.4,-2.6],[10.6,-1.9],[7.4,-1.2]]);fs(g,'#f6c430',OUT,0.35);ell(g,9,-1.6,0.4,0.35);g.fillStyle='#e03030';g.fill();
  ell(g,6,-3,0.5,0.5);g.fillStyle='#1c1030';g.fill();
}
// a sea urchin (kråkebolle): a purple ball of spines, rolling by phase k; feet at (0,0)
function drawUrchin(g,k){
  g.save();g.translate(0,-6.4);g.rotate(k);
  for(let i=0;i<16;i++){const a=i*TAU/16;g.beginPath();g.moveTo(Math.cos(a)*4.4,Math.sin(a)*4.4);
    g.lineTo(Math.cos(a+0.08)*7,Math.sin(a+0.08)*7);g.strokeStyle='#3a1848';g.lineWidth=1.2;g.stroke();
    g.strokeStyle=i%2?'#b070c8':'#8a48a8';g.lineWidth=0.6;g.stroke()}
  ell(g,0,0,4.8,4.8);fs(g,rgrad(g,-1.4,-1.6,6,['#d6a0e8','#8a48a8','#4a2058']),OUT,0.45);
  g.restore();
  ell(g,-1.6,-7.4,0.7,0.85);g.fillStyle='#fff';g.fill();ell(g,1.6,-7.4,0.7,0.85);g.fill();
  ell(g,-1.4,-7.3,0.35,0.45);g.fillStyle='#1c1030';g.fill();ell(g,1.8,-7.3,0.35,0.45);g.fill();
}
// a will-o'-the-wisp (lyktemann): a small flickering flame of cold light; centred on (0,0)
function drawWisp(g,k){
  g.fillStyle=rgrad(g,0,0,5,['rgba(190,255,230,.9)','rgba(90,220,200,.45)','rgba(60,180,200,0)']);g.fillRect(-5,-5,10,10);
  const w=1+Math.sin(k)*0.15;
  g.beginPath();g.moveTo(0,-3.6*w);g.bezierCurveTo(2.4,-1,2.2,2.2,0,2.4);g.bezierCurveTo(-2.2,2.2,-2.4,-1,0,-3.6*w);g.closePath();
  fs(g,grad(g,0,-3.6,0,2.4,['#ffffff','#aaffe8','#40d0c0']),null);
  ell(g,0,0.6,0.9,1.1);g.fillStyle='#ffffff';g.fill();
}
// a falling plank: birch boards lashed together, top-left at (0,0), 48 by 8
function drawPlank(g){
  for(let i=0;i<4;i++){rrect(g,i*12+0.3,0,11.4,8,1.4);fs(g,grad(g,0,0,0,8,['#e8c890','#c09050','#8a6030']),OUT,0.5);
    g.strokeStyle='rgba(90,50,20,.35)';g.lineWidth=0.35;g.beginPath();g.moveTo(i*12+2,3);g.lineTo(i*12+10,3.4);g.stroke()}
  for(const x of [6,42]){g.fillStyle='#6a4a2a';g.fillRect(x-1,0,2,8);g.fillStyle='rgba(255,255,255,.25)';g.fillRect(x-1,0,0.6,8)}
}
// a balance-lift plank: a fish crate's slatted lid with a rope ring, top-left at (0,0), 48 by 8
function drawCratePlank(g){
  rrect(g,0,0,48,8,1.6);fs(g,grad(g,0,0,0,8,['#d0a060','#a07034','#6e4818']),OUT,0.5);
  g.fillStyle='rgba(60,30,10,.4)';for(let x=8;x<48;x+=8)g.fillRect(x-0.3,0.6,0.6,6.8);
  g.fillStyle='rgba(255,255,255,.3)';g.fillRect(1.5,1,45,0.7);
  ell(g,24,-1,2.4,1.6);g.strokeStyle='#e0d0a0';g.lineWidth=0.9;g.stroke();
}
// a pulley wheel; centred on (0,0)
function drawPulley(g){
  ell(g,0,0,4.6,4.6);fs(g,rgrad(g,-1,-1,5,['#c8c4bc','#7a766e','#4a4640']),OUT,0.5);
  ell(g,0,0,1.4,1.4);fs(g,'#2a2620',null);
}
// a piece of rowan vine, one tile tall, from (0,0) down to (0,16); leaves on the side v picks
function drawVine(g,v){
  g.beginPath();g.moveTo(0,0);g.bezierCurveTo(2,5,-2,11,0,16);g.strokeStyle=OUT;g.lineWidth=2.6;g.stroke();g.strokeStyle='#5a9a3a';g.lineWidth=1.7;g.stroke();
  const s=v?1:-1;
  for(const [y,sz] of [[4,1],[11,0.85]]){g.save();g.translate(0,y);g.scale(s,1);
    // a rowan leaf: little leaflets along a stalk
    g.beginPath();g.moveTo(0,0);g.lineTo(5.6,-1.4);g.strokeStyle='#3a6a28';g.lineWidth=0.5;g.stroke();
    for(let i=0;i<3;i++){ell(g,1.6+i*1.9,-0.4-i*0.5,1.3*sz,0.75*sz,-0.5);fs(g,'#7ac04a','#2e5a20',0.3)}
    g.restore()}
}
// the top of the vine: a cluster of red rowan berries; the stem ends at (0,16)
function drawVineTop(g){
  g.beginPath();g.moveTo(0,16);g.quadraticCurveTo(-1,8,0,4);g.strokeStyle=OUT;g.lineWidth=2.6;g.stroke();g.strokeStyle='#5a9a3a';g.lineWidth=1.7;g.stroke();
  for(const [x,y] of [[-2,2],[0,0.6],[2,2],[-1,3.6],[1.2,3.6],[0,2.2]]){ell(g,x,y,1.3,1.3);fs(g,rgrad(g,x-0.4,y-0.4,1.6,['#ff8a6a','#e0301e','#a01810']),OUT,0.3)}
  ell(g,4,5.4,2,0.9,-0.4);fs(g,'#7ac04a','#2e5a20',0.3);ell(g,-4,6,2,0.9,0.4);fs(g,'#7ac04a','#2e5a20',0.3);
}
// a cloud you can stand on, one tile: puffs that run into the next tile's; feet at (0,0)
function drawCloudTile(g){
  rrect(g,-8.4,-11,16.8,11,2);g.fillStyle='#f4f8ff';g.fill();
  for(const [x,y,r] of [[-5,-11,4.4],[1,-12.4,4.8],[6.6,-10.8,4]]){ell(g,x,y,r,r*0.85);g.fillStyle='#ffffff';g.fill()}
  g.fillStyle='rgba(150,180,220,.35)';g.fillRect(-8.4,-2.6,16.8,2.6);
}
// the sky garden's gate: an arch of cloud two tiles tall; feet at (0,0)
function drawSkyGate(g){
  g.beginPath();g.moveTo(-9,0);g.lineTo(-9,-20);g.bezierCurveTo(-9,-34,9,-34,9,-20);g.lineTo(9,0);g.lineTo(5,0);g.lineTo(5,-20);g.bezierCurveTo(5,-28,-5,-28,-5,-20);g.lineTo(-5,0);g.closePath();
  fs(g,grad(g,0,-32,0,0,['#ffffff','#e4ecf8']),'#9ab0d0',0.6);
  g.fillStyle='rgba(255,236,160,.55)';g.beginPath();g.moveTo(-5,0);g.lineTo(-5,-20);g.bezierCurveTo(-5,-28,5,-28,5,-20);g.lineTo(5,0);g.closePath();g.fill();
  for(const [x,y,r] of [[-8,-24,3],[-4,-30,3.4],[3,-31,3.4],[8,-25,3]]){ell(g,x,y,r,r*0.85);g.fillStyle='#ffffff';g.fill()}
}
// a troll tunnel: a stone slab carved with glowing runes, a whole tile; feet at (0,0)
function drawRuneHatch(g){
  rrect(g,-8,-16,16,16,1.5);fs(g,grad(g,0,-16,0,0,['#8a8478','#5e584e','#3e3a34']),OUT,0.5);
  rrect(g,-6,-14,12,6,1);fs(g,'#2a2620',null);
  g.strokeStyle='#8af0d0';g.lineWidth=0.7;g.lineCap='round';
  g.beginPath();g.moveTo(-4,-13);g.lineTo(-4,-9);g.moveTo(-4,-12);g.lineTo(-2.4,-13);g.moveTo(-4,-10.8);g.lineTo(-2.4,-11.8);   // ᚠ
  g.moveTo(0,-13);g.lineTo(0,-9);g.moveTo(0,-11);g.lineTo(1.4,-12.2);g.moveTo(0,-11);g.lineTo(1.4,-9.8);                          // ᚴ-ish
  g.moveTo(3.4,-13);g.lineTo(3.4,-9);g.moveTo(3.4,-13);g.lineTo(5,-11.6);g.lineTo(3.4,-10.4);g.stroke();                       // ᚦ
  g.lineCap='butt';
  g.fillStyle='rgba(138,240,208,.18)';g.fillRect(-6,-14,12,6);
  g.strokeStyle='rgba(0,0,0,.35)';g.lineWidth=0.5;g.beginPath();g.moveTo(-8,-6);g.lineTo(8,-6);g.stroke();
}

// a hollow-log pipe: an upright birch trunk two tiles wide. Its mouth has a lip and a dark
// hole to drop into; its trunk is plain bark. Each is a whole two-tile row, feet at (0,0)
function birchBark(g,x,y,w,h,seed){
  g.fillStyle=grad(g,x,0,x+w,0,['#b8b2a6','#f4f2ec','#ffffff','#e6e2da','#a8a296']);g.fillRect(x,y,w,h);
  g.fillStyle='#2a2622';
  for(let i=0;i<5;i++){const mx=x+3+((i*11+seed*7)%(w-8)),my=y+2+((i*5+seed*3)%(h-3));
    rrect(g,mx,my,3+(i%3),0.9,0.45);g.fill()}
}
function drawPipeTop(g){
  birchBark(g,-15,-12,30,12,1);
  g.strokeStyle=OUT;g.lineWidth=0.5;g.strokeRect(-15,-12,30,12);
  rrect(g,-17,-16,34,6,2);fs(g,grad(g,-17,0,17,0,['#a8a296','#f8f6f0','#ffffff','#d8d4cc','#9a9488']),OUT,0.5);
  ell(g,0,-15.2,14.2,2.4);g.fillStyle='#d8b880';g.fill();                       // the cut wood's rings
  ell(g,0,-15.2,11.6,1.8);g.fillStyle='#1a120c';g.fill();                       // the hollow
  g.strokeStyle='rgba(160,120,70,.6)';g.lineWidth=0.35;ell(g,0,-15.2,13,2.1);g.stroke();
  g.fillStyle='#5a8a4a';for(const [x,r] of [[-13,1.6],[-10.6,1.2],[12.4,1.4]]){ell(g,x,-11,r,r*0.8);g.fill()}   // moss
}
function drawPipeTrunk(g){
  birchBark(g,-15,-16,30,16,2);
  g.strokeStyle=OUT;g.lineWidth=0.5;g.beginPath();g.moveTo(-15,-16);g.lineTo(-15,0);g.moveTo(15,-16);g.lineTo(15,0);g.stroke();
}

// a troll switch: a mossy stone button with a troll's face; down=1 when it is squashed flat
function drawSwitch(g,down){
  rrect(g,-8,-3,16,3,1);fs(g,grad(g,0,-3,0,0,['#7a766c','#4a463e']));
  const h=down?2.6:8.5,y=-3-h;
  g.beginPath();g.moveTo(-6.4,-2.6);g.lineTo(-6.2,y+h*0.45);g.quadraticCurveTo(-5.4,y,0,y);g.quadraticCurveTo(5.4,y,6.2,y+h*0.45);g.lineTo(6.4,-2.6);g.closePath();
  fs(g,grad(g,0,y,0,-3,['#9a7ae0','#5a3aa8','#3a2478']));
  g.beginPath();g.moveTo(-6.2,y+h*0.45);g.quadraticCurveTo(-5.4,y,0,y);g.quadraticCurveTo(5.4,y,6.2,y+h*0.45);g.quadraticCurveTo(3,y+h*0.25,0.6,y+h*0.42);g.quadraticCurveTo(-3,y+h*0.2,-6.2,y+h*0.45);fs(g,'#7ac050',OUT,0.35);
  if(down)return;
  for(const x of [-2.6,2.6]){ell(g,x,-6.6,1.3,1.5);fs(g,'#ffe45a',OUT,0.35);ell(g,x,-6.4,0.5,0.8);g.fillStyle=OUT;g.fill()}
  ell(g,0,-4.9,1.4,1);fs(g,'#b89af0',OUT,0.3);
}
// Dag's matpakke: a wooden lunchbox with a red lid, centred on (0,0)
function drawLunchbox(g){
  rrect(g,-9.5,-9.5,19,19,3);fs(g,grad(g,0,-9,0,9,['#c89058','#8a5a2e']),OUT,0.8);
  rrect(g,-7.4,-7.4,14.8,14.8,2);fs(g,'rgba(30,16,8,.72)',null);
  g.fillStyle='#c8202e';g.fillRect(-9,-9.2,18,1.8);g.fillStyle='#f4efe2';for(let i=0;i<4;i++)g.fillRect(-7.4+i*4.2,-8.8,1.4,1);
}
// a stabbur: the old farm storehouse, raised on stone feet, with a turf roof; feet at (0,0)
function drawStabbur(g){
  for(const x of [-9,-3,3,9]){poly(g,[[x-1.4,0],[x-0.9,-4],[x+0.9,-4],[x+1.4,0]]);fs(g,'#8a8a90',OUT,0.35)}
  g.fillStyle=OUT;g.fillRect(-11.4,-5,22.8,1.4);
  rrect(g,-10,-13,20,8.4,0.6);fs(g,grad(g,0,-13,0,-5,['#8a5230','#5e3418']));
  rrect(g,-12.5,-21,25,8.6,0.6);fs(g,grad(g,0,-21,0,-13,['#a0623a','#6e4020']));
  g.strokeStyle='rgba(30,14,4,.45)';g.lineWidth=0.35;for(let y=-19;y<-5;y+=2){g.beginPath();g.moveTo(y<-13?-12:-9.6,y);g.lineTo(y<-13?12:9.6,y);g.stroke()}
  rrect(g,-2.6,-12.4,5.2,7.6,0.6);fs(g,'#2a1608',OUT,0.4);ell(g,1.4,-8.6,0.5,0.5);g.fillStyle='#ffd040';g.fill();
  for(const x of [-7,7]){rrect(g,x-1.6,-19,3.2,3.6,0.4);fs(g,'#ffe08a',OUT,0.35)}
  poly(g,[[-15,-20.4],[0,-31],[15,-20.4],[13,-19.4],[-13,-19.4]]);fs(g,grad(g,0,-31,0,-19,['#9ad060','#4e8a32']));
  g.strokeStyle='#2e5a1e';g.lineWidth=0.4;for(let i=-5;i<=5;i++){const x=i*2.3,y=-31+Math.abs(x)*0.71;g.beginPath();g.moveTo(x,y+0.6);g.lineTo(x+0.5,y-1.8);g.stroke()}
}
// a storehouse barrel, feet at (0,0); open=1 with the lid off
function drawBarrel(g,open){
  g.beginPath();g.moveTo(-12,-30);g.quadraticCurveTo(-17,-15,-12,0);g.lineTo(12,0);g.quadraticCurveTo(17,-15,12,-30);g.closePath();
  fs(g,grad(g,-15,0,15,0,['#6a4020','#b47a44','#dca468','#a86c38','#5e3818']),OUT,0.8);
  g.strokeStyle='rgba(50,24,8,.5)';g.lineWidth=0.5;for(const x of [-8,-3,3,8]){g.beginPath();g.moveTo(x*0.9,-29);g.quadraticCurveTo(x*1.25,-15,x*0.9,-1);g.stroke()}
  for(const y of [-25,-6]){const w=y<-15?13.4:13.8;rrect(g,-w,y,2*w,3,0.8);fs(g,grad(g,-w,0,w,0,['#4a4a54','#a8a8b4','#4a4a54']),OUT,0.4)}
  ell(g,0,-30,12,3.2);fs(g,open?'#2a1408':grad(g,0,-33,0,-27,['#e8bc80','#b88048']),OUT,0.7);
  if(!open){ell(g,0,-31,2,0.8);fs(g,'#6a4020',OUT,0.4)}
}

// a curling stone seen from above, its handle in the side's colour; centred on (0,0)
function drawStone(g,col,rot){
  ell(g,0.6,1.2,7,7);g.fillStyle='rgba(20,30,60,.3)';g.fill();
  ell(g,0,0,7,7);fs(g,rgrad(g,-2,-2,9,['#d8dce4','#9aa2b0','#5e6674']),OUT,0.6);
  g.save();g.rotate(rot);ell(g,0,0,4.6,4.6);fs(g,col,OUT,0.4);
  rrect(g,-3.6,-1.2,7.2,2.4,1.2);fs(g,shade(col,0.5),OUT,0.35);g.restore();
}
// the grandmother who runs the village, in her bunad; feet at (0,0)
function drawBestemor(g,k){
  const b=Math.sin(k)*0.4;
  g.beginPath();g.moveTo(-4,-15+b);g.lineTo(-8.5,-1);g.quadraticCurveTo(0,1.4,8.5,-1);g.lineTo(4,-15+b);g.closePath();fs(g,grad(g,0,-15,0,0,['#1e3a6e','#142448']),OUT,0.6);
  g.strokeStyle='#c8202e';g.lineWidth=1.2;g.beginPath();g.moveTo(-7.8,-3);g.quadraticCurveTo(0,-0.6,7.8,-3);g.stroke();
  poly(g,[[-3,-13+b],[3,-13+b],[4.4,-2.6],[-4.4,-2.6]]);fs(g,'#f4efe2',OUT,0.35);
  rrect(g,-4.6,-21+b,9.2,8,2.6);fs(g,'#c8202e',OUT,0.5);ell(g,0,-17.5+b,1,1);fs(g,'#ffd040',OUT,0.3);
  for(const d of [-1,1]){g.beginPath();g.moveTo(d*4.4,-19.4+b);g.quadraticCurveTo(d*7.4,-15+b,d*2.4,-13+b);g.strokeStyle=OUT;g.lineWidth=3.2;g.stroke();g.strokeStyle='#f4efe2';g.lineWidth=2.2;g.stroke()}
  ell(g,0,-25+b,5.2,5.2);fs(g,'#f4c8a0',OUT,0.5);
  g.beginPath();g.arc(0,-25.4+b,5.6,Math.PI*0.95,Math.PI*2.05);g.quadraticCurveTo(0,-27.5+b,-5.5,-24.6+b);fs(g,'#e8e8ee',OUT,0.45);
  ell(g,0,-31.4+b,2.6,2.2);fs(g,'#e8e8ee',OUT,0.45);
  for(const x of [-2,2]){ell(g,x,-24.6+b,1.6,1.6);g.strokeStyle='#6a5a3a';g.lineWidth=0.45;g.stroke();ell(g,x,-24.6+b,0.55,0.7);g.fillStyle=OUT;g.fill()}
  g.beginPath();g.arc(0,-22.8+b,1.6,0.2,Math.PI-0.2);g.strokeStyle='#8a3a2a';g.lineWidth=0.5;g.stroke();
}
// the village's winter light: a lantern on a tall post; lit=1 with its star home again
function drawLantern(g,lit){
  g.fillStyle=grad(g,-1,0,1,0,['#5a3a20','#a87848','#4a2e18']);g.fillRect(-1,-40,2,40);
  rrect(g,-5.5,-55,11,14,1.6);fs(g,lit?rgrad(g,0,-48,9,['#fffbe0','#ffe07a','#f0a030']):'#2a3048',OUT,0.6);
  g.fillStyle=OUT;g.fillRect(-0.4,-55,0.8,14);g.fillRect(-5.5,-48.4,11,0.8);
  poly(g,[[-7,-55],[0,-61],[7,-55]]);fs(g,'#4a4a54',OUT,0.5);rrect(g,-6.4,-41.6,12.8,2,0.6);fs(g,'#4a4a54',OUT,0.4);
}
// the village as a stop on the map: three little houses; feet at (0,0)
function drawVillage(g,lit){
  for(const [x,s,c] of [[-11,0.8,'#d8a030'],[11,0.85,'#f0ece0'],[0,1.1,'#b03028']]){g.save();g.translate(x,0);g.scale(s,s);
    g.fillStyle=c;g.beginPath();g.rect(-6,-9,12,9);fs(g,c,OUT,0.5);
    poly(g,[[-8,-8.6],[0,-16],[8,-8.6]]);fs(g,'#f4fbff',OUT,0.5);
    rrect(g,-1.4,-5,2.8,5,0.4);fs(g,'#4a2a14',OUT,0.3);
    for(const wx of [-3.8,3.8]){rrect(g,wx-1.2,-6.4,2.4,2.4,0.3);fs(g,lit?'#ffe07a':'#2a3048',OUT,0.3)}g.restore()}
}
function drawMedal(g,col){
  poly(g,[[-3.4,-9],[-0.4,-9],[1.6,-2],[-1.4,-2]]);fs(g,'#c8202e',OUT,0.35);poly(g,[[3.4,-9],[0.4,-9],[-1.6,-2],[1.4,-2]]);fs(g,'#1e3a6e',OUT,0.35);
  ell(g,0,2,5,5);fs(g,rgrad(g,-1.5,0.5,6,[shade(col,0.6),col,shade(col,-0.3)]),OUT,0.6);ell(g,0,2,3.2,3.2);g.strokeStyle=shade(col,-0.35);g.lineWidth=0.5;g.stroke();
}

// a puffin standing up straight, facing right; feet at (0,0). wings: 0 at its sides, 1 swept back
function drawPuffin(g,wings){
  for(const x of [-2.2,2]){poly(g,[[x-1.4,0],[x+3,0],[x+0.4,-2.6]]);fs(g,'#f08020',OUT,0.45)}
  g.beginPath();g.moveTo(-5.6,-4);g.bezierCurveTo(-8.4,-12,-5.4,-20,0.4,-20);g.bezierCurveTo(7,-20,8,-8,4.6,-3);g.quadraticCurveTo(0,-0.8,-5.6,-4);g.closePath();fs(g,grad(g,0,-20,0,-2,['#30343e','#16181e']),OUT,0.6);
  g.beginPath();g.moveTo(1.4,-15);g.bezierCurveTo(7.6,-15,7.6,-6,4.2,-3.2);g.quadraticCurveTo(0.6,-2,-1.6,-4);g.bezierCurveTo(-3,-9,-1.6,-14,1.4,-15);g.closePath();g.fillStyle='#f6f6f2';g.fill();
  g.save();g.translate(-2.6,-13.4);g.rotate(wings?1.1:0.15);ell(g,0,4.4,2.3,5.4);fs(g,'#22252e',OUT,0.5);g.restore();
  ell(g,0.8,-21,5.6,5.2);fs(g,'#1c1e26',OUT,0.6);ell(g,2.4,-20.6,3.7,3.6);g.fillStyle='#f6f6f2';g.fill();
  g.beginPath();g.moveTo(5,-24);g.quadraticCurveTo(10.6,-23.4,11.6,-18.6);g.quadraticCurveTo(8,-17.6,5,-18);g.closePath();fs(g,'#f07820',OUT,0.5);
  g.save();g.clip();g.fillStyle='#4a6a94';g.fillRect(4,-25,2.3,9);g.fillStyle='#ffd040';g.fillRect(6.3,-25,0.9,9);g.restore();
  ell(g,2.6,-21.6,0.9,1.1);g.fillStyle=OUT;g.fill();ell(g,2.9,-22,0.3,0.35);g.fillStyle='#fff';g.fill();
  g.strokeStyle=OUT;g.lineWidth=0.5;g.beginPath();g.moveTo(1,-23.4);g.lineTo(3.8,-23.1);g.stroke();
  // a knitted scarf
  rrect(g,-4,-17.2,8.6,2.4,1.1);fs(g,'#c8202e',OUT,0.45);
}
// one ski, its middle at (x,y)
function drawSki(g,x,y,col){
  g.beginPath();g.moveTo(x-15,y);g.lineTo(x+13,y);g.quadraticCurveTo(x+16.5,y-0.4,x+18,y-3.4);
  g.strokeStyle=OUT;g.lineWidth=2.5;g.stroke();g.strokeStyle=col;g.lineWidth=1.5;g.stroke();
}
// a ski jumper: who draws a figure standing at (0,0) in a pose; a is the angle of the skis
function drawSkier(g,who,pose,a,col){
  g.save();
  if(pose==='fallen'){
    g.save();g.translate(2,-4);g.rotate(-0.7);drawSki(g,0,0,col);g.restore();
    g.translate(-4,-5);g.rotate(1.75);who(g,'stand');g.restore();return}
  g.rotate(a);
  if(pose==='telemark'){drawSki(g,-5,0,shade(col,-0.3));drawSki(g,5,0,col);who(g,'land')}
  else if(pose==='air'){drawSki(g,0,-1.6,shade(col,-0.3));drawSki(g,1,0,col);g.save();g.translate(-1,-1);g.rotate(0.85);who(g,'air');g.restore()}
  else{drawSki(g,0,0,col);g.translate(0,-1);who(g,'tuck')}
  g.restore();
}
const heroSkier=pal=>(g,pose)=>{g.save();g.scale(1.3,1.3);drawHero(g,pose==='tuck'?'crouch':pose==='land'?'skid':'stand',0,1,pal);g.restore()};
const puffinSkier=(g,pose)=>{g.save();if(pose==='tuck')g.scale(1.08,0.82);drawPuffin(g,pose==='stand'||pose==='tuck'?0:1);g.restore()};
// the grandfather at the ski jump; feet at (0,0)
function drawBestefar(g,k){
  const b=Math.sin(k)*0.4;
  for(const x of [-2.4,2.4]){rrect(g,x-1.8,-8,3.6,8,1);fs(g,'#3a3430',OUT,0.5)}
  rrect(g,-5.4,-19+b,10.8,12,3);fs(g,grad(g,0,-19,0,-7,['#3a5a8a','#24406a']),OUT,0.6);
  g.fillStyle='#f4efe2';for(let x=-4;x<=4;x+=2)g.fillRect(x-0.5,-16.4+b,1,1);g.fillRect(-5,-14.6+b,10,0.8);
  for(const d of [-1,1]){rrect(g,d*5.6-1.4,-17.6+b,2.8,8.6,1.3);fs(g,'#2c4c7a',OUT,0.5);ell(g,d*5.6,-8.4+b,1.4,1.4);fs(g,'#f4c8a0',OUT,0.4)}
  ell(g,0,-23+b,5,5);fs(g,'#f4c8a0',OUT,0.5);
  g.beginPath();g.moveTo(-4.8,-23+b);g.quadraticCurveTo(-4.6,-15+b,0,-14.4+b);g.quadraticCurveTo(4.6,-15+b,4.8,-23+b);g.quadraticCurveTo(0,-19.6+b,-4.8,-23+b);g.closePath();fs(g,'#f0f0f4',OUT,0.5);
  for(const x of [-1.8,1.8]){ell(g,x,-23.8+b,0.55,0.75);g.fillStyle=OUT;g.fill()}ell(g,0,-22+b,1.2,0.9);fs(g,'#ee9a7c',OUT,0.35);
  g.beginPath();g.moveTo(-5.2,-25+b);g.bezierCurveTo(-5,-31+b,5,-31+b,5.2,-25+b);g.closePath();fs(g,'#c8202e',OUT,0.5);rrect(g,-5.6,-26+b,11.2,2.2,1);fs(g,'#f4efe2',OUT,0.45);ell(g,0,-30.4+b,1.6,1.6);fs(g,'#fff',OUT,0.4);
}

// Ragna, who keeps the shooting range: a red parka, two grey plaits and a fur hat; feet at (0,0)
function drawRagna(g,k){
  const b=Math.sin(k)*0.4;
  for(const x of [-2.4,2.4]){rrect(g,x-1.8,-8,3.6,8,1);fs(g,'#3a3430',OUT,0.5)}
  rrect(g,-5.8,-19+b,11.6,13.4,3.4);fs(g,grad(g,0,-19,0,-6,['#d2463a','#942a26']),OUT,0.6);
  g.fillStyle='#f4efe2';g.fillRect(-0.5,-18+b,1,11.6);rrect(g,-5.8,-8+b,11.6,2.2,1);fs(g,'#e8dcc8',OUT,0.4);
  for(const d of [-1,1]){rrect(g,d*5.9-1.5,-17.6+b,3,8.8,1.4);fs(g,'#a83430',OUT,0.5);ell(g,d*5.9,-8.2+b,1.5,1.5);fs(g,'#2f6fd0',OUT,0.4)}
  ell(g,0,-23+b,5,5);fs(g,'#f4c8a0',OUT,0.5);
  for(const d of [-1,1]){for(let i=0;i<4;i++){ell(g,d*(5-i*0.2),-21+i*2.2+b,1.3,1.4);fs(g,i===3?'#c8202e':'#c8c8d0',OUT,0.35)}}
  for(const x of [-1.8,1.8]){ell(g,x,-23.2+b,0.55,0.75);g.fillStyle=OUT;g.fill()}ell(g,0,-21.6+b,1,0.8);fs(g,'#ee9a7c',OUT,0.35);
  g.beginPath();g.arc(0,-20.6+b,1.8,0.3,Math.PI-0.3);g.strokeStyle=OUT;g.lineWidth=0.4;g.stroke();
  rrect(g,-6.4,-28.6+b,12.8,4.4,2.2);fs(g,'#8a6a4a',OUT,0.5);rrect(g,-5,-31.6+b,10,4,2);fs(g,'#6a4a30',OUT,0.5);
}
// Harald, the mountain hare in his winter coat and a blue bib; feet at (0,0), facing right
function drawHare(g,t,air){
  const sw=air?0.8:Math.sin(t);
  for(const [x,a,c] of [[-1.5,-sw*0.55,'#c8ccd8'],[1.5,sw*0.55,'#f4f6fa']]){g.save();g.translate(x,-9);g.rotate(a);rrect(g,-1.7,0,3.4,8.6,1.6);fs(g,c,OUT,0.5);rrect(g,-1.8,7,6,2.2,1.1);fs(g,c,OUT,0.45);g.restore()}
  ell(g,-5.6,-10,2.4,2.2);fs(g,'#ffffff',OUT,0.45);
  ell(g,0,-13.6,5.2,6.4);fs(g,grad(g,-4,-18,4,-8,['#ffffff','#dfe4ee']),OUT,0.55);
  rrect(g,-4.4,-17.4,9,7.4,2);fs(g,'#2f6fd0',OUT,0.5);g.fillStyle='#fff';g.font='bold 5px sans-serif';g.textAlign='center';g.fillText('1',0.2,-11.8);
  for(const [x,a] of [[1.2,-0.34],[3,-0.1]]){g.save();g.translate(x,-25);g.rotate(a-sw*0.08);ell(g,0,-6,1.7,6.4);fs(g,'#f4f6fa',OUT,0.5);ell(g,0,-5,0.8,4.4);g.fillStyle='#f0b4b4';g.fill();ell(g,0,-11.2,1.1,1.5);g.fillStyle='#2a2430';g.fill();g.restore()}
  ell(g,2.6,-22,5,4.6);fs(g,'#ffffff',OUT,0.55);ell(g,4.6,-23,0.8,1.1);g.fillStyle=OUT;g.fill();ell(g,7.4,-21.4,0.9,0.7);fs(g,'#e88a8a',OUT,0.3);
  g.strokeStyle='#8a90a0';g.lineWidth=0.3;g.beginPath();g.moveTo(6.4,-20.4);g.lineTo(9.6,-19.6);g.moveTo(6.4,-20);g.lineTo(9.2,-18.4);g.stroke();
}
const hareRacer=(g,t,pose)=>drawHare(g,t,false);
const heroRacer=pal=>(g,t,pose)=>{g.save();g.scale(1.3,1.3);drawHero(g,pose==='stride'?'walk':pose==='tuck'?'crouch':'stand',t,1,pal);g.restore()};
function drawRifle(g){g.save();rrect(g,-6,-1.4,10,2.6,1);fs(g,'#7a4a26',OUT,0.4);g.fillStyle='#2a2a34';g.fillRect(2,-1.2,12,1.3);g.fillRect(12.4,-2.2,0.8,1.2);g.fillRect(1,-2.4,3,1);g.restore()}
// a skier in the biathlon, seen from the side; the skis' middle at (0,0)
function drawRacer(g,who,pose,t,col){
  const sw=Math.sin(t),ski=(x,c)=>{g.save();g.translate(x,0);drawSki(g,0,0,c);g.restore()};
  if(pose==='aim'){ski(-1,shade(col,-0.3));ski(2,col);who(g,0,'stand');g.save();g.translate(6,-16.6);drawRifle(g);g.restore();return}
  ski(pose==='tuck'?-1:-sw*5,shade(col,-0.3));
  // poles, swinging against the skis
  const pole=(x,a,c)=>{g.save();g.translate(x,-13);g.rotate(a);g.strokeStyle=c;g.lineWidth=0.9;g.beginPath();g.moveTo(0,0);g.lineTo(0,13.5);g.stroke();ell(g,0,12,1.8,0.6);g.fillStyle=c;g.fill();g.restore()};
  pole(-2,pose==='tuck'?1.35:0.25+sw*0.6,'#7a8090');
  ski(pose==='tuck'?2:sw*5,col);
  g.save();g.translate(0,-1);if(pose==='tuck'){g.translate(2,0);g.rotate(0.12)}else g.rotate(0.1);who(g,t,pose);
  g.save();g.translate(-5,-13);g.rotate(-1.1);g.scale(0.8,0.8);drawRifle(g);g.restore();g.restore();
  pole(4,pose==='tuck'?1.35:0.25-sw*0.6,'#c0c6d4');
}
// a biathlon target: a black disc in a white plate, or the white flap that covers a hit
function drawTarget(g,hit){
  rrect(g,-10,-10,20,20,2.5);fs(g,grad(g,0,-10,0,10,['#ffffff','#d4dce8']),OUT,0.6);
  ell(g,0,0,7,7);fs(g,hit?'#f8fafc':'#14141c',OUT,0.5);
  if(hit){g.strokeStyle='#b8c4d4';g.lineWidth=0.5;g.beginPath();g.moveTo(-7,0);g.lineTo(7,0);g.stroke()}
  else{g.strokeStyle='#4a4a5a';g.lineWidth=0.4;ell(g,0,0,3,3);g.stroke()}}
// a troll press: a block of riveted iron with a grim face and stone teeth; its bottom middle at (0,0)
function drawPress(g){
  g.fillStyle='#4a4038';g.fillRect(-2.5,-24,5,6);g.strokeStyle=OUT;g.lineWidth=0.4;g.strokeRect(-2.5,-24,5,6);
  rrect(g,-15,-19,30,14,2);fs(g,grad(g,0,-19,0,-5,['#a0968a','#6a6058','#463e38']),OUT,0.6);
  for(const x of [-13,-6.5,6.5,13]){ell(g,x,-17,0.8,0.8);fs(g,'#d8c8a8',OUT,0.25)}
  for(const d of [-1,1]){poly(g,[[d*9,-14.4],[d*3,-12.6],[d*3.4,-10.2],[d*8.6,-10.4]]);fs(g,'#ffb03a',OUT,0.4);ell(g,d*5.4,-11.8,0.8,0.9);g.fillStyle=OUT;g.fill()}
  g.fillStyle='rgba(255,160,60,.18)';g.fillRect(-14,-9.4,28,3);
  for(let i=0;i<6;i++){poly(g,[[-15+i*5,-6],[-10+i*5,-6],[-12.5+i*5,0]]);fs(g,grad(g,0,-6,0,0,['#d8d0c0','#8e8474']),OUT,0.4)}}
// a conveyor belt, running right; its bottom middle at (0,0)
function drawBelt(g,t){
  g.fillStyle='#2a2420';g.fillRect(-8,-16,16,16);
  g.fillStyle='#5a4e44';g.fillRect(-8,-11,16,11);g.fillStyle='rgba(0,0,0,.3)';g.fillRect(-8,-11,16,1);
  g.save();g.beginPath();g.rect(-8,-16,16,5);g.clip();g.fillStyle=grad(g,0,-16,0,-11,['#6e625a','#3a322c']);g.fillRect(-8,-16,16,5);
  for(let i=-2;i<3;i++){const x=i*8+t*8;poly(g,[[x-2,-15.6],[x+1,-13.4],[x-2,-11.2],[x-0.2,-11.2],[x+2.8,-13.4],[x-0.2,-15.6]]);g.fillStyle='#ffc24a';g.fill()}
  g.restore();g.fillStyle='rgba(255,255,255,.35)';g.fillRect(-8,-16,16,0.7);
  for(const x of [-4,4]){ell(g,x,-5.4,3.2,3.2);fs(g,'#8a7c6c',OUT,0.4);g.save();g.translate(x,-5.4);g.rotate(t*Math.PI/2);g.fillStyle='#3a322c';g.fillRect(-2.6,-0.4,5.2,0.8);g.fillRect(-0.4,-2.6,0.8,5.2);g.restore()}}

function moreSprites(sprite,range){
  sprite('press',[-16,-25,16,1],[g=>drawPress(g)]);
  sprite('belt',[-8,-16,8,0],range(4,i=>g=>drawBelt(g,i/4)));
  sprite('ragna',[-9,-34,9,1],range(4,i=>g=>drawRagna(g,i*TAU/4)));
  sprite('hare',[-12,-39,12,1],[g=>drawHare(g,0,false)]);
  sprite('target',[-11,-11,11,11],[g=>drawTarget(g,false),g=>drawTarget(g,true)]);
  for(const [name,who,col] of [['dag',heroRacer(PAL_HERO),'#d8323c'],['friend',heroRacer(PAL_FROST),'#3a6ad8'],['hare',hareRacer,'#3a6ad8']]){
    sprite('race_'+name+'_stride',[-32,-42,32,6],range(8,i=>g=>drawRacer(g,who,'stride',i*TAU/8,col)));
    sprite('race_'+name+'_tuck',[-32,-42,32,6],[g=>drawRacer(g,who,'tuck',0,col)]);
    sprite('race_'+name+'_aim',[-32,-42,32,6],[g=>drawRacer(g,who,'aim',0,col)]);
  }
  sprite('bestefar',[-9,-34,9,1],range(4,i=>g=>drawBestefar(g,i*TAU/4)));
  sprite('puffin',[-10,-28,13,1],[g=>drawPuffin(g,0)]);
  for(const [name,who,col] of [['dag',heroSkier(PAL_HERO),'#d8323c'],['friend',heroSkier(PAL_FROST),'#3a6ad8'],['puffin',puffinSkier,'#3a6ad8']]){
    // the angles are 6 degrees apart: 0 to 36 on the snow, -36 to 60 in the air
    sprite('ski_'+name+'_tuck',[-30,-32,30,16],range(7,i=>g=>drawSkier(g,who,'tuck',i*Math.PI/30,col)));
    sprite('ski_'+name+'_telemark',[-32,-34,32,18],range(7,i=>g=>drawSkier(g,who,'telemark',i*Math.PI/30,col)));
    sprite('ski_'+name+'_air',[-34,-34,38,26],range(17,i=>g=>drawSkier(g,who,'air',(i-6)*Math.PI/30,col)));
    sprite('ski_'+name+'_fallen',[-24,-24,34,10],[g=>drawSkier(g,who,'fallen',0,col)]);
  }
  sprite('stone_red',[-8,-8,9,9.5],range(8,i=>g=>drawStone(g,'#d8323c',i*TAU/8)));
  sprite('stone_blue',[-8,-8,9,9.5],range(8,i=>g=>drawStone(g,'#3a6ad8',i*TAU/8)));
  sprite('bestemor',[-10,-35,10,1],range(4,i=>g=>drawBestemor(g,i*TAU/4)));
  sprite('lantern',[-8,-62,8,1],range(2,i=>g=>drawLantern(g,i)));
  sprite('village',[-18,-20,18,1],range(2,i=>g=>drawVillage(g,i)));
  ['#c07a3a','#b8c0cc','#f4c030'].forEach((c,i)=>sprite('medal_'+(i+1),[-6,-10,6,8],[g=>drawMedal(g,c)]));
  sprite('switch',[-9,-13,9,1],range(2,i=>g=>drawSwitch(g,i)));
  sprite('lunchbox',[-10.5,-10.5,10.5,10.5],[g=>drawLunchbox(g)]);
  sprite('stabbur',[-16,-34,16,1],[g=>drawStabbur(g)]);
  sprite('barrel',[-17,-35,17,1],range(2,i=>g=>drawBarrel(g,i)));
  sprite('mitten',[-8,-8,8,8],range(8,i=>g=>drawMitten(g,i*TAU/8)));
  // bosses (facing right, feet at the anchor)
  const BB=[-36,-56,44,2];
  sprite('moose_walk',BB,range(6,i=>g=>drawMoose(g,i*(TAU/0.3)/6,0)));
  sprite('moose_charge',BB,range(6,i=>g=>drawMoose(g,i*(TAU/0.3)/6,1)));
  sprite('moose_dazed',BB,range(8,i=>g=>drawMoose(g,i*(TAU/0.12)/8,2)));
  const MB=[-24,-40,24,2];
  sprite('mole_idle',MB,range(6,i=>g=>drawMole(g,i*(TAU/0.15)/6,0,false)));
  sprite('mole_throw',MB,[g=>drawMole(g,0,1,false)]);
  sprite('mole_dazed',MB,range(8,i=>g=>drawMole(g,i*(TAU/0.12)/8,0,true)));
  sprite('mound',[-16,-12,16,2],range(6,i=>g=>drawMound(g,i*TAU/6)));
  sprite('shard',[-6,-6,6,6],range(6,i=>g=>drawShard(g,i*TAU/12)));
  const HB=[-32,-38,32,4];
  sprite('eagle_fly',HB,range(4,i=>g=>drawEagle(g,0,i,false)));
  sprite('eagle_swoop',HB,[g=>drawEagle(g,0,4,false)]);
  sprite('eagle_landed',HB,range(8,i=>g=>drawEagle(g,i*(TAU/0.12)/8,5,true)));
  sprite('egg',[-5,-10,5,1],[g=>drawEgg(g,false)]);
  for(const [name,pal,king] of [['troll',TROLL,false],['king',KING,true]]){
    const B=[-34,-76,34,2];
    sprite(name+'_walk',B,range(8,i=>g=>drawTroll(g,'walk',i*TAU/8,0,pal,king)));
    sprite(name+'_raise',B,[g=>drawTroll(g,'raise',0,0,pal,king)]);
    sprite(name+'_pound',B,[g=>drawTroll(g,'pound',0,0,pal,king)]);
    sprite(name+'_dazed',B,range(8,i=>g=>drawTroll(g,'dazed',0,i*(TAU/0.12)/8,pal,king)));
  }
  sprite('log',[-14,-14,14,2],range(8,i=>g=>drawLog(g,i*TAU/8)));
  sprite('wave_night',[-10,-10,10,2],range(4,i=>g=>drawWave(g,i*TAU/4,'#5ec08a')));
  sprite('wave_snow',[-10,-10,10,2],range(4,i=>g=>drawWave(g,i*TAU/4,'#9fd0f0')));
  sprite('snowball',[-7,-12,7,2],range(6,i=>g=>drawSnowball(g,i*TAU/6)));
  sprite('icicle_cave',[-5,-1,5,15],[g=>drawIcicle(g,true)]);
  sprite('icicle_snow',[-5,-1,5,15],[g=>drawIcicle(g,false)]);
  sprite('star',[-10,-17,10,2],range(8,i=>g=>drawSelbuStar(g,i*TAU/8)));
  sprite('life',[-8,-15,10,1],[g=>drawLifeHat(g)]);
  sprite('spring',[-8,-15,8,1],range(3,i=>g=>drawSpring(g,i/2)));
  sprite('salmon_up',[-11,-11,11,11],range(4,i=>g=>drawSalmon(g,i*TAU/4,true)));
  sprite('jelly',[-8,-8,8,10],range(4,i=>g=>drawJelly(g,i*TAU/4)));
  sprite('salmon_down',[-11,-11,11,11],range(4,i=>g=>drawSalmon(g,i*TAU/4,false)));
  sprite('fox',[-12,-16,12,1],range(4,i=>g=>drawFox(g,i*TAU/4)));
  sprite('den',[-10,-3,10,4],[g=>drawDen(g)]);
  sprite('wings',[-12,-18,10,1],range(4,i=>g=>drawWings(g,i*TAU/4)));
  sprite('cannon',[-8,-16,8,0],[g=>drawCannon(g)]);
  sprite('fish',[-9,-5,9,5],range(2,i=>g=>drawFish(g,i*Math.PI)));
  sprite('gull',[-12,-16,12,4],range(4,i=>g=>drawGull(g,i*TAU/4)));
  sprite('urchin',[-8,-14,8,1],range(8,i=>g=>drawUrchin(g,i*TAU/8)));
  sprite('wisp',[-5,-5,5,5],range(4,i=>g=>drawWisp(g,i*TAU/4)));
  sprite('plank',[-1,-1,49,9],[g=>drawPlank(g)]);
  sprite('crate_plank',[-1,-3,49,9],[g=>drawCratePlank(g)]);
  sprite('pulley',[-5,-5,5,5],[g=>drawPulley(g)]);
  sprite('vine',[-7,0,7,16],range(2,i=>g=>drawVine(g,i)));
  sprite('vine_top',[-7,-1,7,16],[g=>drawVineTop(g)]);
  sprite('cloud_tile',[-8,-16,8,0],[g=>drawCloudTile(g)]);
  sprite('sky_gate',[-10,-34,10,1],[g=>drawSkyGate(g)]);
  sprite('rune_hatch',[-8,-16,8,0],[g=>drawRuneHatch(g)]);
  sprite('pipe_top',[-17.5,-16.5,17.5,0],[g=>drawPipeTop(g)]);
  sprite('pipe_trunk',[-15.5,-16,15.5,0],[g=>drawPipeTrunk(g)]);
}
