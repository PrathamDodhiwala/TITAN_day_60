/* Lightweight DOM/canvas harness. Tests all templates, state switching and graph calls; not a browser layout test. */
const fs=require('fs'),vm=require('vm');
const initial=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const elements=new Map();
const numCalls=new Set(['moveTo','lineTo','arc','fillRect','scale','fillText','clearRect']);
function el(id){
 if(!elements.has(id)){
  let obj={id,value:'',textContent:'',clientWidth:id==='network'?900:600,clientHeight:id==='network'?520:244,classList:{toggle(){}},setAttribute(){},querySelectorAll(){return []},getBoundingClientRect(){return {left:0,top:0}},getContext(){return new Proxy({}, {get(o,k){return (...args)=>{if(numCalls.has(k)&&args.filter(a=>typeof a==='number').some(a=>!Number.isFinite(a)))throw Error('Invalid canvas coordinate '+k)}}})}};
  Object.defineProperty(obj,'innerHTML',{get(){return this.html||''},set(v){this.html=v;for(const m of v.matchAll(/\bid="([^"]+)"/g))el(m[1]);}});elements.set(id,obj)
 }return elements.get(id)
}
const doc={getElementById:el,querySelectorAll:()=>[],querySelector:()=>el('brand')};
const ctx={document:doc,window:{addEventListener(){},scrollTo(){}},devicePixelRatio:1,requestAnimationFrame:f=>f(),fetch:async()=>({ok:true,json:async()=>initial}),console};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(__dirname+'/web/app.js','utf8'),ctx);
setTimeout(()=>{
 for(let i=0;i<10;i++){vm.runInContext('navigate('+i+')',ctx);const html=el('main').innerHTML; if(!html.includes('<h1>')||html.includes('undefined')||html.includes('NaN'))throw Error('Invalid view '+i); console.log('View '+i+' rendered ('+html.length+' chars)')}
 vm.runInContext("entity='TTN03';account=entity;year=2036;navigate(1);navigate(5);entity='TTN08';inspector();drawNet();navigate(6);navigate(7);distMetric='economic_loss';navigate(7);objective='risk_utility';navigate(8)",ctx)
 console.log('PASS: all 10 view templates, chart drawing, network drawing, entity, year and metric selection.')
},100)
