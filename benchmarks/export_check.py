"""Inspect the actual PPTX package, separately from browser geometry.

This verifies editable text, slide count, embedded pictures, notes and native
chart caches. It cannot certify rendering in Microsoft PowerPoint.
"""
from io import BytesIO
from collections import Counter
from base64 import b64decode
from hashlib import sha256
from decimal import Decimal, InvalidOperation
import re
from zipfile import ZipFile
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


def normalized(value):
    return ' '.join(str(value).split())


def expected_texts(slide, has_chart):
    """Expected editable text objects, not arbitrary substring matches."""
    layout=slide.get('layout','body')
    if layout == 'free':
        return [e.get('text','') for e in slide.get('elements',[])
                if e.get('kind') == 'text' and not e.get('hidden') and e.get('opacity',100)>0]
    fields=[slide.get(k,'') for k in ('heading','kicker','source')]
    body=slide.get('body','')
    if has_chart:
        return fields
    rows=[r.strip() for r in body.split('\n') if r.strip()]
    if layout=='body' and len(rows)<=8:
        return fields+rows
    if layout in ('process','metrics') and 1<=len(rows)<=4:
        parts=[[p.strip() for p in row.split('|')] for row in rows]
        if all(len(row)==2 and all(row) for row in parts):
            return fields+[p for row in parts for p in row]
    if layout=='comparison':
        columns=re.split(r'\n\s*---\s*\n',body)
        if len(columns)==2 and all(c.strip() for c in columns):
            for column in columns:
                title,*rest=column.strip().split('\n')
                fields.extend((title,'\n'.join(rest)))
            return fields
    return fields+[body]


def missing_text_objects(expected, actual):
    """Consume each text shape only once, including duplicate strings."""
    from collections import Counter
    remaining=Counter(normalized(v) for v in actual if normalized(v))
    missing=[]
    for value in expected:
        key=normalized(value)
        if not key:continue
        if remaining[key]>0:remaining[key]-=1
        else:missing.append(value)
    return missing


def chart_rows(slide):
    """Conservative mirror of the editor's strict decimal format."""
    expected=[]
    for row in slide.get('body','').splitlines():
        if not row.strip():continue
        parts=row.split('|')
        if len(parts)!=2:return None
        label,value=(p.strip() for p in parts)
        if not label or not re.fullmatch(r'[+−-]?(?:[0-9]+|[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+)(?:[.,][0-9]+)?',value):
            return None
        try:
            number=Decimal(re.sub(r'[ \u00a0\u202f]','',value).replace('−','-').replace(',','.'))
            if abs(number)>9007199254740991 or number and abs(number)<Decimal('0.000001') or Decimal(str(float(number)))!=number:return None
        except (InvalidOperation,OverflowError,ValueError):
            return None
        expected.append((label,number))
    return expected if 1<=len(expected)<=7 else None


def chart_matches(slide, chart):
    expected=chart_rows(slide)
    if expected is None:return False
    if len(chart.series)!=1 or len(chart.plots)!=1:return False
    categories=[str(c.label) for c in chart.plots[0].categories]
    values=list(chart.series[0].values)
    if len(categories)!=len(values) or len(values)!=len(expected):return False
    return all(label==actual and v is not None and number==Decimal(str(v))
               for (label,number),actual,v in zip(expected,categories,values))


def picture_expectations(slide):
    if slide.get('layout')=='free':
        return [(e.get('image',''),e.get('alt') or 'Иллюстрация')
                for e in slide.get('elements',[]) if e.get('kind')=='photo' and not e.get('hidden')]
    if slide.get('layout')=='image' and slide.get('image'):
        return [(slide['image'],slide.get('imageAlt') or 'Иллюстрация')]
    return []


def picture_signature(data, alt):
    match=re.fullmatch(r'data:image/(?:png|jpeg);base64,([A-Za-z0-9+/]+={0,2})',data)
    if not match:
        raise ValueError('Invalid embedded picture data')
    raw=b64decode(match[1],validate=True)
    return sha256(raw).hexdigest(),str(alt)


def actual_picture_signature(shape):
    # OOXML stores alternative text on the picture's non-visual properties.
    properties=shape._element.xpath('./p:nvPicPr/p:cNvPr')
    alt=properties[0].get('descr','') if properties else ''
    return sha256(shape.image.blob).hexdigest(),alt


def check_pptx(payload, deck):
    result={'expected_count':len(deck['slides']), 'actual_count':None,
            'issues':[], 'slides':[], 'pass':False,
            'limitations':'Structural PPTX verification; not a PowerPoint rendering or factual check.'}
    try:
        with ZipFile(BytesIO(payload)) as archive:
            corrupt=archive.testzip()
            if corrupt:
                result['issues'].append('Corrupt ZIP member: '+corrupt)
                return result
        presentation=Presentation(BytesIO(payload))
        result['actual_count']=len(presentation.slides)
        if result['actual_count']!=result['expected_count']:
            result['issues'].append('Slide count differs from project')
        for i,(source,actual) in enumerate(zip(deck['slides'],presentation.slides),1):
            texts=[normalized(shape.text) for shape in actual.shapes if shape.has_text_frame]
            picture_shapes=[shape for shape in actual.shapes if shape.shape_type==MSO_SHAPE_TYPE.PICTURE]
            pictures=len(picture_shapes)
            charts=[shape.chart for shape in actual.shapes if shape.has_chart]
            expected_images=picture_expectations(source)
            expected_pictures=len(expected_images)
            picture_match=Counter(picture_signature(data,alt) for data,alt in expected_images)==Counter(actual_picture_signature(shape) for shape in picture_shapes)
            missing=missing_text_objects(expected_texts(source,bool(charts)),texts)
            row={'slide':i,'missing_text':missing,'expected_pictures':expected_pictures,'pictures':pictures,
                 'picture_match':picture_match,'native_charts':len(charts),'chart_match':None,'notes_present':None}
            if missing:result['issues'].append(f'Slide {i}: expected editable text not found')
            if pictures!=expected_pictures:result['issues'].append(f'Slide {i}: picture count differs')
            if not picture_match:result['issues'].append(f'Slide {i}: picture data or alternative text differs')
            if source.get('layout')=='chart' and chart_rows(source) is not None and not charts:
                result['issues'].append(f'Slide {i}: expected native chart missing')
                row['chart_match']=False
            if charts:
                row['chart_match']=source.get('layout')=='chart' and len(charts)==1 and chart_matches(source,charts[0])
                if not row['chart_match']:result['issues'].append(f'Slide {i}: native chart data differs')
            if source.get('notes'):
                notes=actual.notes_slide.notes_text_frame if actual.has_notes_slide else None
                row['notes_present']=notes is not None and normalized(source['notes']) in normalized(notes.text)
                if not row['notes_present']:result['issues'].append(f'Slide {i}: speaker notes missing')
            result['slides'].append(row)
        result['pass']=not result['issues']
    except Exception as exc:
        result['issues'].append(type(exc).__name__+': '+str(exc))
    return result
