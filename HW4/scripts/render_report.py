"""Render the controlled report Markdown to real HTML/PDF tables, images and typography."""
import hashlib
import argparse
import html
import json
from pathlib import Path
import re
from urllib.parse import quote
from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle,getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,PageBreak,Image,KeepTogether,Table,TableStyle,Preformatted
from pypdf import PdfReader
from PIL import Image as PILImage

ROOT=Path(__file__).resolve().parents[2];MD=ROOT/'HW4_Final_Report.md'
PDF=ROOT/'output/pdf/HW4_Reading_Report_R2.pdf';HTML=ROOT/'HW4_Reading_Report_R2.html'
PUBLIC='https://github.com/fangyutong2003-blip/DISC5203-HW1/blob/codex/hw4-3d-building/'


def fonts():
    directories=[Path('C:/Windows/Fonts'),Path('/usr/share/fonts/truetype/dejavu'),Path('/System/Library/Fonts/Supplemental')]
    directories += [Path(p)for p in rl_config.TTFSearchPath]
    choices={'Body':['arial.ttf','Arial.ttf','DejaVuSans.ttf','Vera.ttf'],
             'BodyBold':['arialbd.ttf','Arial Bold.ttf','DejaVuSans-Bold.ttf','VeraBd.ttf'],
             'BodyItalic':['ariali.ttf','Arial Italic.ttf','DejaVuSans-Oblique.ttf','VeraIt.ttf'],
             'Mono':['consola.ttf','DejaVuSansMono.ttf','VeraMono.ttf']}
    actual={}
    for name,files in choices.items():
        path=next((d/f for d in directories for f in files if(d/f).is_file()),None)
        if path:
            pdfmetrics.registerFont(TTFont(name,str(path)));actual[name]=str(path)
        else:
            base='Courier'if name=='Mono'else'Helvetica-Bold'if name=='BodyBold'else'Helvetica-Oblique'if name=='BodyItalic'else'Helvetica'
            pdfmetrics.registerFont(pdfmetrics.Font(name,base,'WinAnsiEncoding'));actual[name]=base
    pdfmetrics.registerFontFamily('Body',normal='Body',bold='BodyBold',italic='BodyItalic',boldItalic='BodyBold')
    return actual


def target_url(target):
    if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:',target):return target
    if target.startswith('#'):return PUBLIC+'HW4_Final_Report.md'+target
    path=(ROOT/target).resolve();relative=path.relative_to(ROOT).as_posix()
    if not path.exists():raise ValueError('Broken report link: '+target)
    return PUBLIC+quote(relative,safe='/')


def inline(text,pdf=False):
    pattern=r'(\[[^\]]+\]\([^)]+\)|`[^`]+`|\*\*[^*]+\*\*)'
    parts=re.split(pattern,text);out=[]
    for i,part in enumerate(parts):
        if i%2==0:
            value=html.escape(part)
            if pdf:
                value=re.sub(r'\b(m|kN)\^?2\b',r'\1<super>2</super>',value)
            out.append(value)
        elif part.startswith('['):
            m=re.fullmatch(r'\[([^\]]+)\]\(([^)]+)\)',part);url=target_url(m[2])if pdf else m[2]
            tag='link'if pdf else'a'
            out.append(f'<{tag} href="{html.escape(url,quote=True)}" color="#145d66">{html.escape(m[1])}</{tag}>')
        elif part.startswith('`'):
            out.append(('<font name="Mono">'if pdf else'<code>')+html.escape(part[1:-1])+('</font>'if pdf else'</code>'))
        else:out.append('<b>'+html.escape(part[2:-2])+'</b>')
    return ''.join(out)


