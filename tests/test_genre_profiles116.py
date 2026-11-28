from pathlib import Path
import re,sys
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pipeline
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page()
    p.set_content(html)
    for genre in pipeline.GENRES:
        profiles=p.evaluate('g=>generationProfiles(g)',genre)
        assert len(profiles)==3 and len({v[0] for v in profiles})==3
        assert all(v[0] in pipeline.PERSPECTIVES for v in profiles)
    assert p.evaluate("generationProfiles('story').map(x=>x[0])")==['narrative','chronology','thematic']
    assert p.evaluate("generationProfiles('product').map(x=>x[0])")==['audience','concept','practical']
    assert 'вымысел допустим' in pipeline.topic_guidance([], 'story')
    assert 'концептуальное объяснение' in pipeline.topic_guidance([], 'research')
    b.close()
    print('PASS: genre-specific profile mapping and source-free creative guidance')
