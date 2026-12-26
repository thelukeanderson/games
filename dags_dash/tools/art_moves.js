// Art for the new moves, the outer realms' creatures and the surprises. Everything faces right and
// stands on (0,0), in game units, like the rest.
'use strict';
const dotEye=(g,x,y,r=0.9)=>{ell(g,x,y,r,r*1.15);g.fillStyle='#fff';g.fill();ell(g,x+r*0.3,y,r*0.55,r*0.7);g.fillStyle=OUT;g.fill()};
const line=(g,pts,c,w)=>{g.beginPath();pts.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.strokeStyle=c;g.lineWidth=w;g.stroke()};
const legs=(g,xs,s,h,c,w)=>xs.forEach((x,i)=>{const d=(i%2?s:-s)*2.4;line(g,[[x,-h],[x+d*0.4,-h/2],[x+d,-0.6]],OUT,w+1);line(g,[[x,-h],[x+d*0.4,-h/2],[x+d,-0.6]],c,w)});

/* ---------- power-ups ---------- */
function drawFeather(g,x,y,a,l,c){g.save();g.translate(x,y);g.rotate(a);g.beginPath();g.moveTo(0,0);g.quadraticCurveTo(l*0.32,l*0.5,0,l);g.quadraticCurveTo(-l*0.32,l*0.5,0,0);g.closePath();
  fs(g,grad(g,0,0,0,l,[c,shade(c,-0.2),'#f6ecd4']),OUT,0.4);line(g,[[0,1],[0,l*0.8]],'rgba(0,0,0,.35)',0.3);g.restore()}
function drawCloakItem(g){for(const [x,a] of [[-4.4,0.5],[4.4,-0.5],[-2.3,0.24],[2.3,-0.24],[0,0]])drawFeather(g,x*0.5,-13,a,12,'#8a5a2c');
  ell(g,0,-13,2.2,1.8);fs(g,rgrad(g,-0.6,-13.6,3,['#fff2b0','#f0b830','#b87a14']))}
const HORN=(g,s)=>{g.save();g.scale(s,1);g.beginPath();g.moveTo(1,-1);g.bezierCurveTo(3,-7,10,-6,9.4,-0.6);g.bezierCurveTo(9,3.4,4.4,3.2,5,0.2);g.bezierCurveTo(5.6,1.6,7,1,6.8,-0.8);g.bezierCurveTo(6.6,-3.4,4,-2.6,3,0.6);g.closePath();
  fs(g,grad(g,1,-5,9,3,['#f4e6c4','#d0ac74','#8c6638']),OUT,0.5);for(const [x,y,x2,y2] of [[3.4,-4.6,4.2,-2.2],[6.2,-5,6,-2.6],[8.8,-3,6.8,-1.6]])line(g,[[x,y],[x2,y2]],'rgba(90,60,30,.6)',0.4);g.restore()};
function drawHornsItem(g){g.save();g.translate(0,-7);HORN(g,1);HORN(g,-1);rrect(g,-2.6,-2.6,5.2,4.4,1.4);fs(g,grad(g,0,-2.6,0,2,['#c8343c','#8a1c28']));ell(g,0,-0.4,1,1);g.fillStyle='#ffe08a';g.fill();g.restore()}
function drawBrew(g){g.beginPath();g.moveTo(-2,-11);g.lineTo(-2,-8);g.bezierCurveTo(-7,-6,-6.4,-0.4,-3.4,-0.4);g.lineTo(3.4,-0.4);g.bezierCurveTo(6.4,-0.4,7,-6,2,-8);g.lineTo(2,-11);g.closePath();
  fs(g,grad(g,-5,0,5,0,['#d8f4ff','#a8d8f0','#7ab0d0']));g.save();g.clip();g.fillStyle='#7adf4a';g.fillRect(-8,-5.4,16,6);g.fillStyle='rgba(255,255,255,.55)';for(const [x,y,r] of [[-2,-3,0.9],[1.6,-2,0.6],[2.6,-4,0.5],[-0.4,-4.6,0.4]]){ell(g,x,y,r,r);g.fill()}g.restore();
  rrect(g,-2.4,-13.2,4.8,2.6,0.8);fs(g,'#b88040');line(g,[[-4,-4.6],[-3.4,-2]],'rgba(255,255,255,.8)',0.7)}
function drawPowerBox(g,icon){rrect(g,-8,-16,16,16,2.4);fs(g,grad(g,0,-16,0,0,['#3f6aa8','#27477e','#182c56']),OUT,0.7);rrect(g,-6.6,-14.6,13.2,13.2,1.6);g.strokeStyle='#e8c860';g.lineWidth=0.8;g.stroke();
  for(const x of [-6,6])for(const y of [-14,-2]){ell(g,x,y,0.7,0.7);g.fillStyle='#ffe9a0';g.fill()}
  g.save();g.translate(0,-3);g.scale(0.72,0.72);icon(g);g.restore()}
function drawCracked(g){rrect(g,-8,-16,16,16,1);fs(g,grad(g,-8,-16,8,0,['#b0a08c','#8a7a68','#645646']),OUT,0.6);
  for(const p of [[[-8,-10],[-3,-9],[-1,-12],[3,-8],[8,-9]],[[-3,-9],[-4,-4],[0,-1]],[[3,-8],[2,-4],[6,-2],[8,-3]],[[-1,-12],[0,-16]]]){line(g,p,'#2e241c',0.9);line(g,p.map(([x,y])=>[x+0.5,y+0.5]),'rgba(255,255,255,.28)',0.35)}}
function drawMouseHole(g){rrect(g,-8,-16,16,16,1);fs(g,grad(g,0,-16,0,0,['#8c8478','#6c6458','#4c463c']),OUT,0.6);g.fillStyle='rgba(255,255,255,.12)';g.fillRect(-7.4,-15.4,14.8,2);
  g.beginPath();g.moveTo(-8,0);g.lineTo(-8,-7);g.lineTo(8,-7);g.lineTo(8,0);g.closePath();g.fillStyle='#1c1612';g.fill();line(g,[[-8,-7],[8,-7]],'#2c241c',0.8);ell(g,0,-11,1.6,1.2);g.fillStyle='rgba(0,0,0,.25)';g.fill()}
// on big Dag: the cloak hangs behind him, or spreads; the horns sit on his hat
function drawWornCloak(g,k){for(let i=0;i<5;i++)drawFeather(g,-2.6-i*0.9,-13.5+i*0.2,0.2+i*0.16+Math.sin(k+i)*0.05,12.5-i*0.5,i%2?'#7a4c24':'#93602f')}
function drawCloakOpen(g,k){const f=Math.sin(k)*0.1;for(const s of [-1,1])for(let i=0;i<6;i++)drawFeather(g,s*(2+i*2.2),-13.6-i*0.5,s*(-0.55-i*0.14-f),13-i*0.7,i%2?'#7a4c24':'#93602f')}
function drawWornHorns(g){g.save();g.translate(2.4,-20);g.scale(0.85,0.85);HORN(g,1);HORN(g,-1);g.restore()}
function drawSkis(g){for(const [x,y,c] of [[1.5,-0.9,'#b8892e'],[-1,0,'#f0c050']]){g.beginPath();g.moveTo(x-11,y-0.2);g.lineTo(x+9,y-0.2);g.quadraticCurveTo(x+12.5,y-0.4,x+13.5,y-3.4);g.strokeStyle=OUT;g.lineWidth=2.1;g.stroke();g.strokeStyle=c;g.lineWidth=1.2;g.stroke()}}
function drawCart(g,k){poly(g,[[-13,-12],[13,-12],[10,-3],[-10,-3]]);fs(g,grad(g,0,-12,0,-3,['#8a94a2','#5c6674','#39414d']),OUT,0.7);rrect(g,-14,-13.6,28,2.6,1);fs(g,'#a8b2c0',OUT,0.5);
  for(const x of [-8,0,8]){ell(g,x,-7.6,0.8,0.8);g.fillStyle='#dfe6ee';g.fill()}
  for(const x of [-6.5,6.5]){ell(g,x,-2.4,3,3);fs(g,'#4a3a2c',OUT,0.6);for(let i=0;i<3;i++){const a=k+i*TAU/6;line(g,[[x-Math.cos(a)*2.4,-2.4-Math.sin(a)*2.4],[x+Math.cos(a)*2.4,-2.4+Math.sin(a)*2.4]],'#c8a070',0.5)}}}
