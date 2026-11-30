"""Cloud response diagnostics and complete batch revision projection."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'hostedai.js').read_text(encoding='utf-8')
code=src[src.index(' function checkedReport('):src.index(' async function generate(')]
tests=r"""
const assert=require('node:assert/strict');
const cloudError=(code,msg)=>Object.assign(Error(msg),{code});
const report={term_coverage:{visible:['ВВП'],notes_only:[],absent:['Индекс']},source_audit:{supported_slides:[2],without_quote:[3,4,5],visible_unmatched:[],notes_unmatched:[]},content_defects:{filler_rows:[],duplicate_rows:[],repeated_theses:[],similar_theses:[],title_only:[],markup:[]},literal_cleanup:[2],review_status:'improved',private:'do not expose'};
let out=checkedReport(report,5);
assert.equal(out.term_coverage.visible[0],'ВВП');assert.equal(out.review_status,'improved');
assert(!Object.hasOwn(out,'private'));assert.equal(out.source_audit.supported_slides[0],2);
assert.equal(out.content_defects.markup.length,0);assert.equal(out.literal_cleanup[0],2);
assert.notEqual(out.term_coverage.visible,report.term_coverage.visible);
for(const v of [null,[],{},'bad',{term_coverage:{visible:null,notes_only:[],absent:[]}},{literal_cleanup:[6]},{literal_cleanup:[2,2]},{review_status:'random'},{term_coverage:{visible:['A'],absent:['A'],notes_only:[]}},{source_audit:{supported_slides:[2],without_quote:[2],visible_unmatched:[],notes_unmatched:[]}}])assert.equal(checkedReport(v,5),null);
const targets=[{id:2,limit:10},{id:5,limit:20}];
assert.deepEqual(checkedBatch({revisions:[{id:5,text:'Б',extra:true},{id:2,text:'А'}]},targets),[{id:2,text:'А'},{id:5,text:'Б'}]);
for(const revisions of [[],[{id:2,text:'А'},{id:2,text:'Б'}],[{id:2,text:'А'},{id:9,text:'Б'}],[{id:2,text:'x'.repeat(11)},{id:5,text:'Б'}],[{id:2,text:' '},{id:5,text:'Б'}],null])assert.throws(()=>checkedBatch({revisions},targets),{code:'output'});
console.log('PASS: bounded cloud diagnostics and complete batch revision validation');
"""
subprocess.run(['node','-e',code+tests],cwd=ROOT,check=True)
