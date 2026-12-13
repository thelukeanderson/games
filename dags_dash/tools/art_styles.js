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
