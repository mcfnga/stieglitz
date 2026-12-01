"""Step 1: extract positioned text lines from the Key Set PDF.  Usage: extract_pdf.py <pdf> <lines.jsonl>"""
try:
    import pymupdf as fitz
except ImportError:
    import fitz
import json, sys
d=fitz.open(sys.argv[1])
out=open(sys.argv[2],'w')
for pn in range(len(d)):
    p=d[pn]
    lines=[]
    for b in p.get_text('dict')['blocks']:
        if b['type']==1:
            x0,y0,x1,y1=b['bbox']
            if x1-x0>40: lines.append({'p':pn,'t':'IMG','x':round(x0,1),'y':round(y0,1),'x1':round(x1,1),'y1':round(y1,1),'img':1})
            continue
        for l in b['lines']:
            sp=[s for s in l['spans']]
            if not sp: continue
            txt=''.join(s['text'] for s in sp)
            fonts=[(s['font'].split('+')[-1],round(s['size'],1),s['text']) for s in sp]
            if txt.strip()=='' :
                lines.append({'p':pn,'t':'','x':round(l['bbox'][0],1),'y':round(l['bbox'][1],1),'x1':round(l['bbox'][2],1),'sp':1}); continue
            lines.append({'p':pn,'t':txt,'x':round(l['bbox'][0],1),'y':round(l['bbox'][1],1),'x1':round(l['bbox'][2],1),'f':fonts})
    for L in sorted(lines,key=lambda L:(L['y'],L['x'])):
        out.write(json.dumps(L,ensure_ascii=False)+'\n')