function drawAvalanche(g,k){for(let i=0;i<26;i++){const a=i*2.4,y=-6-((i*37)%150),r=13+(i*7)%10+Math.sin(k+i)*2.5,x=-6-((i*23)%34)-Math.abs(y+70)*0.12;ell(g,x,y,r,r*0.9);g.fillStyle=rgrad(g,x-3,y-4,r*1.2,['#ffffff','#e6f0fc','rgba(176,200,228,.92)']);g.fill()}
  for(let i=0;i<9;i++){const t=(k/TAU+i/9)%1;ell(g,8+t*16,-10-((i*47)%140)+t*14,2.6-t*1.6,2.4-t*1.5);g.fillStyle=`rgba(255,255,255,${0.9-t*0.8})`;g.fill()}}
function drawCavein(g,k){for(let i=0;i<22;i++){const y=-8-((i*41)%160),r=10+(i*5)%9,x=-8-((i*29)%34);g.save();g.translate(x,y+Math.sin(k+i)*2);g.rotate(i+Math.sin(k+i)*0.2);poly(g,[[-r,-r*0.3],[-r*0.3,-r],[r*0.7,-r*0.7],[r,r*0.3],[r*0.2,r],[-r*0.8,r*0.6]]);
    fs(g,grad(g,-r,-r,r,r,['#9a8a78','#6a5c4e','#40362e']),OUT,0.7);g.restore()}
  for(let i=0;i<8;i++){const t=(k/TAU+i/8)%1;ell(g,6+t*20,-12-((i*53)%140)+t*18,4+t*5,3+t*4);g.fillStyle=`rgba(150,134,118,${0.55*(1-t)})`;g.fill()}}

/* ---------- the outer realms' creatures ---------- */
function drawEel(g,k){const w=x=>Math.sin(k+x*0.35)*1.2;g.beginPath();g.moveTo(8,-7+w(8));for(let x=8;x>=-30;x-=2)g.lineTo(x,-5-3.4*(x<-24?(x+30)/6:1)+w(x));for(let x=-30;x<=8;x+=2)g.lineTo(x,-5+3.2*(x<-24?(x+30)/6:1)+w(x));g.closePath();fs(g,grad(g,0,-9,0,0,['#4c8a6a','#2c5a48','#d8d070']),OUT,0.6);
  for(let x=-22;x<6;x+=6){ell(g,x,-6.4+w(x),1.5,1);g.fillStyle='rgba(230,240,140,.55)';g.fill()}
  poly(g,[[6,-7.6+w(7)],[13,-6.6+w(8)],[7,-4.8+w(7)],[12.6,-2.6+w(8)],[5,-2.4+w(6)]]);fs(g,'#2c5a48',OUT,0.5);for(const x of [8.4,10.4]){poly(g,[[x,-6+w(8)],[x+1.2,-6+w(8)],[x+0.6,-4.4+w(8)]]);g.fillStyle='#fff';g.fill()}dotEye(g,5.4,-7+w(5),1.2)}
function drawCrab(g,k){const s=Math.sin(k);for(const d of [-1,1]){for(let i=0;i<3;i++)line(g,[[d*4,-4],[d*(7.6+i),-5.4+i*1.5],[d*(8.4+i*0.8)+(i%2?s:-s),-0.3]],'#b03418',1.1);
    g.save();g.translate(d*7.4,-9+s*d*0.8);line(g,[[-d*2.4,4],[0,1]],'#b03418',1.6);ell(g,0,-0.6,3,2.6);fs(g,'#e8583a',OUT,0.5);poly(g,[[0,-0.8],[d*2.2,-3.6],[-d*1,-3.8]]);g.fillStyle=OUT;g.fill();g.restore()}
  ell(g,0,-5,7,4.4);fs(g,grad(g,0,-9.4,0,-0.6,['#ff8a5c','#e0502e','#a02c14']),OUT,0.6);for(const [x,y] of [[-3,-6.6],[0,-7.4],[3,-6.6]]){ell(g,x,y,0.7,0.5);g.fillStyle='rgba(255,230,190,.7)';g.fill()}
  for(const x of [-2,2]){line(g,[[x,-8.4],[x,-11]],'#b03418',0.8);dotEye(g,x,-11.4,1.2)}}
function drawPetrel(g,k){const f=Math.sin(k);g.save();g.translate(0,-5);for(const far of [1,0]){g.save();g.translate(far?1:-1,-1);g.scale(1,f<0?-1:1);poly(g,[[-3,0],[-9,-8*Math.abs(f)-1],[-13,-5*Math.abs(f)],[2,1.4]]);fs(g,far?'#23262f':'#3a3f4c',OUT,0.4);g.restore();if(!far)break;
    g.beginPath();g.moveTo(-9,-0.4);g.quadraticCurveTo(-2,-4,5,-2.4);g.quadraticCurveTo(8,-1,5,1.6);g.quadraticCurveTo(-2,3.6,-9,-0.4);g.closePath();fs(g,grad(g,0,-3,0,3,['#4a5060','#2c303c','#1c1f28']),OUT,0.5);ell(g,-5.6,-0.6,1.8,1);g.fillStyle='#fff';g.fill()}
  poly(g,[[6.2,-1.6],[10,-0.2],[6.2,0.4]]);fs(g,'#20222a',OUT,0.35);dotEye(g,4.4,-1.2,0.9);g.restore()}
function drawSheep(g,k,spark){const s=Math.sin(k);legs(g,[-4.4,-1.6,2.4,4.8],s,4.4,'#2c2430',1.2);
  const wool=spark?['#fffbd0','#ffe66a','#e8b020']:['#ffffff','#eceef4','#bcc2d0'];for(const [x,y,r] of [[-5,-7,3.8],[5,-7,3.4],[-2,-10,4],[2.6,-9.8,3.8],[0,-6,4.6]]){ell(g,x,y,r,r*0.92);fs(g,rgrad(g,x-1,y-1.4,r*1.5,wool),OUT,0.45)}ell(g,0,-7.6,5.4,3.4);g.fillStyle=wool[1];g.fill();
  ell(g,8,-9,2.7,3.1,0.2);fs(g,'#3a303e',OUT,0.5);ell(g,6,-11,1.7,0.8,0.5);fs(g,'#3a303e',OUT,0.35);dotEye(g,8.8,-9.8,0.9);
  if(spark){g.strokeStyle='#fff8b0';g.lineWidth=0.7;for(let i=0;i<6;i++){const a=i*TAU/6+k*0.7,r=9;const x=Math.cos(a)*r,y=-8+Math.sin(a)*r*0.8;g.beginPath();g.moveTo(x*0.8,-8+(y+8)*0.8);g.lineTo(x*0.95+1,y);g.lineTo(x*1.05-1,y-0.6);g.lineTo(x*1.3,y*1.02);g.stroke()}}}
function drawHareM(g,leap){const b='#cfd6f4',d='#98a2d0';g.save();if(leap)g.rotate(-0.25);
  if(leap){line(g,[[-4,-5],[-10,-2]],OUT,3);line(g,[[-4,-5],[-10,-2]],d,2);line(g,[[4,-4],[9,-2]],OUT,2.6);line(g,[[4,-4],[9,-2]],b,1.6)}else{ell(g,-3,-1.2,4,1.4);fs(g,d,OUT,0.4);ell(g,4,-0.9,1.8,1);fs(g,b,OUT,0.4)}
  ell(g,-1,-5.4,6,4.4,leap?-0.1:-0.25);fs(g,grad(g,0,-10,0,-1,['#f2f5ff',b,d]),OUT,0.55);ell(g,-7,-5.6,1.7,1.7);fs(g,'#fff',OUT,0.35);
  for(const a of leap?[-1.9,-1.5]:[-0.5,-0.1]){g.save();g.translate(4,-11);g.rotate(a+0.2);ell(g,0,-4.4,1.4,4.6);fs(g,b,OUT,0.45);ell(g,0.1,-4.2,0.6,3.2);g.fillStyle='#f0b8d0';g.fill();g.restore()}
  ell(g,5,-9,3.5,3.1);fs(g,'#e6ebff',OUT,0.5);dotEye(g,6.3,-9.6,1);ell(g,8.3,-8.4,0.6,0.5);g.fillStyle='#e87aa0';g.fill();g.restore()}
