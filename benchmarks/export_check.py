"""Inspect the actual PPTX package, separately from browser geometry.

This verifies editable text, slide count, embedded pictures, notes and native
chart caches. It cannot certify rendering in Microsoft PowerPoint.
"""
from io import BytesIO
from decimal import Decimal, InvalidOperation
import re
from zipfile import ZipFile
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


def normalized(value):
    return ' '.join(str(value).split())


def expected_texts(slide, has_chart):
    if slide.get('layout') == 'free':
        return [e.get('text','') for e in slide.get('elements',[])
                if e.get('kind') == 'text' and not e.get('hidden') and e.get('opacity',100)>0]
    fields=[slide.get(k,'') for k in ('heading','kicker','source')]
    body=slide.get('body','')
    if has_chart:
        return fields
    # Native cards and comparison columns separate fields into text shapes.
    rows=body.splitlines()
    if slide.get('layout') in ('process','metrics'):
        rows=[part for row in rows for part in row.split('|')]
    elif slide.get('layout')=='comparison':
        rows=[r for r in rows if r.strip()!='---']
    return fields+rows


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
            combined=' '.join(texts)
            pictures=sum(shape.shape_type==MSO_SHAPE_TYPE.PICTURE for shape in actual.shapes)
            charts=[shape.chart for shape in actual.shapes if shape.has_chart]
            expected_pictures=(sum(e.get('kind')=='photo' and not e.get('hidden') for e in source.get('elements',[]))
                               if source.get('layout')=='free' else int(source.get('layout')=='image' and bool(source.get('image'))))
            missing=[value for value in expected_texts(source,bool(charts))
                     if normalized(value) and normalized(value) not in combined]
            row={'slide':i,'missing_text':missing,'expected_pictures':expected_pictures,'pictures':pictures,
                 'native_charts':len(charts),'chart_match':None,'notes_present':None}
            if missing:result['issues'].append(f'Slide {i}: expected editable text not found')
            if pictures!=expected_pictures:result['issues'].append(f'Slide {i}: picture count differs')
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
