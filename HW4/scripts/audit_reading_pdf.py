"""Check the actual reading PDF and optionally retain page renders for visual review."""
import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path
from pypdf import PdfReader
import pypdfium2 as pdfium
from PIL import Image,ImageOps,ImageDraw

ROOT=Path(__file__).resolve().parents[2];PDF=ROOT/'output/pdf/HW4_Reading_Report_R2.pdf'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    global PDF
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--render-pages',action='store_true')
    parser.add_argument('--visual-review-complete',action='store_true');parser.add_argument('--revision',choices=['R2','R3'],default='R3')
    parser.add_argument('--require-preserved-baselines',action='store_true',help='Require original result bytes for an editorial-only update; omit after deliberate numerical replay');args=parser.parse_args()
    revision=args.revision;PDF=ROOT/f'output/pdf/HW4_Reading_Report_{revision}.pdf'
    reader=PdfReader(PDF);document=pdfium.PdfDocument(PDF);texts=[p.extract_text()or''for p in reader.pages]
    assert len(texts)==12,'Unexpected pagination: inspect before accepting a new layout'
    assert all(len(t)>500 for t in texts),'Sparse/orphan page detected'
    assert all('!['not in t and'|---'not in t for t in texts),'Raw Markdown syntax present'
    assert sum(len(p.images)for p in reader.pages)==9,'Missing figure occurrence'
    assert all(s in ''.join(texts[:2])for s in['565.38','355.79','0.3844','1.513','Open decisions'])
    links=[str(a.get_object().get('/A',{}).get('/URI',''))for p in reader.pages for a in p.get('/Annots',[])if a.get_object().get('/Subtype')=='/Link']
    assert links and all(s.startswith('https://')for s in links)
    bounds=[]
    directory=ROOT/('tmp/pdfs/hw4_'+revision.lower()+'_final');directory.mkdir(parents=True,exist_ok=True)
    sheet=Image.new('RGB',(1320,1482),'#cbd5db');draw=ImageDraw.Draw(sheet)
    for i,page in enumerate(document):
        text=page.get_textpage();w,h=page.get_size();bad=[]
        for j in range(text.count_chars()):
            ch=text.get_text_range(j,1)
            if ch.isspace():continue
            x0,y0,x1,y1=text.get_charbox(j)
            if x0<27 or x1>w-27 or y0<12 or y1>h-20:bad.append([j,ch,[x0,y0,x1,y1]])
        bounds.append({'page':i+1,'out_of_safe_bounds':bad})
        if args.render_pages:
            im=page.render(scale=1.35).to_pil();im.save(directory/f'Page_{i+1:02d}.png')
            sheet.paste(ImageOps.contain(im,(318,464)),(i%4*330+6,i//4*494+22));draw.text((i%4*330+9,i//4*494+4),f'Page {i+1}',fill='black')
    assert all(not x['out_of_safe_bounds']for x in bounds)
    if args.render_pages:sheet.save(ROOT/('HW4/records/Step_10_Final_Layout_Contact.png'if revision=='R2'else'HW4/records/Step_11_Final_Layout_Contact.png'))
    prior=json.loads((ROOT/'HW4/records/Step_05_Independent_Validation.json').read_text());numerical=[]
    for row in prior['reports']:
        name=row['summary']['id'];path=ROOT/'HW4/outputs'/name/'results.json'
        numerical.append({'building':name,'sha256':sha(path),'matches_pre_editorial_audit':sha(path)==row['sha256']})
    if args.require_preserved_baselines:
        assert all(x['matches_pre_editorial_audit']for x in numerical),'Expected original baseline bytes have changed'
    record_path=ROOT/('HW4/records/Step_10_Rendering_Validation.json'if revision=='R2'else'HW4/records/Step_11_Rendering_Validation.json');record=json.loads(record_path.read_text())
    source_md=ROOT/('HW4_Review_Report_R2.md'if revision=='R2'and(ROOT/'HW4_Review_Report_R2.md').exists()else'HW4_Final_Report.md')
    assert record['pdf_sha256']==sha(PDF)and record['source_md_sha256']==sha(source_md)
    record['automated_pdf_checks']={'passed':True,'page_bounds':bounds,'sparse_pages':[],
        'image_occurrences':9,'portable_https_links':len(links),'raw_markdown_image_or_table_markers':False,'first_two_pages_summary_checked':True,
        'unchanged_numerical_evidence':numerical}
    record['automated_pdf_checks']['original_baseline_byte_preservation_required']=args.require_preserved_baselines
    record['document_runtime_packages']={p:version(p)for p in('reportlab','pypdf','pypdfium2')}
    if args.visual_review_complete:
        record['visual_inspection_status']='passed'
        record['visual_review']={'reviewer':'Agent visual inspection, not student engineering approval',
            'pages_inspected':list(range(1,13)),'method':'All-page contact sheet plus full-resolution page inspection',
            'findings':'No clipping/overlap, orphan pages or missing figures; broken-model ratio axis made directly readable'}
    record_path.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('PASS: 12 rendered pages, 9 figures, safe bounds,',len(links),'portable links; retained baseline hashes recorded')


if __name__=='__main__':main()