function drawCalf(g,k,big){const s=Math.sin(k);ell(g,0,-8,9.5,7);fs(g,rgrad(g,-3,-11,13,['#ffffff','#e8e4ff','#aca4dc']),OUT,0.6);for(const [x,y,r] of [[-4,-6,2.2],[2,-11,1.8],[4,-5,1.5]]){ell(g,x,y,r,r*0.8);g.fillStyle='rgba(120,110,180,.4)';g.fill()}
  for(const x of [-5,-1.6,2.6,5.6]){ell(g,x,-1+Math.sin(k+x)*0.6,1.2,1.5);fs(g,'#7a70b4',OUT,0.4)}
  ell(g,9.5,-9.5,3.6,3.2);fs(g,'#f4f0ff',OUT,0.5);ell(g,11.4,-8.4,2,1.5);fs(g,'#f0c0d8',OUT,0.35);dotEye(g,9.4,-10.6,1);for(const d of [-1.6,1.2]){poly(g,[[9+d,-12.2],[9.2+d*1.6,-15],[10+d,-12.2]]);fs(g,'#ffe9a0',OUT,0.35)}
  g.beginPath();g.moveTo(-9,-9);g.quadraticCurveTo(-14,-12+s*2,-13,-5+s);g.strokeStyle=OUT;g.lineWidth=1.3;g.stroke();g.strokeStyle='#cfc8f4';g.lineWidth=0.7;g.stroke();
  if(big){g.strokeStyle='#ffe9a0';g.lineWidth=0.7;g.beginPath();g.arc(7,-4.4,1.4,0,TAU);g.stroke()}}
function drawClock(g,k,wound){const s=wound?0:Math.sin(k),j=wound?Math.sin(k*3)*0.6:0;g.save();g.translate(j,0);for(const [x,d] of [[-2.6,s],[2.6,-s]]){rrect(g,x-1.8+d*1.2,-2.6-Math.max(0,d),3.8,2.4,0.8);fs(g,'#5a3a24',OUT,0.4)}
  rrect(g,-5.2,-10.4,10.4,8.2,2);fs(g,grad(g,0,-10,0,-2,['#e05a4a','#b8342c','#7c1c1c']),OUT,0.6);ell(g,0,-6.2,2.2,2.2);fs(g,'#fff4d0',OUT,0.4);line(g,[[0,-6.2],[Math.sin(k)*1.5,-6.2-Math.cos(k)*1.5]],OUT,0.5);
  ell(g,0.8,-12.4,4,3.4);fs(g,grad(g,0,-16,0,-9,['#a8c070','#7a9448','#566a30']),OUT,0.5);ell(g,4.6,-11.8,1.9,1.4);fs(g,'#c89a6a',OUT,0.4);dotEye(g,2,-13.4,1);poly(g,[[-3,-14],[-1,-18],[1.6,-15.2]]);fs(g,'#d8a838',OUT,0.4);
  g.save();g.translate(-6.4,-7);g.rotate(wound?k*2:k*0.5);for(const d of [-1,1]){ell(g,0,d*2,1.2,1.7);fs(g,'#f0c850',OUT,0.4)}g.restore();g.restore()}
function drawKettle(g,k,hot){const j=hot?Math.sin(k*3)*0.5:0;ell(g,0,-0.8,6.6,1.3);fs(g,'#4a2a1a',OUT,0.4);ell(g,0,-6,7,5.4);fs(g,grad(g,-6,-10,6,0,hot?['#ffb070','#e0602c','#8a2a12']:['#f0b878','#c07a3c','#7a4418']),OUT,0.6);
  g.beginPath();g.moveTo(5.6,-7);g.quadraticCurveTo(9,-7,9.4,-11.4);g.lineTo(11,-11);g.quadraticCurveTo(11,-4.6,6,-3.6);g.closePath();fs(g,hot?'#e0602c':'#c07a3c',OUT,0.5);
  g.save();g.translate(0,j-(hot?1:0));ell(g,0,-11,4.6,1.3);fs(g,'#d89a58',OUT,0.45);ell(g,0,-12.8,1.1,1.1);fs(g,'#4a2a1a',OUT,0.4);g.restore();
  g.beginPath();g.arc(-1,-10,6.4,Math.PI*1.05,Math.PI*1.75);g.strokeStyle=OUT;g.lineWidth=1.5;g.stroke();for(const x of [-2.4,1.6])dotEye(g,x,-6.8,1.1);g.beginPath();g.arc(-0.3,-4.4,1.6,hot?Math.PI:0,hot?0:Math.PI);g.strokeStyle=OUT;g.lineWidth=0.6;g.stroke()}

/* ---------- the surprises ---------- */
function drawButterfly(g,k){const f=0.35+0.65*Math.abs(Math.cos(k));for(const s of [-1,1]){ell(g,s*4.6*f,-9.6,4.4*f,4.6,s*0.4);fs(g,grad(g,0,-14,s*9*f,-5,['#ffb0d8','#e8488a']),OUT,0.5);ell(g,s*3.6*f,-4.2,3*f,3.2,s*-0.4);fs(g,'#ffd060',OUT,0.45);ell(g,s*5*f,-10,1.5*f,1.6);g.fillStyle='#fff';g.fill()}
  ell(g,0,-7,1.1,5);fs(g,'#3a2430',OUT,0.3);for(const s of [-1,1])line(g,[[0,-11.6],[s*2.4,-15]],OUT,0.5)}
function drawBalloon(g){g.save();g.translate(0,-2);for(const x of [-9,9])line(g,[[x,0],[x*1.6,-42]],'#6a4c30',0.6);ell(g,0,-62,27,29);fs(g,grad(g,-27,0,27,0,['#c8202c','#ef2b2d','#f46a5c','#c8202c']),OUT,0.9);
  g.save();ell(g,0,-62,27,29);g.clip();g.fillStyle='#fff';g.fillRect(-12,-95,9,70);g.fillRect(-30,-66,60,9);g.fillStyle='#1d4ba8';g.fillRect(-9.6,-95,4.2,70);g.fillRect(-30,-63.6,60,4.2);g.restore();g.restore();
  rrect(g,-23,-3,46,5,1.4);fs(g,'#e0b070',OUT,0.6);rrect(g,-18,1,36,9,2.4);fs(g,grad(g,0,1,0,10,['#c89050','#8a5a2c']),OUT,0.7);for(let x=-14;x<18;x+=5)line(g,[[x,2.6],[x,9]],'rgba(70,40,20,.5)',0.6)}
function drawHand(g,close){ell(g,0,2,22,9);fs(g,grad(g,0,-8,0,10,['#8a9a6a','#5c6c44']),OUT,0.8);for(const [x,h] of [[-14,17],[-5,21],[5,21],[14,16]]){const a=close?-x*0.02:x*0.02;g.save();g.translate(x,-4);g.rotate(a);rrect(g,-4,-h,8,h+4,3.8);fs(g,grad(g,-4,0,4,0,['#a0b07c','#74845a']),OUT,0.7);ell(g,0,-h+3,2.4,1.8);g.fillStyle='#e0d8b0';g.fill();g.restore()}
  for(const [x,y] of [[-10,0],[3,2],[12,-1]]){ell(g,x,y,2,1.2);g.fillStyle='#4a7a34';g.fill()}}
function drawBarrow(g,k){rrect(g,-17,-13,34,8,2);fs(g,grad(g,0,-13,0,-5,['#b8803c','#7c4f20']),OUT,0.7);for(let x=-12;x<17;x+=6)line(g,[[x,-12.4],[x,-5.6]],'rgba(60,34,12,.5)',0.6);for(const x of [-10,10]){ell(g,x,-4.4,4.8,4.8);fs(g,'#5a3a1c',OUT,0.7);for(let i=0;i<3;i++){const a=k+i*TAU/6;line(g,[[x-Math.cos(a)*4,-4.4-Math.sin(a)*4],[x+Math.cos(a)*4,-4.4+Math.sin(a)*4]],'#d0a060',0.8)}}
  ell(g,17,-12,2.6,2.6);fs(g,rgrad(g,17,-12,3,['#fff6b0','#ffc040']),OUT,0.4)}
