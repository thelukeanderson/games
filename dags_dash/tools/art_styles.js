// The game's three looks ("themes" in the Options screen): Norway, Colorful and Dark.
//
// Each look has its own palettes for the five world themes (meadow, cave, dusk, night, snow),
// its own backgrounds, Dag's colours, and its own flag and hut. export.js calls useStyle()
// before drawing each look's art. Sprites that do not change between looks (enemies,
// bosses, items) are drawn once and shared.
'use strict';

// ---------- Norway: the palettes and scenery in art.js ----------
const THEMES_NORWAY=THEMES, BG_NORWAY=BG, PAL_HERO_NORWAY=PAL_HERO, PAL_FROST_NORWAY=PAL_FROST;

// ---------- Colorful: the original bright look ----------
const THEMES_COLORFUL={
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
const BG_COLORFUL={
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
const PAL_HERO_COLORFUL={skin:'#f6c9a0',beard:'#f2cd6a',beardD:'#c8963a',wool:'#24386e',woolD:'#16224a',yoke:'#f4efe2',hat:'#f4efe2',hatD:'#2f7f7a',pants:'#7a5a3c',sock:'#e6dcc8',boot:'#3a2418'};
const PAL_FROST_COLORFUL={skin:'#f6c9a0',beard:'#f2cd6a',beardD:'#c8963a',wool:'#7ecbff',woolD:'#3f8ad8',yoke:'#ffffff',hat:'#ffffff',hatD:'#ff7a3c',pants:'#5a4a8a',sock:'#ffffff',boot:'#2a1830'};
// the original triangular pennant
function drawPennantClassic(g,k,banner){
  const wv=n=>Math.sin(k+n)*1.4;
  g.beginPath();g.moveTo(-1.2,0);g.quadraticCurveTo(-9,1.5+wv(0),-19,7+wv(1));g.quadraticCurveTo(-9,12.5+wv(2),-1.2,14);g.closePath();
  fs(g,grad(g,-19,0,0,0,[shade(banner,-0.25),banner,shade(banner,0.25)]),OUT,0.5);
  const cy=7.4+wv(1)*0.5;g.fillStyle='rgba(255,255,255,.9)';ell(g,-7.5,cy+0.8,1.6,1.25);g.fill();
  for(const [dx,dy] of [[-1.6,-1],[0,-1.8],[1.6,-1]]){ell(g,-7.5+dx,cy+dy-0.4,0.6,0.7);g.fill()}
}
// the original cottage with a shingled roof
function drawHutClassic(g,th){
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

// ---------- Dark: Norway after nightfall ----------
// Every colour is pulled down towards a deep blue-black; skies are night skies; backgrounds
// get a heavy blue wash and tiles a light one. Dag and the enemies keep their colours so they
// stay easy to see.
const NIGHT='#070a18';
function mixHex(a,b,t){const p=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),x=p(a),y=p(b);
  return '#'+x.map((v,i)=>Math.round(v+(y[i]-v)*t).toString(16).padStart(2,'0')).join('')}
function darkTheme(th){const o={};
  for(const [k,v] of Object.entries(th))o[k]=(typeof v==='string'&&v[0]==='#'&&v.length===7&&k!=='banner')?mixHex(v,NIGHT,0.45):v;
  o.sky=['#02040a','#0c1426'];return o}
// ---------- Soria Moria, the secret sixth world: the golden castle above the clouds, in every look ----------
THEMES_NORWAY.gold={sky:['#f4b860','#fff2cc'],ground:'#a8804a',gDark:'#6a4a24',gLight:'#dcb87a',grass:'#e8b83a',grassDark:'#a87818',grassLight:'#ffe890',
   brick:'#b0703a',brickLight:'#e0a868',mortar:'#4a2a12',pillar:'#f0d890',pDark:'#a8802c',pLight:'#fff8d8',bark:'stone',stone:'#c0a878',sDark:'#7a6238',sLight:'#f0dcae',hut:'#a8322a',roof:'#e0b030',banner:'#ba0c2f',song:5,label:'SORIA MORIA'};
THEMES_COLORFUL.gold=Object.assign({},THEMES_NORWAY.gold,{sky:['#ff9ab0','#fff0b0'],ground:'#b8744a',grass:'#ffc838',grassDark:'#c07818',grassLight:'#fff0a0',brick:'#c05a7a',brickLight:'#f09ab0',mortar:'#4e1a30',roof:'#8a4ac0',banner:'#ff5a3c'});
// a golden castle of onion-topped towers, its feet lost in cloud
function goldCastle(g,x,base,s){
  const tower=(dx,w,h,far)=>{const X=x+dx*s,ww=w*s,hh=h*s;
    g.fillStyle=grad(g,X-ww/2,0,X+ww/2,0,far?['#e8c07a','#d0a458']:['#fff0b8','#f0c860','#c89434']);g.fillRect(X-ww/2,base-hh,ww,hh);
    g.beginPath();g.moveTo(X-ww*0.62,base-hh);g.bezierCurveTo(X-ww*0.95,base-hh-ww*0.7,X-ww*0.1,base-hh-ww*0.8,X,base-hh-ww*1.6);
    g.bezierCurveTo(X+ww*0.1,base-hh-ww*0.8,X+ww*0.95,base-hh-ww*0.7,X+ww*0.62,base-hh);g.closePath();
    g.fillStyle=far?'#d8a848':grad(g,X-ww/2,0,X+ww/2,0,['#ffe07a','#e0a020','#a86c10']);g.fill();
    g.fillStyle='rgba(120,70,20,.55)';for(let y=base-hh+5*s;y<base-12*s;y+=11*s)g.fillRect(X-0.9*s,y,1.8*s,4*s)};
  tower(-27,9,44,true);tower(27,9,50,true);tower(-15,11,60,false);tower(15,11,54,false);tower(0,15,80,false);
  g.fillStyle=grad(g,0,base-30*s,0,base,['#f8d888','#d8a848']);g.fillRect(x-32*s,base-28*s,64*s,28*s);
  for(let i=0;i<8;i++)g.fillRect(x-32*s+i*8.4*s,base-32*s,5*s,5*s);
  rrect(g,x-5*s,base-18*s,10*s,18*s,5*s);g.fillStyle='#7a4418';g.fill();
}
BG_NORWAY.gold=BG_COLORFUL.gold={
  sky(g){g.fillStyle=rgrad(g,160,120,170,['rgba(255,255,236,.9)','rgba(255,244,200,.3)','rgba(255,244,200,0)']);g.fillRect(0,0,W,H);
    g.save();g.translate(160,120);g.fillStyle='rgba(255,250,220,.22)';for(let i=0;i<12;i++){g.rotate(TAU/12);poly(g,[[0,0],[260,-14],[260,14]]);g.fill()}g.restore()},
  layers:[
    {span:170,f:0.08,m:2,y0:10,y1:110,piece:(g,x,id)=>cloud(g,x+60,34+h1(id)*40,0.7+h1(id+3)*0.5)},
    {span:420,f:0.14,m:1,y0:H-190,y1:H,piece:(g,x)=>{goldCastle(g,x+210,H-58,1);
      for(let i=0;i<14;i++)cloud(g,x+i*32,H-50+h1(i)*10,1.5);g.fillStyle='#fff';g.globalAlpha=0.75;g.fillRect(x,H-44,420,44);g.globalAlpha=1}},
    {span:190,f:0.5,m:2,y0:H-100,y1:H,piece:(g,x,id)=>{const cx=x+80,cy=H-24,rx=74,ry=40;ell(g,cx,cy,rx,ry);g.fillStyle=grad(g,0,cy-ry,0,cy,['#f0c850','#c08a28']);g.fill();
      for(const d of [-40,-6,30]){const tx=cx+d+h1(id+d)*8,b=hillTop(cx,cy,rx,ry,tx)+2;
        g.fillStyle='#f4efe2';g.fillRect(tx-0.9,b-16,1.8,16);ell(g,tx,b-19,6,7);g.fillStyle='#ffd84a';g.fill();ell(g,tx-1.6,b-21,3,3.4);g.fillStyle='#fff0a0';g.fill()}}}]};

// ---------- the outer realms: the deep fjord, the storm isles, the moon mountain and the trolls' workshop ----------
THEMES_NORWAY.deep={sky:['#0e4a6e','#1f8a9a'],ground:'#3e6a6e',gDark:'#1c3a44',gLight:'#7aa8a2',grass:'#2f9a86',grassDark:'#17574e',grassLight:'#7ce0c0',
   brick:'#c8745a',brickLight:'#f0a888',mortar:'#4a201a',pillar:'#8ab0a8',pDark:'#3e6460',pLight:'#d0ece2',bark:'stone',stone:'#5e8488',sDark:'#2a464c',sLight:'#9cc4c2',hut:'#a8322a',roof:'#3a8a7a',banner:'#ba0c2f',song:6,label:'THE DEEP FJORD'};
THEMES_NORWAY.storm={sky:['#2a3448','#8494a4'],ground:'#5a5e62',gDark:'#2c3036',gLight:'#8c9296',grass:'#7a8a4a',grassDark:'#465428',grassLight:'#b4c078',
   brick:'#7a4a3e',brickLight:'#a87464',mortar:'#2a1612',pillar:'#8a7a66',pDark:'#4a3e30',pLight:'#c0b098',bark:'log',stone:'#6a747c',sDark:'#343c44',sLight:'#a4b0b8',hut:'#f0ece0',roof:'#4a545c',banner:'#ba0c2f',song:7,label:'THE STORM ISLES'};
THEMES_NORWAY.moon={sky:['#070818','#2a2450'],ground:'#8a88a8',gDark:'#4e4c6c',gLight:'#c8c6e0',grass:'#d8d6ee',grassDark:'#8e8ab4',grassLight:'#ffffff',
   brick:'#6a62a0',brickLight:'#9c94d4',mortar:'#221c44',pillar:'#a8a4c8',pDark:'#5a5680',pLight:'#eceaff',bark:'stone',stone:'#9a98b8',sDark:'#54527a',sLight:'#dcdaf2',hut:'#a8322a',roof:'#c8c6e4',banner:'#ba0c2f',song:8,label:'MOON MOUNTAIN'};
THEMES_NORWAY.work={sky:['#1c1210','#5a2c18'],ground:'#5a4438',gDark:'#2c1e18',gLight:'#8e705c',grass:null,
   brick:'#8a4a2a',brickLight:'#c07a4a',mortar:'#2a140a',pillar:'#9a7a44',pDark:'#54401e',pLight:'#dcbc7c',bark:'stone',stone:'#6a625c',sDark:'#34302c',sLight:'#a49a90',hut:'#8a3a2a',roof:'#6a5a4a',banner:'#ba0c2f',song:9,label:'THE TROLL WORKSHOP'};
// inside the haunted stave church
THEMES_NORWAY.church={sky:['#0d0a14','#2a1c1e'],ground:'#5c4026',gDark:'#2e1d10',gLight:'#93683c',grass:null,
   brick:'#6e3a30',brickLight:'#9c6050',mortar:'#22100c',pillar:'#7a522c',pDark:'#3a2412',pLight:'#b88848',bark:'log',stone:'#5a4a44',sDark:'#2a201e',sLight:'#8e7a6e',hut:'#5a3a20',roof:'#2e2420',banner:'#ba0c2f',song:3,label:'THE STAVE CHURCH'};
THEMES_COLORFUL.church=Object.assign({},THEMES_NORWAY.church,{sky:['#1a0e3a','#4a2460'],ground:'#7a4a7a',gDark:'#3e2246',gLight:'#b480b4',stone:'#6a5a92',sDark:'#342a52',sLight:'#a294cc',brick:'#a04a6a',brickLight:'#d47a98',banner:'#5ef0d0'});
THEMES_COLORFUL.deep=Object.assign({},THEMES_NORWAY.deep,{sky:['#1466b4','#3ce0d0'],ground:'#4a7ab0',gDark:'#244470',gLight:'#8ab8e4',grass:'#ff8aa8',grassDark:'#b84a72',grassLight:'#ffc4d4',hut:'#f0d0a0',roof:'#ff8a6a',banner:'#ffe05a'});
THEMES_COLORFUL.storm=Object.assign({},THEMES_NORWAY.storm,{sky:['#3a3a78','#9a9ad0'],ground:'#5a5a88',gDark:'#2e2c50',gLight:'#8e8ec0',grass:'#5ac0a0',grassDark:'#2c7a66',grassLight:'#a0f0d4',hut:'#ffe8c0',roof:'#6a5ac0',banner:'#ffd040'});
THEMES_COLORFUL.moon=Object.assign({},THEMES_NORWAY.moon,{sky:['#140a3a','#5a2c8a'],ground:'#a88ad0',gDark:'#5c4488',gLight:'#dcc8f8',grass:'#ffe6a0',grassDark:'#c8a04a',grassLight:'#fff8d8',hut:'#f0d0ff',roof:'#8a5ae0',banner:'#5ef0d0'});
THEMES_COLORFUL.work=Object.assign({},THEMES_NORWAY.work,{sky:['#2a1030','#c0542a'],ground:'#7a4a5a',gDark:'#3e2230',gLight:'#b07a88',brick:'#c05a3a',brickLight:'#f09a6a',hut:'#e0a050',roof:'#8a3a5a',banner:'#5ef0d0'});
// a lighthouse on a skerry, its foot at (x,base)
function lighthouse(g,x,base,s){
  ell(g,x,base+2*s,22*s,7*s);g.fillStyle='#2a323c';g.fill();
  poly(g,[[x-5*s,base-2*s],[x-3.4*s,base-40*s],[x+3.4*s,base-40*s],[x+5*s,base-2*s]]);g.fillStyle=grad(g,x-5*s,0,x+5*s,0,['#c8ccd0','#f4f2ec','#9aa0a8']);g.fill();
  g.fillStyle='#a8322a';g.fillRect(x-4.6*s,base-16*s,9.2*s,7*s);g.fillRect(x-4*s,base-31*s,8*s,7*s);
  g.fillStyle='#2a323c';g.fillRect(x-4.6*s,base-41.4*s,9.2*s,1.6*s);g.fillRect(x-2.6*s,base-47*s,5.2*s,6*s);
  g.fillStyle='#ffe9a0';g.fillRect(x-1.9*s,base-46.2*s,3.8*s,4.6*s);
  poly(g,[[x-3.4*s,base-47*s],[x,base-51*s],[x+3.4*s,base-47*s]]);g.fillStyle='#a8322a';g.fill()}
function gear(g,x,y,r,teeth,col,turn=0){
  g.beginPath();for(let i=0;i<teeth*4;i++){const a=turn+i/(teeth*4)*TAU,q=i%4<2?r:r*0.82;g[i?'lineTo':'moveTo'](x+Math.cos(a)*q,y+Math.sin(a)*q)}g.closePath();
  g.moveTo(x+r*0.5,y);g.arc(x,y,r*0.5,0,TAU,true);g.fillStyle=col;g.fill('evenodd');
  g.lineWidth=r*0.12;g.strokeStyle=col;for(let i=0;i<3;i++){const a=turn+i*Math.PI/3;g.beginPath();g.moveTo(x-Math.cos(a)*r*0.55,y-Math.sin(a)*r*0.55);g.lineTo(x+Math.cos(a)*r*0.55,y+Math.sin(a)*r*0.55);g.stroke()}
  ell(g,x,y,r*0.16,r*0.16);g.fill()}
BG_NORWAY.deep=BG_COLORFUL.deep={
  sky(g){for(let i=0;i<6;i++){const x=20+i*58;poly(g,[[x,0],[x+18,0],[x-30+h1(i)*20,H],[x-70+h1(i)*20,H]]);g.fillStyle=`rgba(190,255,240,${0.05+h1(i+4)*0.06})`;g.fill()}
    g.fillStyle=grad(g,0,0,0,30,['rgba(220,255,250,.35)','rgba(220,255,250,0)']);g.fillRect(0,0,W,30)},
  layers:[
    {span:240,f:0.14,m:2,y0:40,y1:H,piece:(g,x,id)=>{g.beginPath();g.moveTo(x-30,H);g.lineTo(x-10,H-70-h1(id)*30);g.quadraticCurveTo(x+40,H-150-h1(id+1)*30,x+90,H-90);g.quadraticCurveTo(x+150,H-50,x+180,H-110-h1(id+2)*30);g.lineTo(x+275,H);g.closePath();
      g.fillStyle=grad(g,0,60,0,H,['rgba(20,90,110,.75)','rgba(10,48,72,.9)']);g.fill();
      // a shoal of herring, far off
      g.fillStyle='rgba(200,240,240,.4)';for(let j=0;j<16;j++){const fx=x+110+h1(id*31+j)*70,fy=76+h1(id*17+j)*34;ell(g,fx,fy,2.4,0.8);g.fill();poly(g,[[fx-2,fy],[fx-4,fy-1.1],[fx-4,fy+1.1]]);g.fill()}}},
    // the ribs of an old longship, half sunk in the sand
    {span:430,f:0.32,m:1,y0:H-110,y1:H,piece:(g,x)=>{const b=H-26;g.strokeStyle='#123a46';g.lineCap='round';g.lineWidth=4;
      g.beginPath();g.moveTo(x+90,b-44);g.quadraticCurveTo(x+92,b-4,x+150,b+2);g.lineTo(x+250,b+2);g.quadraticCurveTo(x+300,b-2,x+306,b-52);g.quadraticCurveTo(x+306,b-64,x+296,b-62);g.stroke();
      g.lineWidth=2.4;for(let i=0;i<8;i++){const rx=x+130+i*20;g.beginPath();g.moveTo(rx,b);g.quadraticCurveTo(rx-7,b-14,rx-3,b-26-h1(i)*8);g.stroke()}
      g.lineWidth=3;g.beginPath();g.moveTo(x+200,b);g.lineTo(x+214,b-66);g.stroke()}},
    {span:150,f:0.55,m:3,y0:H-110,y1:H,piece:(g,x,id)=>{const cx=x+60,cy=H-18,rx=76,ry=26;ell(g,cx,cy,rx,ry);g.fillStyle=grad(g,0,cy-ry,0,cy,['#1c6a6a','#0e3e48']);g.fill();
      for(let j=0;j<6;j++){const kx=cx-50+j*20+h1(id*7+j)*8,h=34+h1(id*5+j)*40;g.strokeStyle=j%2?'#2c8a5e':'#1e6e56';g.lineWidth=2.6;g.lineCap='round';g.beginPath();g.moveTo(kx,H-30);
        g.bezierCurveTo(kx-7,H-30-h*0.35,kx+8,H-30-h*0.7,kx+(j%2?4:-4),H-30-h);g.stroke()}
      for(let j=0;j<3;j++){const ux=cx-30+j*28;g.fillStyle=j%2?'#e0785a':'#d85a80';ell(g,ux,H-40,4,3);g.fill();g.strokeStyle=g.fillStyle;g.lineWidth=1;for(let q=-2;q<3;q++){g.beginPath();g.moveTo(ux,H-41);g.lineTo(ux+q*3,H-49+Math.abs(q));g.stroke()}}}}]};
BG_NORWAY.storm=BG_COLORFUL.storm={
  sky(g){for(let i=0;i<9;i++){const x=i*42-10,y=18+h1(i)*40;for(let j=0;j<4;j++){ell(g,x+j*16,y+h1(i*4+j)*10,24,11);g.fillStyle=`rgba(${30+j*8},${36+j*8},${52+j*8},.4)`;g.fill()}}},
  layers:[
    {span:340,f:0.12,m:1,y0:H-150,y1:H,piece:(g,x)=>{g.fillStyle=grad(g,0,H-74,0,H,['#4e6274','#26343f']);g.fillRect(x-2,H-74,346,74);lighthouse(g,x+230,H-70,1);
      poly(g,[[x+40,H-74],[x+58,H-92],[x+74,H-86],[x+92,H-98],[x+116,H-74]]);g.fillStyle='#34424e';g.fill()}},
    {span:160,f:0.3,m:2,y0:H-80,y1:H,piece:(g,x,id)=>{g.fillStyle=grad(g,0,H-62,0,H,['#3e5664','#1e2c36']);g.beginPath();g.moveTo(x-2,H);g.lineTo(x-2,H-52);for(let i=0;i<4;i++){g.quadraticCurveTo(x+i*40+14,H-66-h1(id*4+i)*8,x+i*40+26,H-58);g.quadraticCurveTo(x+i*40+34,H-50,x+i*40+41,H-52)}g.lineTo(x+164,H);g.closePath();g.fill();
      g.strokeStyle='rgba(230,240,246,.55)';g.lineWidth=1.1;for(let i=0;i<4;i++){g.beginPath();g.moveTo(x+i*40+6,H-57);g.quadraticCurveTo(x+i*40+14,H-64-h1(id*4+i)*6,x+i*40+25,H-57.4);g.stroke()}}},
    {span:200,f:0.58,m:2,y0:H-90,y1:H,piece:(g,x,id)=>{const k=h1(id)*14;poly(g,[[x,H],[x+10,H-44-k],[x+30,H-60-k],[x+46,H-50-k],[x+70,H-56],[x+94,H]]);g.fillStyle=grad(g,0,H-74,0,H,['#39434c','#181e24']);g.fill();
      poly(g,[[x+126,H],[x+138,H-40],[x+160,H-46],[x+182,H]]);g.fill();g.fillStyle='rgba(180,196,110,.5)';g.fillRect(x+14,H-52-k,22,1.4);g.fillRect(x+139,H-43,20,1.4)}}]};
BG_NORWAY.moon=BG_COLORFUL.moon={
  sky(g){for(let i=0;i<90;i++){const r=h1(i)<0.1?0.9:0.45;ell(g,h1(i+200)*W,h1(i+400)*170,r,r);g.fillStyle=`rgba(255,255,245,${0.35+h1(i+600)*0.6})`;g.fill()}
    // the earth, hanging in the dark
    g.fillStyle=rgrad(g,234,66,52,['rgba(120,190,255,.4)','rgba(120,190,255,0)']);g.fillRect(180,10,110,112);
    g.save();ell(g,234,66,27,27);g.clip();g.fillStyle=rgrad(g,226,56,40,['#a8dcff','#3a86d0','#12386e']);g.fillRect(200,30,70,70);
    g.fillStyle='#5aa85a';for(const [x,y,a,b] of [[222,56,9,6],[240,72,11,7],[228,82,7,4],[250,54,6,4]]){ell(g,x,y,a,b,0.5);g.fill()}
    g.fillStyle='rgba(255,255,255,.75)';for(const [x,y,a] of [[230,49,12],[244,64,9],[222,72,10]]){ell(g,x,y,a,1.8,-0.25);g.fill()}
    g.fillStyle='rgba(4,6,24,.5)';ell(g,252,78,27,27);g.fill();g.restore()},
  layers:[
    {span:210,f:0.14,m:2,y0:H-140,y1:H,piece:(g,x,id)=>{g.beginPath();g.moveTo(x-12,H);for(let i=0;i<6;i++)g.lineTo(x+i*42+8,H-60-((i*37+id*53)%50)-(i%2)*22);g.lineTo(x+224,H);g.closePath();g.fillStyle=grad(g,0,H-130,0,H,['#5a5684','#2c284e']);g.fill()}},
    {span:170,f:0.34,m:3,y0:H-104,y1:H,piece:(g,x,id)=>{const cx=x+80,cy=H-20,rx=100,ry=38+h1(id)*12;ell(g,cx,cy,rx,ry);g.fillStyle=grad(g,0,cy-ry,0,cy,['#8e8ab8','#544f80']);g.fill();
      for(const [d,w] of [[-44,13],[4,18],[48,10]]){const ccx=cx+d,ccy=hillTop(cx,cy,rx,ry,ccx)+9;ell(g,ccx,ccy,w,w*0.3);g.fillStyle='#423d6a';g.fill();ell(g,ccx,ccy+1,w*0.86,w*0.2);g.fillStyle='#6c679a';g.fill()}}},
    {span:190,f:0.6,m:2,y0:H-100,y1:H,piece:(g,x,id)=>{for(const [d,h,w,a] of [[30,54,7,-0.12],[42,36,6,0.25],[20,30,5,-0.4],[130,44,6,0.1],[142,26,5,0.42]]){g.save();g.translate(x+d,H-24);g.rotate(a);
      poly(g,[[-w,0],[-w,-h*0.8],[0,-h],[w,-h*0.8],[w,0]]);g.fillStyle=grad(g,-w,0,w,0,['#6a5ac8','#d8ccff','#8274dc']);g.fill();g.restore()}
      ell(g,x+90,H+6,120,16);g.fillStyle='#38335e';g.fill()}}]};
BG_NORWAY.work=BG_COLORFUL.work={
  sky(g){g.fillStyle=rgrad(g,160,H-30,190,['rgba(255,150,60,.55)','rgba(200,80,30,.2)','rgba(200,80,30,0)']);g.fillRect(0,0,W,H)},
  layers:[
    {span:260,f:0.12,m:1,y0:0,y1:H,piece:(g,x)=>{for(const [gx,gy,r,n] of [[54,78,40,12],[122,118,26,9],[196,66,32,10],[236,134,30,9]])gear(g,x+gx,gy,r,n,'rgba(96,56,36,.75)',gx)}},
    {span:200,f:0.3,m:2,y0:0,y1:H,piece:(g,x,id)=>{g.fillStyle=grad(g,x+20,0,x+34,0,['#241610','#4e3222','#1e120c']);g.fillRect(x+20,0,14,H);
      g.fillStyle='#3a2418';g.fillRect(x,38,200,7);g.fillStyle='rgba(255,170,90,.25)';g.fillRect(x,38,200,1);
      // chains with hooks, and a furnace mouth
      g.strokeStyle='#241610';g.lineWidth=1.4;for(const cx of [78,150]){const l=46+h1(id*3+cx)*40;g.beginPath();for(let y=45;y<45+l;y+=5){g.moveTo(x+cx+1.6,y+2.5);g.ellipse(x+cx,y+2.5,1.6,2.5,0,0,TAU)}g.stroke();g.beginPath();g.arc(x+cx,48+l,4,-0.6,Math.PI*1.1);g.stroke()}
      rrect(g,x+96,H-84,60,60,26);g.fillStyle='#1c100a';g.fill();rrect(g,x+102,H-76,48,52,21);g.fillStyle=rgrad(g,x+126,H-34,44,['#fff0a0','#ff9a30','#a02c10']);g.fill();
      g.fillStyle='#1c100a';for(let i=0;i<5;i++)g.fillRect(x+106+i*10,H-80,2.4,56)}},
    {span:170,f:0.58,m:2,y0:H-78,y1:H,piece:(g,x,id)=>{g.fillStyle='#180e0a';g.fillRect(x-1,H-14,172,14);gear(g,x+36+h1(id)*20,H-38,20,9,'#22140d');gear(g,x+74+h1(id)*20,H-34,13,8,'#2a1910');
      rrect(g,x+112,H-62,26,30,3);g.fillStyle='#22140d';g.fill();g.fillRect(x+116,H-72,5,12);g.fillStyle='#ff9a40';ell(g,x+125,H-48,4,4);g.fill()}}]};

BG_NORWAY.church=BG_COLORFUL.church={
  sky(g){for(let x=0;x<W;x+=10){g.fillStyle=h1(x)<0.5?'rgba(120,80,50,.13)':'rgba(0,0,0,.16)';g.fillRect(x,0,9.2,H);g.fillStyle='rgba(0,0,0,.35)';g.fillRect(x+9.2,0,0.8,H)}
    g.fillStyle=rgrad(g,160,60,200,['rgba(120,150,220,.22)','rgba(80,100,180,0)']);g.fillRect(0,0,W,H)},
  layers:[
    // tall round-arched windows with the moon behind them, and its light on the boards
    {span:150,f:0.14,m:2,y0:0,y1:H,piece:(g,x,id)=>{const wx=x+52,wy=46,ww=34,wh=84;
      g.beginPath();g.moveTo(wx-5,wy+wh+5);g.lineTo(wx-5,wy+16);g.arc(wx+ww/2,wy+16,ww/2+5,Math.PI,0);g.lineTo(wx+ww+5,wy+wh+5);g.closePath();g.fillStyle='#1c120c';g.fill();
      g.save();g.beginPath();g.moveTo(wx,wy+wh);g.lineTo(wx,wy+16);g.arc(wx+ww/2,wy+16,ww/2,Math.PI,0);g.lineTo(wx+ww,wy+wh);g.closePath();g.clip();
      g.fillStyle=grad(g,0,wy,0,wy+wh,['#22386a','#4a6aa0','#7a96b8']);g.fillRect(wx,wy-4,ww,wh+8);if(id%2===0){ell(g,wx+21,wy+22,8,8);g.fillStyle='#f4f2dc';g.fill();ell(g,wx+18,wy+20,1.8,1.4);g.fillStyle='rgba(150,150,130,.4)';g.fill()}
      poly(g,[[wx-2,wy+wh],[wx+8,wy+52],[wx+16,wy+wh]]);g.fillStyle='#16243c';g.fill();poly(g,[[wx+14,wy+wh],[wx+26,wy+44],[wx+38,wy+wh]]);g.fill();g.restore();
      g.fillStyle='#1c120c';g.fillRect(wx+ww/2-1.2,wy-2,2.4,wh+4);for(const y of [wy+26,wy+54])g.fillRect(wx,y,ww,2);
      poly(g,[[wx,wy+wh],[wx+ww,wy+wh],[wx+ww+34,H],[wx+14,H]]);g.fillStyle='rgba(130,160,220,.10)';g.fill()}},
    // carved staves, with arches between them and a dragon's head on each
    {span:120,f:0.3,m:2,y0:0,y1:H,piece:(g,x,id)=>{g.fillStyle='#1a100a';g.beginPath();g.moveTo(x,0);g.lineTo(x+120,0);g.lineTo(x+120,58);g.quadraticCurveTo(x+116,24,x+60,20);g.quadraticCurveTo(x+4,24,x,58);g.closePath();g.fill();
      g.fillStyle=grad(g,x-9,0,x+9,0,['#1c110a','#5a3a20','#1c110a']);g.fillRect(x-9,0,18,H);g.strokeStyle='rgba(190,140,80,.35)';g.lineWidth=1;
      for(let y=70;y<H;y+=20){g.beginPath();g.moveTo(x-6,y);g.bezierCurveTo(x+8,y+5,x-8,y+14,x+6,y+20);g.stroke();g.beginPath();g.moveTo(x+6,y);g.bezierCurveTo(x-8,y+5,x+8,y+14,x-6,y+20);g.stroke()}
      g.fillStyle='#3e2614';g.fillRect(x-12,56,24,6);const d=id%2?-1:1;g.save();g.translate(x,50);g.scale(d,1);g.beginPath();g.moveTo(-4,6);g.quadraticCurveTo(-2,-12,14,-14);g.lineTo(27,-10);g.lineTo(17,-6);g.lineTo(25,-2);g.quadraticCurveTo(10,-2,8,6);g.closePath();g.fillStyle='#4a2e18';g.fill();ell(g,14,-10,1.4,1.4);g.fillStyle='#e8b850';g.fill();g.restore()}},
    // pews, and candles burning on their stands
    {span:180,f:0.55,m:2,y0:H-92,y1:H,piece:(g,x,id)=>{g.fillStyle='#120b08';g.fillRect(x-1,H-20,182,20);for(let i=0;i<3;i++){const px=x+12+i*30;rrect(g,px,H-52,6,36,2);g.fill();g.fillRect(px,H-36,22,4);g.fillRect(px+18,H-36,4,18)}
      const cx=x+134+h1(id)*20;g.fillRect(cx-1.4,H-66,2.8,50);g.fillRect(cx-13,H-66,26,2.6);for(const d of [-12,0,12]){g.fillStyle='#d8ccb0';g.fillRect(cx+d-1.4,H-75,2.8,9);g.fillStyle=rgrad(g,cx+d,H-79,13,['rgba(255,220,120,.75)','rgba(255,150,50,.2)','rgba(255,150,50,0)']);ell(g,cx+d,H-79,13,13);g.fill();ell(g,cx+d,H-78,1.3,2.8);g.fillStyle='#fff2b0';g.fill();g.fillStyle='#120b08'}}}]};

const THEMES_DARK=Object.fromEntries(Object.entries(THEMES_NORWAY).map(([k,v])=>[k,darkTheme(v)]));

const STYLES={
  norway:{themes:THEMES_NORWAY,bg:BG_NORWAY,hero:PAL_HERO_NORWAY,frost:PAL_FROST_NORWAY,pennant:drawPennant,hut:drawHut,flag:'norway'},
  colorful:{themes:THEMES_COLORFUL,bg:BG_COLORFUL,hero:PAL_HERO_COLORFUL,frost:PAL_FROST_COLORFUL,pennant:drawPennantClassic,hut:drawHutClassic,flag:'plain'},
  dark:{themes:THEMES_DARK,bg:BG_NORWAY,hero:PAL_HERO_NORWAY,frost:PAL_FROST_NORWAY,pennant:drawPennant,hut:drawHut,flag:'norway',
        bgTint:'rgba(6,10,28,.58)',tileTint:'rgba(6,10,28,.28)'},
};
let STYLE=null;
function useStyle(name){
  STYLE=Object.assign({name},STYLES[name]);
  THEMES=STYLE.themes;BG=STYLE.bg;PAL_HERO=STYLE.hero;PAL_FROST=STYLE.frost;
}
// washes over everything already drawn on a canvas (for the Dark look)
function tint(c,col){if(!col)return c;const g=c.getContext('2d');g.save();g.setTransform(1,0,0,1,0,0);
  g.globalCompositeOperation='source-atop';g.fillStyle=col;g.fillRect(0,0,c.width,c.height);g.restore();return c}

// ---------- the checkpoint: a short pole with a long, tapering pennant (a vimpel) ----------
function drawCheckpointPole(g){
  g.fillStyle=grad(g,-0.9,0,0.9,0,['#7a5a3a','#d8b480','#6a4a2a']);g.fillRect(-0.9,-52,1.8,52);
  ell(g,0,-53.4,1.8,1.8);fs(g,rgrad(g,-0.5,-54,2.4,['#fffbe0','#ffd040','#b07a10']),OUT,0.4);
  rrect(g,-3,-2,6,2.4,0.8);fs(g,'#5a4a3a',OUT,0.3);
}
// hangs from the pole at (0,0) and flies to the left, waving with phase k
function drawVimpel(g,k,col,flag){
  const wv=n=>Math.sin(k+n)*1.3;
  const shape=()=>{g.beginPath();g.moveTo(-1,0);g.quadraticCurveTo(-10,wv(0)+0.6,-24,3+wv(1));g.quadraticCurveTo(-10,5.6+wv(2)*0.6,-1,7);g.closePath()};
  shape();fs(g,col);
  g.save();shape();g.clip();
  if(flag==='norway'){g.fillStyle='#ffffff';g.fillRect(-7,-4,3.2,14);g.fillRect(-30,2.2+wv(0.5)*0.5,30,2.6);
    g.fillStyle='#00205b';g.fillRect(-6.2,-4,1.6,14);g.fillRect(-30,2.7+wv(0.5)*0.5,30,1.4)}
  else{g.fillStyle='rgba(255,255,255,.85)';g.fillRect(-30,2.6+wv(0.5)*0.5,30,1.4)}
  g.restore();
  shape();g.strokeStyle=OUT;g.lineWidth=0.45;g.stroke();
}
