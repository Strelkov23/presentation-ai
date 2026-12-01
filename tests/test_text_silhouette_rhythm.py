"""Verify slide-wide rhythm selection with the production finishing algorithm.

Composition generation and geometry measurements are simulated here; the test
checks control flow, content preservation, and actual selected geometries.
"""
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
src=(root/'design.js').read_text(encoding='utf-8')
code=src[src.index('function editorialFamily('):src.index('window.finishNewDeck=')]
code+=src[src.index('function designRhythm('):src.index('// Read-only deck-wide textual diagnostics')]
setup=r"""
const assert=require('node:assert/strict');
const window={},$=()=>({checked:true}),lines=s=>s.split('\n').filter(Boolean);
const validate=x=>JSON.parse(JSON.stringify(x)),validTheme=t=>t;
const repairProtected=s=>s.layout==='free'||!!s.protected;
const checkedLayout=s=>s,repairOne=()=>null,repairIssues=s=>s.invalid?['bad']:[],
 editorialCover=()=>null,editorialRole=()=>null,structuredEditorial=()=>null,systemComposition=()=>null,
 preferredCover=()=>null,explanationPattern=()=>null,rhetoricalRole=()=>null;
const safeVisual=(s,n)=>n&&['heading','body','notes','source'].every(k=>s[k]===n[k])?n:null;
const candidate=(s,x,kind)=>({...s,layout:'free',elements:[
 {kind:'text',text:s.heading,x:5,y:5,w:90,h:10},
 {kind:'text',text:s.body,x,y:25,w:40,h:50},
 {kind:'rect',x:0,y:0,w:1,h:1,color:kind}
]});
const theme={id:'base',art:'editorial',bg:'#ffffff',fg:'#222222',ac:'#336699',font:'Arial'};
window.autoVisualCandidate=(s,t,structured)=>structured?null:candidate(s,45,'cards');
window.rankedAutoVisualCandidate=(s,t,structured)=>structured?null:{slide:candidate(s,45,'cards'),styleKey:'cards:adaptive'};
window.autoIconCandidate=(s,t,i,used)=>({slide:candidate(s,5,'icon'),id:'icon'+i});
window.editorialCandidate=(s,t,v)=>candidate(s,v===3?5:25,'editorial');
"""
tests=r"""
const one={slide:candidate({heading:'A',body:'B'},5,'icon')},two={slide:candidate({heading:'A',body:'B'},25,'editorial')},three={slide:candidate({heading:'A',body:'B'},45,'cards')};
const sig=textSilhouette;
assert.equal(sig(one.slide),sig(candidate({heading:'Changed',body:'New'},6,'different')));
assert.notEqual(sig(one.slide),sig(two.slide));
assert.equal(chooseRhythmicVisual([one,two],new Map(),sig(one.slide),'calm'),one);
assert.equal(chooseRhythmicVisual([one,two],new Map(),sig(one.slide),'balanced'),two);
assert.equal(chooseRhythmicVisual([one,two,three],new Map([[sig(one.slide),1],[sig(two.slide),1]]),'','varied'),three);
assert.equal(chooseRhythmicVisual([one,two],new Map([[sig(one.slide),1]]),'','balanced'),two);
assert.equal(chooseRhythmicVisual([one,two],new Map([[sig(one.slide),2]]),'','balanced'),two);
assert.equal(chooseRhythmicVisual([one],new Map([[sig(one.slide),3]]),sig(one.slide),'varied'),one);
assert.equal(chooseRhythmicVisual([],new Map(),'','varied'),null);
assert.equal(chooseRhythmicVisual([one,two,three],new Map(),[sig(two.slide),sig(one.slide)],'balanced'),three);
const near={slide:candidate({heading:'A',body:'B'},10,'near')};
assert(similarSilhouette(sig(one.slide),sig(near.slide)));
assert.equal(chooseRhythmicVisual([one,near,two],new Map([[sig(one.slide),1]]),[sig(one.slide)],'varied'),two);
let aliases=0;function* duplicates(){for(let i=0;i<100;i++){aliases++;yield one}}
assert.equal(chooseRhythmicVisual(duplicates(),new Map([[sig(one.slide),1]]),[sig(one.slide)],'varied'),one);
assert(aliases<=37);
assert.equal(designRhythm({theme,slides:[one.slide,near.slide,two.slide]}).distinct_text_arrangements,2);
assert.deepEqual(designRhythm({theme,slides:[one.slide,near.slide,two.slide]}).adjacent_similar_text_arrangements,[[1,2]]);
let calls=0;function* lazy(){calls++;yield one;calls++;yield two}
assert.equal(chooseRhythmicVisual(lazy(),new Map(),'','varied'),one);assert.equal(calls,1);
const original={theme,slides:Array.from({length:3},(_,i)=>({layout:'body',heading:'Тема '+i,body:'Тезис '+i,notes:'Пояснение '+i,source:'Источник',elements:[]}))};
const snapshot=JSON.stringify(original);
const varied=finishNewDeck(original,3,true,{rhythm:'varied'});
assert.equal(varied.deck.slides.length,3);
assert.equal(new Set(varied.deck.slides.map(sig)).size,3);
assert.deepEqual(varied.imageCandidates,[0,1,2]);
assert(varied.report.includes('геометрий текстовых блоков 3'));
assert(varied.report.includes('тематических пиктограмм 1'));
assert.equal(JSON.stringify(original),snapshot);
for(let i=0;i<3;i++)for(const key of ['heading','body','notes','source'])assert.equal(varied.deck.slides[i][key],original.slides[i][key]);
const calm=finishNewDeck(original,3,true,{rhythm:'calm'});
assert.equal(new Set(calm.deck.slides.map(sig)).size,1);
assert.deepEqual(designRhythm(calm.deck).adjacent_text_repeats,[[1,2],[2,3]]);
assert.equal(designRhythm(calm.deck).largest_text_silhouette_group,3);
assert.equal(designRhythm(varied.deck).unique_text_silhouettes,3);
assert.deepEqual(designRhythm(varied.deck).adjacent_text_repeats,[]);
const protectedSlide={...one.slide,protected:true};
const protectedDeck=finishNewDeck({theme,slides:[protectedSlide,...original.slides.slice(0,2)]},3,true,{rhythm:'varied'});
assert.deepEqual(protectedDeck.deck.slides[0],protectedSlide);
assert.notEqual(sig(protectedDeck.deck.slides[1]),sig(protectedSlide));
const structuredSource={...original.slides[0],body:'Explicit structure'};
window.rankedAutoVisualCandidate=(s,t,structured)=>structured?{slide:candidate(s,5,'structure'),styleKey:'process:adaptive'}:null;
const structuredDeck=finishNewDeck({theme,slides:[protectedSlide,structuredSource]},2,true,{rhythm:'varied'});
assert.equal(sig(structuredDeck.deck.slides[1]),sig(protectedSlide));
assert.deepEqual(structuredDeck.imageCandidates,[]);
console.log('PASS: cross-family geometry rhythm, protection, structured priority and reporting');
"""
subprocess.run(['node','-e',setup+code+tests],check=True)