function drawWhale(g,k){const s=Math.sin(k)*2;g.beginPath();g.moveTo(-40,-6);g.quadraticCurveTo(-30,-1,-24,-1);g.lineTo(26,-1);g.quadraticCurveTo(42,2,40,16);g.quadraticCurveTo(36,30,8,30);g.quadraticCurveTo(-18,30,-34,10);g.quadraticCurveTo(-46,6+s,-52,-2+s);g.quadraticCurveTo(-48,-10+s,-40,-6);g.closePath();fs(g,grad(g,0,-4,0,30,['#4a78a8','#2c5480','#dfe9f2']),OUT,0.9);
  for(let i=0;i<5;i++){g.beginPath();g.moveTo(14+i*4,27-i*1.6);g.quadraticCurveTo(22+i*4,24-i*2,34+i,19-i);g.strokeStyle='rgba(40,70,100,.5)';g.lineWidth=0.6;g.stroke()}dotEye(g,28,10,1.8);g.beginPath();g.moveTo(39,15);g.quadraticCurveTo(30,21,20,17);g.strokeStyle=OUT;g.lineWidth=0.8;g.stroke();
  const h=10+Math.sin(k)*3;for(const d of [-1,1]){g.beginPath();g.moveTo(18,-1);g.quadraticCurveTo(18+d*2,-h,18+d*8,-h+5);g.strokeStyle='rgba(210,240,255,.9)';g.lineWidth=1.7;g.stroke()}}
function drawShip(g,k){const r=Math.sin(k)*0.03;g.save();g.rotate(r);line(g,[[0,-8],[0,-52]],OUT,2.4);line(g,[[0,-8],[0,-52]],'#a87840',1.4);g.beginPath();g.moveTo(-17,-48);g.lineTo(17,-48);g.quadraticCurveTo(23,-32,17,-18);g.lineTo(-17,-18);g.quadraticCurveTo(-11,-32,-17,-48);g.closePath();fs(g,'#f6efe0',OUT,0.8);g.save();g.clip();g.fillStyle='#c8202c';for(const x of [-14,-2,10])g.fillRect(x,-49,6,32);g.restore();g.restore();
  g.save();g.rotate(r);g.beginPath();g.moveTo(-34,-22);g.quadraticCurveTo(-33,-12,-24,-11);g.lineTo(24,-11);g.quadraticCurveTo(33,-12,34,-24);g.quadraticCurveTo(39,-26,41,-22);g.quadraticCurveTo(38,-2,20,0);g.lineTo(-20,0);g.quadraticCurveTo(-37,-2,-38,-20);g.closePath();fs(g,grad(g,0,-14,0,0,['#b07a3a','#7a4c1e','#4c2c10']),OUT,0.9);
  line(g,[[-30,-6.4],[30,-6.4]],'rgba(50,26,8,.5)',0.7);['#e8b830','#c8202c','#2a5aa8','#f0ece0','#e8b830','#c8202c'].forEach((c,i)=>{ell(g,-20+i*8,-9,3.4,3.4);fs(g,c,OUT,0.5);ell(g,-20+i*8,-9,1,1);g.fillStyle='#d8dce0';g.fill()});dotEye(g,38,-22,1);g.restore()}
function drawSerpent(g,k){const top=x=>-11+Math.sin(x*0.16+k)*4;g.beginPath();g.moveTo(-48,-4);for(let x=-46;x<=22;x+=2)g.lineTo(x,top(x));g.quadraticCurveTo(27,-34,34,-35);g.quadraticCurveTo(46,-36,46,-29);g.quadraticCurveTo(40,-25,36,-25);g.quadraticCurveTo(33,-8,24,0);for(let x=22;x>=-40;x-=2)g.lineTo(x,top(x)+9);g.closePath();fs(g,grad(g,0,-34,0,4,['#4ad0b0','#259a8c','#f0e6a0']),OUT,0.9);
  for(let x=-40;x<22;x+=7){poly(g,[[x,top(x)],[x+3,top(x+3)-5],[x+6,top(x+6)]]);fs(g,'#ff9a5a',OUT,0.5)}poly(g,[[30,-34],[27,-42],[34,-36]]);fs(g,'#ff9a5a',OUT,0.5);dotEye(g,38,-32,1.7);g.beginPath();g.moveTo(45,-28);g.quadraticCurveTo(40,-27,38,-28.4);g.strokeStyle=OUT;g.lineWidth=0.7;g.stroke()}
function drawOwl(g,k){const f=Math.sin(k);for(const s of [-1,1]){g.beginPath();g.moveTo(s*6,-20);g.quadraticCurveTo(s*22,-26-f*12,s*34,-14-f*14);g.quadraticCurveTo(s*24,-10-f*4,s*6,-10);g.closePath();fs(g,grad(g,0,-30,0,-6,['#b08a5c','#7a5632']),OUT,0.7);for(let i=1;i<4;i++)line(g,[[s*(6+i*7),-18-f*i*3],[s*(8+i*7),-12-f*i*3]],'rgba(60,36,16,.5)',0.6)}
  ell(g,0,-13,10,12);fs(g,grad(g,0,-25,0,0,['#c09a6a','#8a643c']),OUT,0.8);ell(g,0,-9,6.4,7.4);g.fillStyle='#ecdcb8';g.fill();for(const [x,y] of [[-3,-11],[0,-9],[3,-11],[-2,-6],[2,-6]])line(g,[[x-1,y],[x,y+1.2],[x+1,y]],'#a88050',0.6);
  ell(g,2,-23,9,7.6);fs(g,'#b08a5c',OUT,0.7);for(const x of [-2,6]){ell(g,x,-23,3.8,3.8);fs(g,'#f4e8cc',OUT,0.4);ell(g,x+0.4,-23,2,2.2);fs(g,'#ffb020',OUT,0.3);ell(g,x+0.6,-23,1,1.3);g.fillStyle=OUT;g.fill()}poly(g,[[1,-21.6],[3.4,-21.6],[2.2,-18.4]]);fs(g,'#e8a030',OUT,0.4);for(const s of [-1,1]){poly(g,[[2+s*5,-28],[2+s*9,-34],[2+s*8.4,-26.6]]);fs(g,'#8a643c',OUT,0.4)}}
function drawNisse(g,k){const s=Math.sin(k);for(const [x,d] of [[-2,s],[2,-s]]){rrect(g,x-1.6+d,-2.6-Math.max(0,d),3.4,2.6,0.8);fs(g,'#4a2c18',OUT,0.4)}rrect(g,-4.4,-10,8.8,8,2.6);fs(g,grad(g,0,-10,0,-2,['#8a8f9c','#5c616e']),OUT,0.55);rrect(g,-4.4,-5,8.8,1.4,0.4);g.fillStyle='#3a2414';g.fill();
  ell(g,1,-12.4,3.6,3.2);fs(g,'#f6c9a0',OUT,0.45);g.beginPath();g.moveTo(-2.6,-12);g.quadraticCurveTo(-1.6,-5,2,-4.6);g.quadraticCurveTo(5,-7,4.6,-11.6);g.quadraticCurveTo(1,-9.6,-2.6,-12);g.closePath();fs(g,'#fff',OUT,0.45);ell(g,4.2,-12,1.1,0.9);fs(g,'#ee9a7c',OUT,0.3);dotEye(g,2.2,-13.2,0.7);
  g.beginPath();g.moveTo(-3.4,-14);g.quadraticCurveTo(-2,-20,-4.4+s*0.6,-24);g.quadraticCurveTo(3,-20,4.8,-14.2);g.closePath();fs(g,grad(g,0,-24,0,-14,['#ff5a4c','#c8202c']),OUT,0.5);ell(g,-4.4+s*0.6,-24,1.2,1.2);g.fillStyle='#fff';g.fill();line(g,[[4,-8],[8,-9]],OUT,1.7);rrect(g,6.6,-10,3.4,4.4,0.8);fs(g,rgrad(g,8.3,-7.8,3,['#fffbd0','#ffc040']),OUT,0.4)}