def blocks(text):
    lines=text.splitlines();i=0
    while i<len(lines):
        s=lines[i].strip()
        if not s:i+=1;continue
        if s=='<!-- PAGEBREAK -->':yield('break',None);i+=1;continue
        if s.startswith('```'):
            code=[];i+=1
            while i<len(lines)and not lines[i].startswith('```'):code.append(lines[i]);i+=1
            yield('code','\n'.join(code));i+=1;continue
        m=re.match(r'^(#{1,4}) (.*)$',s)
        if m:yield('h'+str(len(m[1])),m[2]);i+=1;continue
        m=re.fullmatch(r'!\[([^\]]*)\]\(([^)]+)\)',s)
        if m:yield('image',(m[1],m[2]));i+=1;continue
        if s.startswith('|'):
            rows=[]
            while i<len(lines)and lines[i].strip().startswith('|'):
                row=[v.strip()for v in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?',v)for v in row):rows.append(row)
                i+=1
            if len({len(r)for r in rows})!=1:raise ValueError('Inconsistent Markdown table')
            yield('table',rows);continue
        if s.startswith('- '):
            values=[]
            while i<len(lines)and lines[i].strip().startswith('- '):values.append(lines[i].strip()[2:]);i+=1
            yield('list',values);continue
        textlines=[s];i+=1
        while i<len(lines)and lines[i].strip()and not re.match(r'^(#|!\[|\||```|<!--|\- )',lines[i].strip()):textlines.append(lines[i].strip());i+=1
        yield('p',' '.join(textlines))


def main():
    global PDF,HTML,MD
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--revision',choices=['R2','R3'],default='R3');args=parser.parse_args()
    revision=args.revision
    PDF=ROOT/f'output/pdf/HW4_Reading_Report_{revision}.pdf';HTML=ROOT/f'HW4_Reading_Report_{revision}.html'
    if revision=='R2'and(ROOT/'HW4_Review_Report_R2.md').exists():MD=ROOT/'HW4_Review_Report_R2.md'
    selected_fonts=fonts();source=MD.read_text(encoding='utf-8');items=list(blocks(source))
    PDF.parent.mkdir(parents=True,exist_ok=True)
    width=A4[0]-84
    styles=getSampleStyleSheet()
    base=ParagraphStyle('BodyCustom',fontName='Body',fontSize=9.1,leading=12.3,spaceAfter=7,textColor=colors.HexColor('#202a33'))
    heading={k:ParagraphStyle(k,fontName='BodyBold',fontSize=22 if k=='h1'else 15 if k=='h2'else 11.2,leading=26 if k=='h1'else 19 if k=='h2'else 14,
                spaceBefore=5 if k=='h1'else 10,spaceAfter=9,keepWithNext=True,textColor=colors.HexColor('#155a63'))for k in('h1','h2','h3','h4')}
    cell=ParagraphStyle('Cell',parent=base,fontSize=7.8,leading=10,spaceAfter=0,wordWrap='CJK')
    header=ParagraphStyle('Header',parent=cell,fontName='BodyBold',textColor=colors.white)
    caption=ParagraphStyle('Caption',parent=base,fontSize=7.6,leading=10,alignment=TA_CENTER,textColor=colors.HexColor('#596871'),spaceAfter=8)
    code=ParagraphStyle('CodeCustom',fontName='Mono',fontSize=8,leading=11,spaceAfter=8,backColor=colors.HexColor('#f0f4f5'),borderPadding=7)
    story=[];web=[];images=[]
    for kind,value in items:
        if kind=='break':story.append(PageBreak());web.append('<div class="pagebreak"></div>');continue
        if kind.startswith('h')and kind[1:].isdigit():
            story.append(Paragraph(inline(value,True),heading[kind]));web.append(f'<{kind}>{inline(value)}</{kind}>');continue
        if kind=='p':story.append(Paragraph(inline(value,True),base));web.append('<p>'+inline(value)+'</p>');continue
        if kind=='list':
            for line in value:story.append(Paragraph('- '+inline(line,True),base))
            web.append('<ul>'+''.join('<li>'+inline(v)+'</li>'for v in value)+'</ul>');continue
        if kind=='image':
            label,name=value;path=ROOT/name
            if not path.exists():raise FileNotFoundError(path)
            w,h=PILImage.open(path).size
            maxheight=225 if name.endswith('Plan3_3D_Model.png')else 165 if'Roof_Modes'in name else 180
            factor=min(width/w,maxheight/h);image=Image(str(path),width=w*factor,height=h*factor)
            story.append(KeepTogether([Spacer(1,4),image,Paragraph(html.escape(label),caption)]));images.append(name)
            web.append(f'<figure><img src="{html.escape(name,quote=True)}" alt="{html.escape(label,quote=True)}"><figcaption>{html.escape(label)}</figcaption></figure>');continue
        if kind=='code':
            if value.startswith('corner ux'):
                equations=['u<sub>x,c</sub> = u<sub>x</sub> - (y<sub>c</sub> - y<sub>CM</sub>) θ',
                    'd<sub>c,i</sub> = [u<sub>x,c,i</sub> - u<sub>x,c,i-1</sub>] / h',
                    'T<sub>R</sub> = 2π √[(q<super>T</super> M q) / (f<super>T</super> q)]',
                    'R<sub>CQC</sub> = √[Σ<sub>i</sub> Σ<sub>j</sub> ρ<sub>ij</sub> R<sub>i</sub> R<sub>j</sub>]']
                for eq in equations:story.append(Paragraph(eq,ParagraphStyle('Equation',parent=base,fontSize=10,leading=15,leftIndent=12)))
            else:story.append(Preformatted(value,code,maxLineLength=94))
            web.append('<pre>'+html.escape(value)+'</pre>');continue
        if kind=='table':
            n=len(value[0]);fractions=([.29,.71]if n==2 else[.28,.48,.24]if n==3 else[.32,.23,.23,.22]if n==4 else[.32]+[.68/(n-1)]*(n-1))
            data=[[Paragraph(inline(t,True),header if i==0 else cell)for t in row]for i,row in enumerate(value)]
            tab=Table(data,colWidths=[width*f for f in fractions],repeatRows=1,hAlign='LEFT')
            tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#155a63')),('VALIGN',(0,0),(-1,-1),'TOP'),
                ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f1f5f6')]),
                ('LINEBELOW',(0,0),(-1,0),.5,colors.HexColor('#155a63')),('LINEBELOW',(0,1),(-1,-1),.25,colors.HexColor('#d1dcdf')),
                ('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
            story.extend([tab,Spacer(1,9)])
            web.append('<table><thead><tr>'+''.join('<th>'+inline(t)+'</th>'for t in value[0])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+inline(t)+'</td>'for t in row)+'</tr>'for row in value[1:])+'</tbody></table>')
    def footer(canvas,doc):
        canvas.saveState();canvas.setStrokeColor(colors.HexColor('#b7c6c9'));canvas.line(42,35,A4[0]-42,35)
        canvas.setFont('Body',7);canvas.setFillColor(colors.HexColor('#596871'));canvas.drawString(42,23,'DISC 5203 | Fangyutong | 21353319 | AI-assisted edition '+revision)
        canvas.drawRightString(A4[0]-42,23,str(doc.page));canvas.restoreState()
    doc=SimpleDocTemplate(str(PDF),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=39,bottomMargin=46,
                          title='DISC 5203 HW4 - 3D building response - '+revision,author='Fangyutong')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    css='''body{font:15px/1.55 Arial,sans-serif;color:#202a33;max-width:950px;margin:35px auto;padding:0 25px}h1,h2,h3{color:#155a63}table{border-collapse:collapse;width:100%;font-size:13px;margin:15px 0}th{background:#155a63;color:white;text-align:left}td,th{padding:8px;border-bottom:1px solid #d1dcdf;vertical-align:top}tr:nth-child(even){background:#f1f5f6}figure{text-align:center;margin:20px 0}img{max-width:100%;max-height:520px}figcaption{font-size:12px;color:#596871}pre{white-space:pre-wrap;background:#f0f4f5;padding:14px}a{color:#145d66}.pagebreak{border-top:1px solid #d1dcdf;margin:35px 0}@media print{@page{size:A4;margin:15mm}.pagebreak{break-before:page;border:0;margin:0}tr,figure{break-inside:avoid}thead{display:table-header-group}body{margin:0;font-size:10pt}img{max-height:75mm}}'''
    HTML.write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>DISC5203 HW4 '+revision+'</title><style>'+css+'</style></head><body>'+''.join(web)+'</body></html>',encoding='utf-8',newline='\n')
    reader=PdfReader(PDF);pages=[]
    for i,p in enumerate(reader.pages,1):
        text=p.extract_text()or''
        pages.append({'page':i,'text_characters':len(text),'image_count':len(p.images),'raw_markdown_image_syntax':'!['in text,'raw_table_delimiter':'|---'in text})
    record={'scope':'Rendered tables/images and portable PDF links; numerical file snapshots checked separately','source_md_sha256':hashlib.sha256(MD.read_bytes()).hexdigest(),
            'pdf_sha256':hashlib.sha256(PDF.read_bytes()).hexdigest(),'pdf':str(PDF),'html':str(HTML),'fonts':selected_fonts,'pages':pages,
            'figures_referenced':images,'page_count':len(reader.pages),'visual_inspection_status':'pending'}
    record_name='Step_10_Rendering_Validation.json'if revision=='R2'else'Step_11_Rendering_Validation.json'
    (ROOT/'HW4/records'/record_name).write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'pdf_pages':len(reader.pages),'images':len(images),'page_text_lengths':[p['text_characters']for p in pages],
                      'page_image_counts':[p['image_count']for p in pages]},indent=2))


if __name__=='__main__':main()
