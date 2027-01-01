const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const html=fs.readFileSync(process.argv[2],'utf8'),code=html.match(/<script>([\s\S]*)<\/script>/)[1]
let store={}
function simulate(innerWidth,blocked=false){
 function element(){
    return {children:[],textContent:'',classList:{toggle(){}},append(...kids){this.children.push(...kids)},replaceChildren(){this.children=[]},
      add(child){this.append(child)},scrollIntoView(){},setAttribute(k,v){this[k]=v},click(){if(!this.disabled&&!this.hidden)this.onclick()}}
 }
 let els=Object.fromEntries([...html.matchAll(/ id="(\w+)"/g)].map(m=>[m[1],element()]))
 const storage=blocked?{getItem(){throw Error()},setItem(){throw Error()}}:{getItem:k=>store[k],setItem:(k,v)=>store[k]=v}
 let browser={document:{body:element(),documentElement:{},getElementById:k=>els[k],createElement:element,addEventListener(){}},localStorage:storage,innerWidth,confirm:()=>true,Option:function(t,v){this.value=v}}
 vm.runInNewContext(code,browser)
 return els
}
for(const size of [390,1300]){
 store={}
 const ui=simulate(size)
 for(const lang of [0,1]){
  if(lang)ui.lang.click()
  for(let n=0;n<2;n++){
   ui['story'+n].click();ui.reset.click()
   assert.equal(ui.prev.disabled,true)
   const len=[28,28][n];assert.equal(ui.choose.children.length,len)
   const lead=ui.text.textContent;ui.pin.click()
   for(let j=0;j<len;j++){
     assert.equal(+ui.choose.value,j)
     assert.equal(ui.other.textContent,lead)
     assert.equal(/[а-яё]/i.test(ui.text.textContent),!!lang)
     assert.ok(ui.head.textContent&&ui.text.textContent)
     if(j===6){
       const now=simulate(size)
       assert.equal(now.text.textContent,ui.text.textContent);assert.equal(now.other.textContent,lead)
       ui.lang.click();assert.notEqual(ui.other.textContent,lead);ui.lang.click()
     }
     ui.next.click()
   }
   assert.equal(ui.text.textContent,lead)
   let found=new Set()
   for(let j=0;j<9;j++){ui.towns.children[j].click();found.add(ui.other.textContent)}
   assert.equal(found.size,9)
   ui.remove.click();assert.equal(ui.remove.hidden,true)
   ui.choose.onchange({target:{value:'4'}});ui.prev.click();assert.equal(ui.choose.value,3)
  }
  console.log(size,lang?'ru':'en','56 leaves, 18 exhibits, page pinning, switch, restore and navigation OK')
 }
 assert.equal(simulate(size,true).choose.value,0)
}