function drawDeer(g,k,gold){const s=Math.sin(k),c=gold?['#fff0a0','#f0c030','#b07c10']:['#c09468','#8e6238','#5e3c1e'],d=c[2];legs(g,[-12,-9,9,12],s*1.7,12,d,2.2);
  ell(g,0,-18,16,8);fs(g,grad(g,0,-26,0,-10,c),OUT,0.8);if(gold){g.beginPath();g.moveTo(-15,-20);g.quadraticCurveTo(-26,-18+s*2,-22,-6+s*2);g.quadraticCurveTo(-18,-12,-13,-15);g.closePath();fs(g,'#fffbe0',OUT,0.6)}else{ell(g,-15.6,-20,2.6,2);fs(g,'#f4ead8',OUT,0.5)}
  g.beginPath();g.moveTo(9,-22);g.quadraticCurveTo(15,-32,19,-35);g.lineTo(25,-31);g.quadraticCurveTo(21,-24,16,-13);g.closePath();fs(g,grad(g,10,-30,22,-14,gold?c:['#f4ead8','#d8c8a8','#b09870']),OUT,0.7);ell(g,23,-33.6,6,3.7,0.35);fs(g,c[0],OUT,0.6);dotEye(g,21.6,-35,1.1);ell(g,28,-31.6,1.5,1.3);fs(g,gold?'#b07c10':'#e03030',OUT,0.35);
  if(gold){g.beginPath();g.moveTo(8,-24);g.quadraticCurveTo(12,-38,20,-39);g.quadraticCurveTo(17,-30,12,-21);g.closePath();fs(g,'#fffbe0',OUT,0.5)}else for(const a of [[[18,-37],[12,-46],[10,-54]],[[14,-43],[7,-46]],[[20,-37],[22,-47],[27,-53]],[[22,-45],[28,-46]]]){line(g,a,OUT,2.3);line(g,a,'#e0cca0',1.3)}
  rrect(g,-7,-27,13,5,2);fs(g,gold?'#c8202c':'#1d4ba8',OUT,0.6);line(g,[[-7,-23.4],[6,-23.4]],'#fff',0.8)}
function drawPolarBear(g,up){const c=['#ffffff','#e6eef6','#b4c6d8'];for(const x of [-9,7]){rrect(g,x-4,-9,8,9,3);fs(g,c[2],OUT,0.6)}ell(g,0,-17,16,12);fs(g,grad(g,0,-29,0,-5,c),OUT,0.8);for(const s of [-1,1]){g.save();g.translate(s*11,-24);g.rotate(up?s*0.25:s*0.8);rrect(g,-3.6,-14,7.2,16,3.6);fs(g,c[1],OUT,0.6);g.restore()}
  ell(g,0,-32,8.4,7.4);fs(g,c[0],OUT,0.7);for(const s of [-1,1]){ell(g,s*6.4,-38,2.4,2.2);fs(g,c[1],OUT,0.5);ell(g,s*3,-33.6,0.9,1.1);g.fillStyle=OUT;g.fill()}ell(g,0,-29.6,3.8,3);fs(g,c[1],OUT,0.4);ell(g,0,-31,1.5,1.1);g.fillStyle=OUT;g.fill()}
function drawHen(g,k){const s=Math.sin(k);for(const [x,d] of [[-1.6,s],[1.6,-s]])line(g,[[x,-4],[x+d*1.6,-0.3]],'#e09020',1);ell(g,-0.6,-7.6,6,5);fs(g,rgrad(g,-2,-10,9,['#fffbd0','#ffd040','#d09010']),OUT,0.6);poly(g,[[-5,-9],[-10.4,-14],[-8.6,-7]]);fs(g,'#ffe070',OUT,0.5);ell(g,-1.6,-7.4,3.2,2.3,-0.2);fs(g,'#f0b828',OUT,0.4);ell(g,5,-12,2.9,2.9);fs(g,'#ffe070',OUT,0.5);poly(g,[[7.4,-12.6],[10.4,-11.6],[7.4,-10.8]]);fs(g,'#f07020',OUT,0.35);for(const x of [3.8,5.2]){ell(g,x,-15.2,1,1.2);fs(g,'#e02c2c',OUT,0.3)}dotEye(g,5.8,-12.6,0.9)}
function drawWind(g,blow){for(const [x,y,r] of [[-14,-14,9],[-4,-20,11],[8,-17,10],[0,-10,13]]){ell(g,x,y,r,r*0.85);fs(g,rgrad(g,x-3,y-4,r*1.3,['#ffffff','#d4e0f0','#98aac4']),OUT,0.6)}ell(g,-1,-14,14,8);g.fillStyle='#e2eaf6';g.fill();for(const x of [2,10]){if(blow)line(g,[[x-2,-19],[x+2,-17.6]],OUT,1);else dotEye(g,x,-18,1.5)}for(const x of [-2,13]){ell(g,x,-12.4,blow?3.4:2.4,blow?2.8:1.8);g.fillStyle='rgba(240,130,150,.6)';g.fill()}ell(g,7,-10.6,blow?2.6:1.6,blow?2.2:0.8);g.fillStyle=OUT;g.fill();
  if(blow)for(const d of [-4,0,4]){g.beginPath();g.moveTo(12,-11+d*0.4);g.quadraticCurveTo(20,-13+d,28,-11+d*1.6);g.strokeStyle='rgba(255,255,255,.9)';g.lineWidth=1;g.stroke()}}
function drawComet(g,k){for(let i=8;i>0;i--){const r=9-i*0.7;ell(g,-i*5,-8+Math.sin(k+i)*1.6,r*1.3,r*0.7);g.fillStyle=['rgba(255,120,60,.30)','rgba(255,200,80,.35)','rgba(120,220,255,.30)'][i%3];g.fill()}const p=[];for(let i=0;i<10;i++){const a=-Math.PI/2+i*TAU/10+Math.sin(k)*0.1,r=i%2?5:11;p.push([Math.cos(a)*r+2,-9+Math.sin(a)*r])}poly(g,p);fs(g,rgrad(g,0,-11,14,['#fffef0','#ffe26a','#f0a020']),OUT,0.8);for(const x of [0.4,4.4])dotEye(g,x,-9.6,1.1);g.beginPath();g.arc(2.4,-7.6,1.8,0.2,Math.PI-0.2);g.strokeStyle=OUT;g.lineWidth=0.6;g.stroke()}
function drawMoonCow(g,k){g.save();g.translate(0,18);g.scale(2.5,1.35);drawCalf(g,k,1);g.restore()}
function drawCrane(g){line(g,[[0,-130],[0,-8]],OUT,2.4);line(g,[[0,-130],[0,-8]],'#b8c0cc',1.2);for(const x of [-22,22])line(g,[[0,-18],[x,0]],'#8a929e',1);ell(g,0,-18,4,4);fs(g,'#e8b830',OUT,0.6);rrect(g,-25,-1,50,7,1.4);fs(g,grad(g,0,-1,0,6,['#e8b830','#a87c10']),OUT,0.8);g.save();rrect(g,-25,-1,50,7,1.4);g.clip();g.fillStyle='#2a2420';for(let x=-28;x<26;x+=9){poly(g,[[x,6],[x+4,-1],[x+8,-1],[x+4,6]]);g.fill()}g.restore()}

/* ---------- out of the classics: the thunder drum, the gjenganger and the rowan ring ---------- */
function drawDrum(g){rrect(g,-7.6,-15.6,15.2,15.2,2.6);fs(g,grad(g,0,-16,0,0,['#e0483a','#b02a24','#701414']),OUT,0.8);
  for(let i=0;i<4;i++){const x=-6+i*4;line(g,[[x,-12.4],[x+2,-3.4],[x+4>6.4?6:x+4,-12.4]],'#f2dca0',0.7)}
  for(const y of [-15.4,-3.6]){rrect(g,-7.8,y,15.6,3,1.2);fs(g,grad(g,0,y,0,y+3,['#ffe9a0','#c8921c']),OUT,0.5)}
  ell(g,0,-8,4.3,4.3);fs(g,'#fff6dc',OUT,0.5);poly(g,[[1,-11.4],[-2.4,-7.4],[-0.3,-7.4],[-1.1,-4.6],[2.4,-8.8],[0.4,-8.8]]);fs(g,'#2c5ad0',OUT,0.35)}
