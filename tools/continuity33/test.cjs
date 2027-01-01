const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const html=fs.readFileSync(process.argv[2],'utf8'),code=html.match(/<script>([\s\S]*)<\/script>/)[1]
let store={}
function simulate(innerWidth,blocked=false){
 function element(){
    return {children:[],textContent:'',append(...kids){this.children.push(...kids)},replaceChildren(){this.children=[]},
      add(child){this.append(child)},scrollIntoView(){},setAttribute(k,v){this[k]=v},click(){if(!this.disabled&&!this.hidden)this.onclick()}}
 }
 let els=Object.fromEntries([...html.matchAll(/ id="(\w+)"/g)].map(m=>[m[1],element()]))
 const storage=blocked?{getItem(){throw Error()},setItem(){throw Error()}}:{getItem:k=>store[k],setItem:(k,v)=>store[k]=v}
 let browser={document:{documentElement:{},getElementById:k=>els[k],createElement:element},localStorage:storage,innerWidth,confirm:()=>true,Option:function(t,v){this.value=v}}
 vm.runInNewContext(code,browser)
 assert.equal(els.strip.children.length,9);assert.equal(els.cases.children.length,8)
 return els
}
for(const locale of [0,1])for(const size of [390,1300]){
 store={}
 const ui=simulate(size);ui.reset.click()
 assert.equal(ui.brand.textContent,'Office of Continuity')
 if(locale)ui.switch.click()
 assert.equal(ui.brand.textContent,locale?'Бюро «Контур»':'Office of Continuity')
 const replies=new Set(),memos=new Set(),outcomes=new Set()
 assert.equal(ui.phone.hidden,true)
 for(let j=0;j<9;j++){
   assert.equal(ui.strip.children[j]['aria-current'],'true')
   for(const option of ui.cases.children){
     assert.equal(option.value%9,j)
     ui.cases.onchange({target:option})
     assert.equal(ui.evidence.children.length,12)
     replies.add(ui.reply.textContent);memos.add(ui.memo.textContent)
   }
   const key=['DONTREPLY','НЕОТВЕЧАЙ'][locale][j]
   ui.keys.children.find(b=>b.textContent!==key).click()
   assert.match(ui.question.textContent,/осталась|Still there/)
   assert.equal(ui.next.hidden,true)
   ui.keys.children.find(b=>b.textContent===key).click()
   assert.equal(ui.strip.children[j].children[0].textContent,key)
   assert.equal(ui.phone.hidden,j!==8)
   assert.equal(ui.next.hidden,false);ui.switch.click()
   assert.equal(ui.strip.children[j].children[0].textContent,['DONTREPLY','НЕОТВЕЧАЙ'][1-locale][j])
   ui.switch.click();ui.next.click()
 }
 assert.equal(replies.size,72);assert.equal(memos.size,72)
 for(let i=0;i<3;i++){
   assert.equal(ui.keys.children.length,3);ui.keys.children[i].click()
   outcomes.add(ui.transcript.children[3].textContent)
   ui.keys.children[0].click()
 }
 assert.equal(outcomes.size,3)
 const reloaded=simulate(size)
 assert.equal(reloaded.brand.textContent,ui.brand.textContent);assert.equal(reloaded.phone.hidden,false);reloaded.phone.click();assert.equal(reloaded.keys.children.length,3)
 assert.equal(simulate(size,true).phone.hidden,true)
 console.log(locale?'ru':'en',size,'72 cases, 9 broadcasts, wrong guesses, reload, offline storage fallback and 3 endings OK')
}
