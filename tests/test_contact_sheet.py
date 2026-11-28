"""Verify the contact sheet using actual Pillow images, without starting Chromium."""
import ast
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'benchmarks'/'run_browser.py').read_text(encoding='utf-8')
tree=ast.parse(source)
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='make_contact_sheet')
namespace={'Image':Image,'ImageOps':ImageOps,'ImageDraw':ImageDraw}
exec(compile(ast.Module(body=[node],type_ignores=[]),'run_browser.py','exec'),namespace)
make_contact_sheet=namespace['make_contact_sheet']

class ContactSheetTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.paths=[]
        for i,color in enumerate(['red','green','blue','yellow']):
            path=self.root/f'{i}.png'
            Image.new('RGB',(960,540),color).save(path)
            self.paths.append(path)
        self.output=self.root/'sheet.png'
    def tearDown(self):
        self.temp.cleanup()
    def test_grid_size_and_order(self):
        make_contact_sheet(self.paths,self.output)
        with Image.open(self.output) as im:
            self.assertEqual(im.size,(1008,444))
            for xy,color in [((20,20),(255,0,0)),((352,20),(0,128,0)),((684,20),(0,0,255)),((20,236),(255,255,0))]:
                self.assertEqual(im.getpixel(xy),color)
            self.assertEqual(im.getpixel((352,236)),(230,233,239))
    def test_source_untouched(self):
        before=[p.read_bytes() for p in self.paths]
        make_contact_sheet(self.paths,self.output)
        self.assertEqual(before,[p.read_bytes() for p in self.paths])
    def test_single_slide(self):
        make_contact_sheet(self.paths[:1],self.output)
        with Image.open(self.output) as im:self.assertEqual(im.size,(344,228))
    def test_custom_columns(self):
        make_contact_sheet(self.paths,self.output,2)
        with Image.open(self.output) as im:self.assertEqual(im.size,(676,444))
    def test_empty(self):
        make_contact_sheet([],self.output)
        self.assertFalse(self.output.exists())
    def test_invalid_columns(self):
        for v in (0,-1,1.5):
            with self.subTest(v=v),self.assertRaises(ValueError):
                make_contact_sheet(self.paths,self.output,v)

if __name__=='__main__':unittest.main()
