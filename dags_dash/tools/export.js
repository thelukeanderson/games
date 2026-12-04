// Renders every piece of art in art.js (and bosses.js, map.js) to PNG strips and posts them to export_art.py.
// Each sprite is a strip of equal frames. The manifest records each frame's size and its anchor
// (the point the game places at the entity's feet, or centre), in pixels at export scale S.
'use strict';
const jobs=[];
// box is [x0,y0,x1,y1] in game units around the anchor at (0,0); frames is a list of draw functions
function sprite(name,box,frames,extra){jobs.push({name,box,frames,extra})}
const range=(n,f)=>Array.from({length:n},(_,i)=>f(i));
const STAND_K=i=>10+i*(TAU/0.25)/8;            // one full flop of the hat over 8 frames, never blinking

// --- Dag ---
for(const [name,pal,sc,box] of [
  ['hero_small',PAL_HERO,0.92,[-10,-19,10,2]],
  ['hero_big',PAL_HERO,1.4,[-14,-28,14,2]],
  ['hero_frost',PAL_FROST,1.4,[-14,-28,14,2]],
  ['hero_card',PAL_HERO,1.8,[-18,-36,18,2]]]){
  const at=fn=>g=>{g.scale(sc,sc);fn(g)};
  sprite(name+'_stand',box,range(8,i=>at(g=>drawHero(g,'stand',0,STAND_K(i),pal))));
  sprite(name+'_blink',box,[at(g=>drawHero(g,'stand',0,2,pal))]);
  sprite(name+'_walk',box,range(8,i=>at(g=>drawHero(g,'walk',i*TAU/8,STAND_K(i),pal))));
  sprite(name+'_jump',box,range(4,i=>at(g=>drawHero(g,'jump',0,STAND_K(i*2),pal))));
  sprite(name+'_skid',box,[at(g=>drawHero(g,'skid',0,STAND_K(0),pal))]);
}
// --- enemies and items ---
sprite('lemming_walk',[-11,-14,11,2],range(6,i=>g=>drawLemming(g,i*(TAU/0.3)/6,false)));
sprite('lemming_flat',[-11,-14,11,2],[g=>drawLemming(g,0,true)]);
sprite('snail_walk',[-10,-15,10,2],range(6,i=>g=>drawSnail(g,i*(TAU/0.2)/6)));
sprite('shell',[-8,-12,8,2],range(8,i=>g=>drawShell(g,i*TAU/8)));
sprite('shell_twitch',[-8,-12,8,2],[g=>{ell(g,0,-1,6,1.8);fs(g,'#8ad060');drawShell(g,0)}]);
sprite('hedgehog_walk',[-12,-15,12,2],range(6,i=>g=>drawHedgehog(g,i*(TAU/0.3)/6)));
sprite('berry',[-7,-16,7,1],[g=>drawBerry(g)]);
sprite('crystal',[-8,-16,8,1],range(12,i=>g=>drawCrystalF(g,i/12*Math.PI/3,Math.floor(i/2)%2)));
sprite('gem',[-6,-7,6,7],range(12,i=>g=>drawGem(g,0,0,i*TAU/12)));
sprite('snowshot',[-5,-5,5,5],range(8,i=>g=>drawSnowShot(g,i*TAU/8)));
// --- goal ---
sprite('pole',[-5,-10*T-7,5,1],[g=>drawPole(g)]);
for(const [name,th] of Object.entries(THEMES)){
  sprite('pennant_'+name,[-23,-4,1,18],range(8,i=>g=>drawPennant(g,i*TAU/8,th.banner)));
  sprite('hut_'+name,[-8,-73,72,1],[g=>drawHut(g,th)]);
  sprite('debris_'+name,[-4,-4,4,4],[g=>drawDebris(g,th)]);
}
// --- glows, tinted and faded by the game ---
sprite('glow_firefly',[-5,-5,5,5],[g=>drawGlow(g,5,'232,255,122')]);
sprite('glow_crystal',[-30,-30,30,30],[g=>drawGlow(g,30,'94,240,208')]);
sprite('glow_white',[-8,-8,8,8],[g=>drawGlow(g,8,'255,255,255')]);
if(typeof moreSprites==='function')moreSprites(sprite,range);

async function post(path,body){await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})}
async function run(){
  const manifest={scale:S,sprites:{},tiles:{},backgrounds:{}};
  for(const j of jobs){
    const [x0,y0,x1,y1]=j.box,fw=Math.ceil((x1-x0)*S),fh=Math.ceil((y1-y0)*S);
    const c=mkCanvas(fw*j.frames.length,fh),g=c.getContext('2d');
    j.frames.forEach((fn,i)=>{g.save();g.translate(i*fw-x0*S,-y0*S);g.scale(S,S);g.lineJoin=g.lineCap='round';fn(g);g.restore()});
    const file='sprites/'+j.name+'.png';
    await post('/save',{file,data:c.toDataURL('image/png')});
    manifest.sprites[j.name]={file,frames:j.frames.length,w:fw,h:fh,ax:-x0*S,ay:-y0*S,...(j.extra||{})};
  }
  for(const name of Object.keys(THEMES)){
    const t=tilesFor(name),out={};
    for(const [k,v] of Object.entries(t)){
      const list=Array.isArray(v)?v:[v];
      out[k]=[];
      for(let i=0;i<list.length;i++){
        const file=`tiles/${name}_${{'[':'pl_tl',']':'pl_tr','{':'pl_l','}':'pl_r'}[k]||k}${list.length>1?i:''}.png`;
        await post('/save',{file,data:list[i].toDataURL('image/png')});out[k].push(file)}
    }
    manifest.tiles[name]=out;
    const bg=bgFor(name),bgOut={sky:`bg/${name}_sky.png`,layers:[]};
    await post('/save',{file:bgOut.sky,data:bg.sky.toDataURL('image/png')});
    for(let i=0;i<bg.layers.length;i++){const {l,P,c}=bg.layers[i],file=`bg/${name}_layer${i}.png`;
      await post('/save',{file,data:c.toDataURL('image/png')});bgOut.layers.push({file,f:l.f,y0:l.y0,period:P})}
    bgOut.liveFirst=BG[name].liveFirst===undefined?null:BG[name].liveFirst;
    manifest.backgrounds[name]=bgOut;
  }
  manifest.themes=THEMES;
  await post('/done',manifest);
  document.body.textContent='done';
}
run().catch(e=>post('/done',{error:String(e&&e.stack||e)}));
