// Exercise the complete inline reader script with a small DOM stand-in.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const html=fs.readFileSync(process.argv[2],'utf8'),code=html.match(/<script>([\s\S]*)<\/script>/)[1]
let store={}
function simulate(innerWidth){
 function element(){
    return {options:[],style:{},classList:{add(){},remove(){},toggle(){}},add(o){this.options.push(o)},focus(){},scrollIntoView(){},setAttribute(k,v){this[k]=v},click(){if(!this.disabled)this.onclick()}}
 }
 let els=Object.fromEntries([...html.matchAll(/ id="(\w+)"/g)].map(m=>[m[1],element()]))
 let groups={'nav button':[1,2,3,4].map(element),'.freq button':[1,2,3].map(element)}
 let browser={document:{getElementById:k=>els[k],querySelectorAll:s=>groups[s],querySelector:element},localStorage:{getItem:k=>store[k],setItem:(k,v)=>store[k]=v,removeItem:k=>delete store[k]},innerWidth,confirm:()=>true,scrollTo(){},Option:function(t,v){this.v=v}}
 vm.runInNewContext(code,browser)
 assert.equal(els.cases.options.length,9)
 assert.equal(els.series.options.length,8)
 assert.equal(els.case.textContent,'Постельное право')
 return {els,groups}
}
for(let size of [1330,390]){
 const {els,groups}=simulate(size)
 els.clear.click()
 assert.equal(els.count.textContent,'0 / 9')
 assert.equal(els.secret.style.display,'none')
 const titles=new Set(),voices=new Set(),endings=new Set()
 for(let i=0;i<72;i++){
   if(i%9===0)els.series.onchange({target:{value:i}})
   else els.cases.onchange({target:{value:i}})
   titles.add(els.case.textContent)
   for(let j=0;j<3;j++){assert.match(els.readout.innerHTML,/УЛИКА/);els.next.click()}
   let hits=0
   for(let button of groups['.freq button']){
     button.click();assert.match(els.readout.innerHTML,/РАСШИФРОВКА/)
     voices.add(els.readout.innerHTML.match(/<blockquote>(.*?)<\/blockquote>/)[1])
     if(els.readout.innerHTML.includes('Живой голос')){
       hits++;els.next.click();assert.match(els.readout.innerHTML,/ИЗ ТАЙНИКА/)
       endings.add(els.readout.innerHTML.match(/<blockquote>(.*?)<\/blockquote>/)[1])
       if(i%9===8)assert.equal((els.seals.innerHTML.match(/class="found"/g)||[]).length,9)
     }else{els.next.click();assert.match(els.readout.innerHTML,/СИГНАЛ/)}
   }
   assert.equal(hits,1)
   if(i<8)assert.equal(els.secret.style.display,'none')
 }
 assert.equal(titles.size,72);assert.equal(voices.size,216);assert.equal(endings.size,72)
 assert.equal(els.count.textContent,'9 / 9')
 assert.equal(simulate(size).els.count.textContent,'9 / 9')
 els.secret.click();assert.match(els.readout.innerHTML,/перемотай/)
 els.next.click();assert.match(els.readout.innerHTML,/УЛИКА/)
 console.log(size,'logic branch, 72 stories, 216 voices, 72 secrets, 8 series and final verified')
}
