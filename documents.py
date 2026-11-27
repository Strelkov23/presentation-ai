"""Local document excerpts. No network, macros, formula calculation or OCR."""
import csv, io, re, zipfile, xml.etree.ElementTree as ET
from pathlib import PurePath

MAX_FILE = 8 * 1024 * 1024
MAX_TEXT = 20_000
MAX_EXPANDED = 64 * 1024 * 1024
MAX_XML = 16 * 1024 * 1024
FORMATS = {'.txt', '.md', '.csv', '.tsv', '.docx', '.xlsx', '.pdf'}

class Excerpt:
    def __init__(self, maximum=MAX_TEXT): self.maximum=maximum; self.parts=[]; self.length=0; self.truncated=False; self.warnings=[]
    def add(self, value):
        value=str(value).replace('\x00','').strip()
        if not value: return
        value=('\n\n' if self.parts else '')+value
        remaining=self.maximum-self.length
        if len(value)>remaining: self.truncated=True
        if remaining>0: self.parts.append(value[:remaining]); self.length+=min(len(value),remaining)
    def warn(self, value):
        if value not in self.warnings:self.warnings.append(value)
    def result(self, name):
        if self.truncated:self.warn(f'Материал ограничен {self.maximum:,} символами. Не все данные вошли в выдержку.')
        text=''.join(self.parts)
        if not text.strip():raise ValueError('Не найден читаемый текст. Возможно, документ содержит только изображения.')
        return {'name':name,'text':text,'characters':len(text),'truncated':self.truncated,'warnings':self.warnings}

def check_zip(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        files=z.infolist()
        if len(files)>2000 or sum(f.file_size for f in files)>MAX_EXPANDED or any(f.file_size>MAX_XML or f.flag_bits&1 for f in files):raise ValueError('Архив слишком большой или зашифрован')
        if len({f.filename for f in files})!=len(files):raise ValueError('Повторяющиеся части архива')

def decode_text(data, out):
    for enc in ('utf-8-sig','utf-16') if data.startswith((b'\xff\xfe',b'\xfe\xff')) else ('utf-8-sig','cp1251'):
        try:
            text=data.decode(enc)
            if '\x00' in text or sum(ord(c)<32 and c not in '\n\r\t' for c in text)>max(1,len(text)//100):raise ValueError('Файл не является обычным текстом')
            if enc=='cp1251':out.warn('Использована кодировка Windows-1251. Проверьте текст.')
            return text
        except UnicodeError:pass
    raise ValueError('Не удалось прочитать кодировку файла')

def docx(data,out):
    check_zip(data)
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    with zipfile.ZipFile(io.BytesIO(data)) as z: raw=z.read('word/document.xml')
    if re.search(rb'<!\s*(DOCTYPE|ENTITY)',raw,re.I):raise ValueError('Недопустимый XML')
    root=ET.fromstring(raw); body=root.find('w:body',ns)
    if body is None:raise ValueError('В документе Word отсутствует основное содержание')
    def para(p):return ''.join(t.text or '' for t in p.findall('.//w:t',ns))
    for item in body:
        if item.tag.endswith('}p'):out.add(para(item))
        elif item.tag.endswith('}tbl'):
            for row in item.findall('w:tr',ns):out.add(' | '.join(' / '.join(para(p) for p in cell.findall('w:p',ns)) for cell in row.findall('w:tc',ns)))
        if out.truncated:break
    out.warn('Word: извлекается основной текст и таблицы; изображения, колонтитулы и сноски не извлекаются.')

def xlsx(data,out):
    check_zip(data)
    try:from openpyxl import load_workbook
    except ImportError:raise ValueError('Для Excel установите локальную библиотеку openpyxl из requirements.txt')
    wb=load_workbook(io.BytesIO(data),read_only=True,data_only=True,keep_links=False)
    try:
        out.warn('Excel: сохранённые значения ячеек; формулы не вычисляются. Пустые кэшированные результаты могут отсутствовать.')
        if len(wb.worksheets)>12:out.truncated=True;out.warn('Обрабатываются первые 12 листов.')
        for ws in wb.worksheets[:12]:
            out.add('[Лист: '+ws.title+']')
            # Explicit bounds even if document dimensions are incorrect.
            if (ws.max_row or 0)>200 or (ws.max_column or 0)>30:out.truncated=True;out.warn('На лист — не более 200 строк и 30 столбцов.')
            if ws.max_row is None or ws.max_column is None:out.warn('Размер листа неизвестен; просмотр ограничен 200 × 30 ячейками.')
            for i,row in enumerate(ws.iter_rows(min_row=1,max_row=min(ws.max_row or 200,200),min_col=1,max_col=min(ws.max_column or 30,30),values_only=True),1):
                values=['' if v is None else str(v) for v in row]
                while values and not values[-1]:values.pop()
                if any(values):out.add(f'Строка {i}: '+' | '.join(values))
                if out.length>=out.maximum:out.truncated=True;break
            if out.length>=out.maximum:break
    finally:wb.close()

def pdf(data,out):
    try:from pypdf import PdfReader
    except ImportError:raise ValueError('Для PDF установите локальную библиотеку pypdf из requirements.txt')
    reader=PdfReader(io.BytesIO(data))
    if reader.is_encrypted:raise ValueError('PDF защищён паролем')
    if len(reader.pages)>80:out.truncated=True;out.warn('Обрабатываются первые 80 страниц PDF.')
    empty=0; found=0
    for i,page in enumerate(reader.pages[:80],1):
        text=(page.extract_text() or '').strip()
        if text:out.add(f'[Страница {i}]\n{text}');found+=1
        else:empty+=1
        if out.length>=out.maximum:out.truncated=True;break
    if not found:raise ValueError('PDF не содержит извлекаемого текста. OCR пока не поддерживается.')
    if empty:out.warn(f'Страниц без извлекаемого текста: {empty}. OCR не выполняется.')
    out.warn('PDF: порядок текста и сложные таблицы могут отличаться от оригинала.')

def extract(name,data,maximum=MAX_TEXT):
    if not isinstance(name,str) or not name or len(name)>240 or any(ord(c)<32 for c in name) or '/' in name or '\\' in name:raise ValueError('Некорректное имя файла')
    if not isinstance(data,bytes) or not 0<len(data)<=MAX_FILE:raise ValueError('Файл должен иметь размер от 1 байта до 8 МБ')
    ext=PurePath(name).suffix.lower();out=Excerpt(maximum)
    if ext not in FORMATS:raise ValueError('Формат не поддерживается')
    try:
        if ext=='.docx':docx(data,out)
        elif ext=='.xlsx':xlsx(data,out)
        elif ext=='.pdf':pdf(data,out)
        elif ext in ('.csv','.tsv'):
            text=decode_text(data,out); dialect='excel-tab' if ext=='.tsv' else 'excel'
            if ext=='.csv':
                try:dialect=csv.Sniffer().sniff(text[:4096],delimiters=',;\t')
                except csv.Error:pass
            for i,row in enumerate(csv.reader(io.StringIO(text),dialect),1):
                if i>500:out.truncated=True;out.warn('CSV: не более 500 строк.');break
                out.add(f'Строка {i}: '+' | '.join(row))
                if out.length>=out.maximum:out.truncated=True;break
        else:out.add(decode_text(data,out))
    except ValueError:raise
    except Exception as e:raise ValueError('Не удалось прочитать документ. Проверьте формат и целостность файла.') from e
    return out.result(name)
