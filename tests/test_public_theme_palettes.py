"""Theme selection is deterministic, accessible and genre-aware."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
const assert=require('node:assert/strict');
const fs=require('node:fs');
const s=fs.readFileSync('app.js','utf8');
const pure=s.slice(s.indexOf('const themes='),s.indexOf('// Shared definitions:'))+
 s.slice(s.indexOf('function contrast('),s.indexOf('function warnings('))+
 s.slice(s.indexOf('function rankGenThemes('),s.indexOf('window.publicThemeChoices='));
const {themes,contrast,publicThemeChoices,recommendPublicTheme}=new Function(pure+';return {themes,contrast,publicThemeChoices,recommendPublicTheme}')();
const cases=[
 ['История древнего мира','auto','system-journal-sepia'],
 ['Искусство и живопись','creative','system-journal-gallery'],
 ['Космос и галактики','auto','system-studio-space'],
 ['Школьное образование','learning','system-academic-classroom'],
 ['Правовое регулирование','research','system-academic-law'],
 ['Экономика и финансы','report','system-brief-economy'],
 ['Леса и растения','auto','system-atlas-botany'],
 ['Морские экосистемы и океан','auto','system-atlas-sea']
];
for(const [topic,genre,id] of cases){
 const choices=publicThemeChoices(topic,genre);
 assert.equal(choices[0].id,id);
 assert.equal(recommendPublicTheme(topic,genre).id,id);
 assert.equal(new Set(choices.map(t=>t.id)).size,choices.length);
 assert(choices.every(t=>t.family===choices[0].family));
 assert(choices.every(t=>contrast(t.bg,t.fg)>=4.5&&contrast(t.bg,t.ac)>=4.5));
 assert.deepEqual(publicThemeChoices(topic,genre),choices);
}
assert.equal(new Set(themes.map(t=>t.id)).size,themes.length);
assert.equal(publicThemeChoices('','auto')[0].id,'system-journal');
console.log('PASS: theme recommendations, family consistency, contrast, unique IDs and deterministic previews');
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