function drawShade(g,k,shy){const s=Math.sin(k);g.beginPath();g.moveTo(-7,-7);g.quadraticCurveTo(-7,-16.6,0.6,-16.6);g.quadraticCurveTo(8,-16.6,8,-7.6);g.lineTo(8,-1.6+s);
  g.quadraticCurveTo(6,-3.6,4.4,-0.8-s);g.quadraticCurveTo(2.4,-3.4,0.6,-0.6+s);g.quadraticCurveTo(-1.4,-3.2,-3.4,-0.8-s);g.quadraticCurveTo(-7,0,-11,-2.6+s*1.6);g.quadraticCurveTo(-7.4,-4,-7,-7);g.closePath();
  fs(g,grad(g,0,-17,0,0,shy?['#e6f2f8','#b8d0e0','#86a4bc']:['#ffffff','#dcecf6','#9cbcd4']),OUT,0.7);
  if(shy){for(const x of [0.4,5]){ell(g,x,-9.8,2.3,2.7,x>2?-0.3:0.3);fs(g,'#f4fafe',OUT,0.5)}for(const x of [-0.4,0.8,4.6,5.8])line(g,[[x,-11.6],[x,-9.8]],'rgba(28,16,48,.45)',0.4);ell(g,2.8,-5.4,1,0.6);g.fillStyle=OUT;g.fill()}
  else{for(const x of [1.2,5.4]){ell(g,x,-11,1.3,1.9);g.fillStyle=OUT;g.fill();ell(g,x+0.3,-11.4,0.5,0.6);g.fillStyle='#8af0ff';g.fill()}
    line(g,[[-0.6,-14],[2.2,-13]],OUT,0.7);line(g,[[4.6,-13],[7,-14]],OUT,0.7);ell(g,3.2,-6.4,3,2.4);fs(g,'#3a1c4c',OUT,0.5);for(const x of [1.6,4.4]){poly(g,[[x-0.8,-8.2],[x+0.8,-8.2],[x,-6.4]]);g.fillStyle='#fff';g.fill()}}}
function drawRowanRing(g,k){const w=Math.max(0.14,Math.abs(Math.cos(k)));g.save();g.scale(w,1);ell(g,0,0,11,14);g.strokeStyle=OUT;g.lineWidth=4.4;g.stroke();g.strokeStyle='#d8322c';g.lineWidth=3;g.stroke();
  for(let i=0;i<10;i++){const a=i*TAU/10;ell(g,Math.cos(a)*11,Math.sin(a)*14,1.9,1.9);fs(g,i%5===2?'#5aa03c':rgrad(g,Math.cos(a)*11-0.5,Math.sin(a)*14-0.6,2.4,['#ff9a80','#e02c24']),OUT,0.35)}g.restore()}
function drawRowanBerry(g,k){const s=Math.sin(k)*0.6;g.save();g.rotate(s*0.12);line(g,[[0,-6],[-2.6,0]],'#6a4a20',0.8);line(g,[[0,-6],[2.8,0.4]],'#6a4a20',0.8);line(g,[[0,-6],[0,2]],'#6a4a20',0.8);ell(g,3,-5.6,3,1.4,-0.4);fs(g,'#5aa03c',OUT,0.4);
  for(const [x,y] of [[-2.8,1],[3,1.2],[0,3.4]]){ell(g,x,y,2.8,2.8);fs(g,rgrad(g,x-0.8,y-1,3.4,['#ffb09a','#f03a2c','#b01818']),OUT,0.5)}g.restore()}

function drawFiddle(g){rrect(g,-7.7,-15.7,15.4,15.4,2.6);fs(g,grad(g,0,-16,0,0,['#fff3cf','#f0c878','#c08a3c']),OUT,0.8);rrect(g,-6,-14,12,12,1.6);g.strokeStyle='rgba(120,70,20,.55)';g.lineWidth=0.6;g.stroke();
  for(const [x,y] of [[-6,-14],[6,-14],[-6,-2],[6,-2]]){ell(g,x*0.9,y+(y<-8?0.6:-0.6),0.7,0.7);g.fillStyle='#8a5a20';g.fill()}
  line(g,[[-2.2,-5.2],[-2.2,-12],[3.6,-13],[3.6,-6.2]],OUT,1.3);line(g,[[-2.2,-11.4],[3.6,-12.4]],OUT,1.6);for(const [x,y] of [[-3.6,-5],[2.2,-6]]){ell(g,x,y,2,1.5,-0.3);g.fillStyle='#b01c28';g.fill();g.strokeStyle=OUT;g.lineWidth=0.4;g.stroke()}}
/* ---------- Bukken the goat, Garm on his chain, and the powder kegs ---------- */
function drawGoat(g,k,mode){const s=mode==='walk'?Math.sin(k):0,j=mode==='jump',b=mode==='bite',W=['#ffffff','#ece6da','#b9ad98'];
  for(const [x,d,far] of [[-6,-s,1],[5,s,1],[-7.4,s,0],[6.4,-s,0]]){const fx=x+(j?(x<0?-4:4):d*2.4),fy=j?-1.6:-0.4-Math.max(0,d)*1.2;line(g,[[x,-6],[fx,fy]],OUT,3);line(g,[[x,-6],[fx,fy-0.6]],far?W[2]:W[1],1.9);ell(g,fx+0.3,fy,1.6,1);fs(g,'#4a3a30',OUT,0.35)}
  poly(g,[[-10,-11],[-14,-15.4+s*0.6],[-11.4,-9]]);fs(g,W[0],OUT,0.5);
  g.beginPath();g.moveTo(-10.6,-9);g.quadraticCurveTo(-10,-13.4,-3,-12.6);g.lineTo(6,-13);g.quadraticCurveTo(10.6,-12,9.6,-7.4);g.quadraticCurveTo(7,-3.6,0,-4);g.quadraticCurveTo(-10,-3.4,-10.6,-9);g.closePath();fs(g,grad(g,0,-13,0,-3.6,W),OUT,0.7);
  for(const x of [-7,-2.6,1.8]){poly(g,[[x,-5.4],[x+1.6,-2.4],[x+3.2,-5.2]]);g.fillStyle=W[1];g.fill()}
  g.save();rrect(g,-6.4,-13.8,10,5.6,1.8);fs(g,'#c8202c',OUT,0.6);line(g,[[-5.6,-9.6],[3,-9.6]],'#ffe066',0.9);g.restore();
  const hx=b?14.6:12,hy=b?-13:-16.4;g.beginPath();g.moveTo(5.6,-12.4);g.lineTo(hx-2,hy-1.6);g.lineTo(hx+1.4,hy+3);g.lineTo(9.6,-7);g.closePath();fs(g,W[1],OUT,0.6);
  for(const d of [0,1.6]){g.beginPath();g.moveTo(hx-1.4+d,hy-2.6);g.quadraticCurveTo(hx-2+d,hy-8.4,hx-7.4+d,hy-8);g.quadraticCurveTo(hx-4+d,hy-6,hx-3.4+d,hy-2);g.closePath();fs(g,d?'#d8b070':'#a8804a',OUT,0.45)}
  ell(g,hx-3.6,hy+0.4,2.6,1.1,0.5);fs(g,W[2],OUT,0.4);
  ell(g,hx+0.6,hy,3.9,2.9,0.35);fs(g,grad(g,0,hy-3,0,hy+3,W),OUT,0.6);
  if(b){poly(g,[[hx+1,hy+0.6],[hx+7.4,hy-1.2],[hx+7,hy+3.8],[hx+1,hy+2.6]]);fs(g,'#8a2230',OUT,0.5);g.beginPath();g.moveTo(hx+2,hy+1.8);g.quadraticCurveTo(hx+7,hy+0.4,hx+10.6,hy+2.6);g.quadraticCurveTo(hx+7,hy+3.4,hx+2,hy+2.8);g.closePath();fs(g,'#f07a90',OUT,0.4)}
  else{ell(g,hx+3.6,hy+1.2,1.8,1.5);fs(g,'#e8b8a8',OUT,0.4);line(g,[[hx+2.4,hy+2.2],[hx+4.6,hy+2]],OUT,0.4)}
  poly(g,[[hx,hy+2.4],[hx+0.2,hy+6.8+s*0.4],[hx+2.4,hy+2.8]]);fs(g,W[0],OUT,0.45);dotEye(g,hx+0.9,hy-0.8,1.1);ell(g,hx-2.4,hy+5.2,1.5,1.5);fs(g,'#ffcf40',OUT,0.45)}
