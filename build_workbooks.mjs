import fs from 'node:fs/promises';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const base=process.argv[2];const specs=JSON.parse(await fs.readFile(base+'/code/workbook_spec.json','utf8'));
const col=i=>{let s='';for(i++;i;i=Math.floor((i-1)/26))s=String.fromCharCode(65+(i-1)%26)+s;return s};
function fill(w,spec){
 const s=w.worksheets.getItem(spec.name),n=spec.headers.length,last=col(n),end=5+spec.rows.length;
 s.showGridLines=false;s.getRange('A:A').format.columnWidth=2.83203125;
 s.getRange('B2').values=[[spec.name+' | TITAN']];s.getRange('B2').format.font={name:'Helvetica Neue',size:14,bold:true,color:'#233B50'};
 s.getRange('B3').values=[[spec.name]];s.getRange('B3').format.font.italic=true;s.getRange('B3').format.font={name:'Helvetica Neue',size:10,color:'#637A83'};
 s.getRange('B5:'+last+'5').values=[spec.headers];s.getRange('B5:'+last+'5').format={fill:'#233B50',font:{name:'Helvetica Neue',size:10,color:'#FFFFFF',bold:true},horizontalAlignment:'center',verticalAlignment:'center',wrapText:true,rowHeight:34};
 let range=s.getRange('B6:'+last+end);
 range.values=spec.rows.map(row=>row.map(v=>typeof v==='string'&&v.startsWith('=')?null:v));
 range.format.font={name:'Helvetica Neue',size:10,color:spec.raw?'#184DA0':'#1D313B'};range.format.rowHeight=14;
 for(let j=0;j<n;j++){
 let width=j===0?29:Math.max(16,Math.min(27,spec.headers[j].length+4));
 if(spec.name==='START.HERE'&&j===1)width=110; if(spec.name.includes('Matrix')||spec.name.includes('Claims')||spec.name==='Relative Obligations'||spec.name==='Conditional Defaults')width=j===0?25:13;
 if(spec.name==='Controls'&&j===2)width=55;
 if(spec.name==='Dashboard'&&j===2)width=75; if(spec.name==='Active Stress'&&j===2)width=75; if(spec.name==='Cover'&&j===1)width=65; if(spec.name==='Dashboard'&&j===0)width=40; if(spec.name==='Dashboard'&&j===1)width=30;
 if(spec.name==='Validation'&&j===2)width=45;
 s.getRange(col(j+1)+':'+col(j+1)).format.columnWidth=width;
 const rr=s.getRange(col(j+1)+'6:'+col(j+1)+end);
 if(j>0)rr.setNumberFormat('#,##0.0000;(#,##0.0000);0.0000');
 if(/(^|_)(irr|probability|rate|share|utilisation|inflation|wacc|mult|growth|discount)(_|$)/i.test(spec.headers[j]))rr.setNumberFormat('0.0000');
 }
 // Write formulas columnwise in contiguous groups to keep creation fast.
 for(let j=0;j<n;j++){
  let i=0;while(i<spec.rows.length){
   if(typeof spec.rows[i][j]!=='string'||!spec.rows[i][j].startsWith('=')){i++;continue;}
   let a=i;while(i<spec.rows.length&&typeof spec.rows[i][j]==='string'&&spec.rows[i][j].startsWith('='))i++;
   let rr=s.getRange(col(j+1)+(a+6)+':'+col(j+1)+(i+5));rr.formulas=spec.rows.slice(a,i).map(r=>[r[j]]);rr.format.font.color='#176A40';
  }
 }
 if(spec.name==='Dashboard'){s.getRange('C6').format.fill='#FFE4B7';s.getRange('C6').setNumberFormat('0');s.getRange('C21').setNumberFormat('0.0%');s.getRange('C6').dataValidation={rule:{type:'whole',operator:'between',formula1:1,formula2:42}};}
 s.getRange('B2:'+last+'2').format.borders={bottom:{style:'thin',color:'#A8BAC9'}};if(spec.name!=='Cover'&&spec.name!=='Dashboard')s.freezePanes.freezeRows(5);
 if(spec.name==='Cover'){s.getRange('B2:J22').format.fill='#E8F0F5';s.getRange('B2').values=[['TITAN']];s.getRange('B2').format.font={name:'Helvetica Neue',size:30,bold:true,color:'#233B50'};s.getRange('B2:J2').format.rowHeight=40;s.getRange('B3').values=[['Integrated Financial Intelligence & Enterprise Decision OS']];s.getRange('B3').format.font={name:'Helvetica Neue',size:16,color:'#233B50'};s.getRange('B3:J3').format.rowHeight=27;s.getRange('F5:J22').format.fill='#B4CAD9';} 
}
const w=Workbook.create({defaultFont:'Helvetica Neue'});
for(let q of specs)w.worksheets.add(q.name);
for(let q of specs)fill(w,q);
w.calculationSettings={...w.calculationSettings,mode:'autoNoTable'};
w.recalculate();
const dashboard=w.worksheets.getItem('Dashboard');const control=dashboard.getRange('C6');
for(const idx of [1,2,41,42]){control.values=[[idx]];w.recalculate();console.log('CASE',idx,JSON.stringify(dashboard.getRange('B6:C23').values));console.log('CHECKS',idx,JSON.stringify(w.worksheets.getItem('Live Checks').getRange('D6:F10').values));}
control.values=[[1]];w.recalculate();
console.log('BASE',JSON.stringify(dashboard.getRange('B6:C23').values));console.log('DCF',JSON.stringify(w.worksheets.getItem('DCF Summary').getRange('B6:L8').values));console.log('FORECAST',JSON.stringify(w.worksheets.getItem('Forecast').getRange('B6:J7').values));
const file=await SpreadsheetFile.exportXlsx(w);await file.save(base+'/model/TITAN_Financial_Model.xlsx');
for(const nm of specs.map(s=>s.name))try{let b=await w.render({sheetName:nm,range:nm==='Dashboard'?'A1:D23':'A1:E12',scale:.7});await fs.mkdir(base+'/../previews',{recursive:true});await fs.writeFile(base+'/../previews/'+nm+'.png',new Uint8Array(await b.arrayBuffer()));}catch(e){console.log('render error',nm,String(e))}
const vs=JSON.parse(await fs.readFile(base+'/code/validation_spec.json','utf8'));
const v=Workbook.create({defaultFont:'Helvetica Neue'});v.worksheets.add('Summary');v.worksheets.add('Validation');
fill(v,{name:'Summary',headers:['Metric','Value'],rows:[['Workbook sample',vs.length],['Pass',`=COUNTIF(Validation!H6:H${vs.length+5},"PASS")`],['Fail',`=COUNTIF(Validation!H6:H${vs.length+5},"FAIL")`],['Full tests','See validation_cases.csv'],['Method','Accounting, valuation, risk, contagion, simulation and optimisation']]});
fill(v,{name:'Validation',headers:['Case ID','Group','Description','Expected','Actual','Tolerance','Status'],rows:vs.map((r,i)=>[...r.slice(0,6),`=IF(ABS(F${i+6}-E${i+6})<=G${i+6},"PASS","FAIL")`])});
v.worksheets.getItem('Validation').getRange('E6:G'+(vs.length+5)).setNumberFormat('0.000000000');
v.recalculate();console.log('VALIDATION',v.worksheets.getItem('Summary').getRange('B6:C10').values);
const vf=await SpreadsheetFile.exportXlsx(v);await vf.save(base+'/validation/TITAN_Validation.xlsx');
