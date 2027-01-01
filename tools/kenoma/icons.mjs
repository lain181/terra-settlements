// Original 16x16 sprites. Render via Node using only the built-in PNG primitives.
import fs from "node:fs";
import { deflateSync, crc32 } from "node:zlib";
import {fileURLToPath} from "node:url";
const dir=fileURLToPath(new URL('../../src/main/resources/assets/terra_settlements/',import.meta.url));
const word=x=>{let b=Buffer.alloc(4);b.writeUInt32BE(x);return b};
function chunk(tag,data){let a=Buffer.concat([Buffer.from(tag),data]);return Buffer.concat([word(data.length),a,word(crc32(a))])}
const gold='ffc654',p={'.':'00000000',k:'291c25',b:'633e32',s:'ac7247',p:'e2b060',h:'fff2b9',d:'926550',a:'e7cb8a',w:'fff7d7',g:gold,l:'614535'};
const scroll=[
'..kkkkkkkkkkkk..',
'.kghhhhhhhhhhgk.',
'.kpsssssssssspk.',
'..kbawwwwwwabk..',
'...ksappppassk..',
'...kawwwwwwabk..',
'...ksppkkkkpak..',
'..kkkkk1771kkk..',
'..kggk177771ggk.',
'..kkkk127721kk..',
'...kaak1221kab..',
'...ksk2k1k2kbk..',
'..kbak1kak1kbk..',
'.kghhhhhhhhhhgk.',
'.kpsssssssssspk.',
'..kkkkkkkkkkkk..'];
const book=[
'.....kkkkkkkk...',
'....kwhhhhhhbk..',
'...kawwaaaabbk..',
'..kkkkkkkkkk1k..',
'..kg777777kg2k..',
'..k21777771k2k..',
'..k2177h771k2k..',
'..kg17hgh71g2k..',
'..k21hgbgh1k2k..',
'..k217hgh71k2k..',
'..k2177h771k2k..',
'..kg1777771g2k..',
'..k21777771k2k..',
'..kgkkkkkkkgk...',
'..kkkkkkkkkk....',
'................'];
for (const [i,c] of ['9a2a27','009f92','7c63cd','d3451a','6c7378','435681','321934','137568','4267ac','8a573c','462344','8b1d39'].entries()){
 let id=i<7?'seal'+(i+1):['begin','route','leaf','apoc','epilogue'][i-7];
 let shade=(a,b)=>Buffer.from([...Buffer.from(c,'hex')].map(v=>Math.round(v*a+255*b))).toString('hex');
 let pal={...p,1:shade(.48,0),2:c,7:shade(.77,.23)};
 let rows=i<7?scroll.slice():book;
 if(i<7){
  let marks=['...g...','..g.g..','..ggg..','.gg.gg.','.ggggg.','ggg.ggg','ggggggg'][i];
  rows[5]='...ka'+marks.replaceAll('.','w').replaceAll('g','1')+'bk..';
 }
 const raw=Buffer.concat(rows.map(s=>{if(s.length!==16)throw Error(s);return Buffer.from('00'+[...s].map(k=>pal[k].length===6?pal[k]+'ff':pal[k]).join(''),'hex')}));
 const png=Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',Buffer.concat([word(16),word(16),Buffer.from([8,6,0,0,0])])),chunk('IDAT',deflateSync(raw)),chunk('IEND',Buffer.alloc(0))]);
 const model='terra_settlements:item/kenoma/'+id;
 for(const [folder,ext,body] of [['textures/item/kenoma/','png',png],['models/item/kenoma/','json',JSON.stringify({parent:'minecraft:item/generated',textures:{layer0:model}})],['items/kenoma/','json',JSON.stringify({model:{type:'minecraft:model',model}})]]){
   fs.mkdirSync(dir+folder,{recursive:true});fs.writeFileSync(dir+folder+id+'.'+ext,body);
 }
}