function drawGarm(g,k,mode){const s=Math.sin(k),a=mode==='lunge',w=mode==='warn',j=w?Math.sin(k*3)*0.5:0,c=['#6a7086','#3c4056','#1e2032'];g.save();g.translate(j,0);
  for(const [x,d] of [[-6,s],[-2.6,-s],[4,s],[7,-s]])rrect(g,x-1.8+(a?(x<0?-3:3):d*1.2),-3.4-(a?0:Math.max(0,d)),3.8,3.4,1.2),fs(g,c[1],OUT,0.5);
  poly(g,[[-9,-9],[-15,-14-s],[-9.6,-5]]);fs(g,c[1],OUT,0.55);ell(g,-1.4,-8.6,9.4,6.8);fs(g,grad(g,0,-16,0,-1,c),OUT,0.8);
  for(let i=0;i<4;i++){const x=-7.4+i*3.4;poly(g,[[x,-14.2+Math.abs(i-1.5)*0.7],[x+0.4,-18+Math.abs(i-1.5)],[x+3,-14.4+Math.abs(i-1.5)*0.5]]);fs(g,c[1],OUT,0.45)}
  g.save();g.translate(6.4,-11);ell(g,0,0,6.4,5.8);fs(g,grad(g,0,-6,0,6,c),OUT,0.8);for(const x of [-3.4,1.4]){poly(g,[[x-1.6,-4.4],[x-0.6,-9.6],[x+2.4,-4.8]]);fs(g,c[1],OUT,0.5)}
  const o=a?4:w?2.6:1.2;g.beginPath();g.moveTo(0,0.6);g.lineTo(9.4,-0.8);g.lineTo(8.6,0.8+o);g.lineTo(1,2.4+o);g.closePath();fs(g,'#7a1824',OUT,0.6);for(const x of [2,4.6,7.2]){poly(g,[[x-0.9,0.4],[x+0.9,0.2],[x,2]]);g.fillStyle='#fff';g.fill();poly(g,[[x-0.8,1.8+o],[x+0.8,1.6+o],[x,0.4+o]]);g.fill()}
  ell(g,8.4,-1.6,1.5,1.2);g.fillStyle=OUT;g.fill();ell(g,1.8,-2.6,1.9,1.7);fs(g,w||a?'#ff4030':'#ffc840',OUT,0.4);ell(g,2.4,-2.5,0.7,1.1);g.fillStyle=OUT;g.fill();line(g,[[-0.6,-5.2],[3.6,-3.8]],OUT,0.9);g.restore();
  rrect(g,-0.6,-13.4,3,9.4,1.2);fs(g,'#c89a30',OUT,0.5);g.restore()}
function drawPost(g){rrect(g,-3.4,-17,6.8,17,1.8);fs(g,grad(g,-3,0,3,0,['#b8803c','#8a5a28','#5c3814']),OUT,0.7);ell(g,0,-16.6,3.4,1.5);fs(g,'#e0b070',OUT,0.5);for(const y of [-12,-5])line(g,[[-1.6,y],[1.4,y+2.4]],'rgba(60,34,12,.5)',0.5);ell(g,0,-8.6,2.2,2.2);g.strokeStyle=OUT;g.lineWidth=1.7;g.stroke();g.strokeStyle='#c8ced8';g.lineWidth=0.9;g.stroke()}
function drawLink(g){ell(g,0,0,2.3,1.7);g.strokeStyle=OUT;g.lineWidth=1.9;g.stroke();g.strokeStyle='#c8ced8';g.lineWidth=1;g.stroke()}
function drawKeg(g,k,lit,hot){const s=lit?0:Math.sin(k),c=hot?['#ffd0a0','#ff6a3c','#b02010']:['#d09a54','#9a6430','#5e3816'];
  for(const [x,d] of [[-2.8,s],[2.8,-s]]){rrect(g,x-2+d*1.3,-2.6-Math.max(0,d),4.4,2.6,1);fs(g,'#3a2418',OUT,0.45)}
  g.beginPath();g.moveTo(-5,-14);g.quadraticCurveTo(-8.6,-8,-5,-2);g.lineTo(5,-2);g.quadraticCurveTo(8.6,-8,5,-14);g.closePath();fs(g,grad(g,-7,0,7,0,[c[1],c[0],c[2]]),OUT,0.7);
  for(const [y,x] of [[-11.8,6],[-4.6,6]]){rrect(g,-x,y,2*x,1.7,0.6);fs(g,'#8a93a4',OUT,0.4)}
  for(const x of [0,4]){ell(g,x,-8.8,1.5,1.9);fs(g,'#fff',OUT,0.4);ell(g,x+0.4,-8.6,0.7,1.1);g.fillStyle=OUT;g.fill()}line(g,[[-1.6,-11],[1,-10.4]],OUT,0.6);line(g,[[3.2,-10.4],[5.6,-11]],OUT,0.6);
  g.beginPath();g.moveTo(0,-14);g.quadraticCurveTo(0.6,-18,4,-17.4);g.strokeStyle=OUT;g.lineWidth=1.5;g.stroke();g.strokeStyle='#e8d8b0';g.lineWidth=0.8;g.stroke();
  if(lit){const p=[];for(let i=0;i<10;i++){const a=i*TAU/10+k,r=i%2?1.5:3.6;p.push([4.4+Math.cos(a)*r,-17.6+Math.sin(a)*r])}poly(g,p);fs(g,'#ffe860','#f06018',0.6)}}

function drawThrower(g,k,arm){const s=Math.sin(k),c=['#a8c070','#7a9448','#4e6230'];for(const [x,d] of [[-3,s],[3,-s]]){rrect(g,x-2.4+d*1.2,-3-Math.max(0,d),5.2,3,1.2);fs(g,'#4a3a24',OUT,0.45)}
  line(g,[[-5,-9],[-8.4,arm?-6:-5+s]],OUT,3.6);line(g,[[-5,-9],[-8.4,arm?-6:-5+s]],c[1],2.4);
  rrect(g,-6,-13.4,12,11,4);fs(g,grad(g,0,-13,0,-3,c),OUT,0.7);rrect(g,-6.2,-7,12.4,4.6,1.4);fs(g,'#8a5a34',OUT,0.5);g.fillStyle='#ffd040';g.fillRect(-1,-6.6,2.4,1.6);
  ell(g,1,-16.4,6,5);fs(g,grad(g,0,-22,0,-11,c),OUT,0.7);ell(g,-4.6,-17,2,2.8,-0.4);fs(g,c[1],OUT,0.45);ell(g,6.4,-15.4,3.3,2.5);fs(g,'#c89a6a',OUT,0.5);for(const x of [1.4]){dotEye(g,x+1,-18,1.4)}line(g,[[0,-20.4],[4.4,-19.2]],OUT,0.9);
  poly(g,[[1.4,-13.6],[3.2,-13.4],[2.2,-15.4]]);g.fillStyle='#fff';g.fill();for(const [x,a] of [[-2,-5],[0.6,-6],[3,-5]])line(g,[[x,-20.6],[x-1.4,-20.4+a*0.7]],'#3a2a18',1.2);
  const ax=arm?3:8.4,ay=arm?-22:-6-s;line(g,[[5,-10],[ax,ay]],OUT,3.6);line(g,[[5,-10],[ax,ay]],c[1],2.4);if(arm){g.save();g.translate(ax,ay-2);drawStone(g,0);g.restore()}}
function drawStone(g,k){g.save();g.rotate(k);poly(g,[[-4,-1],[-2,-4],[2.4,-3.6],[4.2,0],[2,3.8],[-2.6,3.2]]);fs(g,grad(g,0,-4,0,4,['#c4ccd4','#8c96a2','#566070']),OUT,0.6);line(g,[[-1.6,-1.6],[0.6,0.4],[0,2]],'rgba(40,46,60,.6)',0.5);g.restore()}

function drawBoards(g,i){fs(g,'#000',OUT,0);g.fillStyle=OUT;g.fillRect(-16,-16,32,16);
  for(const x of [-15.4,-7.6,0.2,8]){g.fillStyle=grad(g,x,0,x+7.4,0,['#4a3040','#7a5468','#4a3040']);g.fillRect(x,-16,7.2,16);g.strokeStyle='rgba(20,8,20,.45)';g.lineWidth=0.5;g.beginPath();g.moveTo(x+2.4,-16);g.bezierCurveTo(x+3.4,-11,x+1.6,-6,x+2.6,0);g.stroke()}
  if(i){g.fillStyle='#2e2a34';g.fillRect(-15.6,-10,31.2,3.4);g.fillStyle='rgba(255,255,255,.18)';g.fillRect(-15.6,-10,31.2,0.7);for(const x of [-12,-4,4,12]){ell(g,x,-8.3,1,1);g.fillStyle='#8a8698';g.fill()}}}
function drawWallFace(g,awake){drawBoards(g,0);rrect(g,-15.7,-15.7,31.4,15.4,2);fs(g,grad(g,0,-16,0,0,['#a07890','#6a465a','#4a3040']),OUT,0.7);g.fillStyle='rgba(255,255,255,.22)';g.fillRect(-14.4,-14.8,28.8,0.8);
  for(const s of [-1,1]){g.save();g.scale(s,1);g.strokeStyle='#d8b070';g.lineWidth=0.8;g.beginPath();g.arc(11.4,-8,2.6,0.5,5.4);g.stroke();g.beginPath();g.arc(11.2,-8,1,0,4);g.stroke();
    if(awake){poly(g,[[1.8,-9.4],[7.4,-12],[7.6,-8],[2.6,-7.4]]);fs(g,'#ffe070',OUT,0.5);ell(g,4.8,-9,0.9,1.3);g.fillStyle='#a01818';g.fill()}else{g.strokeStyle=OUT;g.lineWidth=1.1;g.beginPath();g.arc(4.8,-10.4,2.4,0.3,Math.PI-0.3);g.stroke()}g.restore()}
  if(awake){rrect(g,-6,-5.6,12,3.8,1);fs(g,'#1a0a12',OUT,0.5);g.fillStyle='#f0e4cc';for(let x=-5;x<5;x+=2.6)poly(g,[[x,-5.4],[x+2.2,-5.4],[x+1.1,-3.2]]),g.fill()}else line(g,[[-4,-4],[4,-4]],OUT,1)}

function moveSprites(sprite,range){
  const spin=(n,f)=>range(n,i=>g=>f(g,i*TAU/n));
  sprite('cloak',[-9,-17,9,1],[g=>drawCloakItem(g)]);sprite('horns',[-12,-16,12,1],[g=>drawHornsItem(g)]);sprite('brew',[-8,-15,8,1],[g=>drawBrew(g)]);
  sprite('box_cloak',[-9,-17,9,1],[g=>drawPowerBox(g,drawCloakItem)]);sprite('box_horns',[-9,-17,9,1],[g=>drawPowerBox(g,drawHornsItem)]);sprite('box_brew',[-9,-17,9,1],[g=>drawPowerBox(g,drawBrew)]);
  sprite('cracked',[-8,-16,8,0],[g=>drawCracked(g)]);sprite('mousehole',[-8,-16,8,0],[g=>drawMouseHole(g)]);
  sprite('worn_cloak',[-14,-18,8,3],spin(4,drawWornCloak));sprite('worn_wings',[-24,-24,24,6],spin(4,drawCloakOpen));sprite('worn_horns',[-10,-30,15,-12],[g=>drawWornHorns(g)]);
  sprite('worn_skis',[-14,-7,17,3],[g=>drawSkis(g)]);sprite('minecart',[-16,-16,16,2],spin(4,drawCart));
  sprite('avalanche',[-64,-172,28,10],spin(6,drawAvalanche));sprite('cavein',[-64,-180,32,12],spin(6,drawCavein));
  sprite('eel',[-32,-13,16,3],spin(6,drawEel));sprite('crab',[-13,-15,13,2],spin(4,drawCrab));sprite('petrel',[-15,-16,12,4],spin(6,drawPetrel));
  sprite('sheep',[-13,-18,14,2],spin(6,(g,k)=>drawSheep(g,k,0)));sprite('sheep_spark',[-15,-20,16,3],spin(6,(g,k)=>drawSheep(g,k,1)));
  sprite('moonhare',[-13,-22,14,3],[g=>drawHareM(g,0),g=>drawHareM(g,1)]);sprite('calf',[-16,-18,16,3],spin(6,(g,k)=>drawCalf(g,k,0)));
  sprite('clock_walk',[-11,-20,10,2],spin(6,(g,k)=>drawClock(g,k,0)));sprite('clock_wound',[-11,-20,10,2],spin(6,(g,k)=>drawClock(g,k,1)));
  sprite('kettle',[-10,-19,13,2],spin(4,(g,k)=>drawKettle(g,k,0)));sprite('kettle_hot',[-10,-19,13,2],spin(4,(g,k)=>drawKettle(g,k,1)));
  sprite('butterfly',[-12,-17,12,1],spin(6,drawButterfly));sprite('balloon',[-32,-96,32,12],[g=>drawBalloon(g)]);sprite('trollhand',[-26,-28,26,13],[g=>drawHand(g,0),g=>drawHand(g,1)]);
  sprite('bigsnail',[-22,-32,24,3],range(6,i=>g=>{g.scale(2.1,2.1);drawSnail(g,i*(TAU/0.2)/6)}));sprite('barrow',[-20,-17,22,2],spin(6,drawBarrow));
  sprite('whale',[-56,-18,44,33],spin(6,drawWhale));sprite('ship',[-42,-56,44,3],spin(4,drawShip));sprite('serpent',[-51,-46,49,8],spin(6,drawSerpent));sprite('owl',[-37,-44,37,3],spin(6,drawOwl));
  sprite('nisse',[-8,-28,12,2],spin(6,drawNisse));sprite('reindeer',[-22,-57,33,2],spin(6,(g,k)=>drawDeer(g,k,0)));sprite('goldhorse',[-27,-43,33,2],spin(6,(g,k)=>drawDeer(g,k,1)));
  sprite('polarbear',[-24,-43,24,2],[g=>drawPolarBear(g,0),g=>drawPolarBear(g,1)]);sprite('hen',[-13,-18,12,2],spin(4,drawHen));sprite('cloudface',[-25,-34,31,4],[g=>drawWind(g,0),g=>drawWind(g,1)]);
  sprite('comet',[-50,-22,16,4],spin(4,drawComet));sprite('mooncow',[-40,-8,40,24],spin(6,drawMoonCow));sprite('crane',[-28,-130,28,8],[g=>drawCrane(g)]);
  sprite('drum',[-9,-17,9,1],[g=>drawDrum(g)]);sprite('fiddle',[-9,-17,9,1],[g=>drawFiddle(g)]);sprite('shade',[-13,-18,10,2],spin(6,(g,k)=>drawShade(g,k,0)));sprite('shade_shy',[-13,-18,10,2],spin(6,(g,k)=>drawShade(g,k,1)));
  sprite('rowan_ring',[-15,-18,15,18],range(8,i=>g=>drawRowanRing(g,i*Math.PI/8)));sprite('rowan_berry',[-7,-9,8,8],spin(6,drawRowanBerry));
  const GB=[-17,-27,28,3];sprite('goat_walk',GB,spin(6,(g,k)=>drawGoat(g,k,'walk')));sprite('goat_jump',GB,[g=>drawGoat(g,0,'jump')]);sprite('goat_bite',GB,[g=>drawGoat(g,0,'bite')]);
  for(const m of ['walk','warn','lunge'])sprite('garm_'+m,[-17,-24,19,2],spin(4,(g,k)=>drawGarm(g,k,m)));sprite('thrower_walk',[-12,-28,12,2],spin(6,(g,k)=>drawThrower(g,k,0)));sprite('thrower_throw',[-12,-30,12,2],[g=>drawThrower(g,0,1)]);sprite('stone',[-5,-9,5,1],spin(6,(g,k)=>{g.translate(0,-4);drawStone(g,k)}));sprite('wall_boards',[-16,-16,16,0],[0,1].map(i=>g=>drawBoards(g,i)));sprite('wall_face',[-16,-16,16,0],[0,1].map(i=>g=>drawWallFace(g,i)));sprite('garm_post',[-5,-20,5,1],[g=>drawPost(g)]);sprite('garm_link',[-4,-3,4,3],[g=>drawLink(g)]);
  sprite('keg_walk',[-10,-20,10,2],spin(6,(g,k)=>drawKeg(g,k,0,0)));sprite('keg_lit',[-10,-23,10,2],[...spin(3,(g,k)=>drawKeg(g,k,1,0)),...spin(3,(g,k)=>drawKeg(g,k,1,1))]);
}
