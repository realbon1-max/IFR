import pdfplumber,re,json
pdf=pdfplumber.open('enr.pdf')
blocks=[];reg=None
for pn in range(737,754):
    if pn==753: pass
    pg=pdf.pages[pn-1];W=pg.extract_words(x_tolerance=1.5,keep_blank_chars=False)
    nm=[w for w in W if w['text']=='Name'];dx=(nm[0]['x0']-103) if nm else 0
    W=[w for w in W if 70<w['top']<pg.height-60 and w['text'] not in('Name','Area','Altitude','Facility')]
    # region codes
    regs=[(w['top'],w['text'].strip('()')) for w in W if w['x0']<140+dx and re.match(r'^\([A-Z]{2,3}\)$',w['text'])]
    ids=[(w['top'],w['text']) for w in W if 125+dx<w['x0']<150+dx and re.match(r'^\d+(-\d+)+$',w['text'])]
    area=[w for w in W if 150+dx<=w['x0']<425+dx]
    alt=[w for w in W if 425+dx<=w['x0']<480+dx]
    # lines
    L={}
    for w in area: L.setdefault(round(w['top']/2.5),[]).append(w)
    lines=[(min(x['top'] for x in v),' '.join(x['text'] for x in sorted(v,key=lambda q:q['x0']))) for k,v in sorted(L.items())]
    starts=[i for i,(t,s) in enumerate(lines) if re.match(r'^(The airspace|Within|Area within|The area)',s)]
    for j,i in enumerate(starts):
        e=starts[j+1] if j+1<len(starts) else len(lines)
        y0=lines[i][0];y1=lines[e][0] if e<len(lines) else 9999
        txt=' '.join(s for t,s in lines[i:e])
        myid=[t for (y,t) in ids if y0-4<=y<y1-4]
        a=' '.join(w['text'] for w in sorted([w for w in alt if y0-4<=w['top']<y1-4],key=lambda q:(q['top'],q['x0'])))
        rr=[r for (y,r) in regs if y<y1]
        if rr: reg=rr[-1]
        blocks.append({'pg':pn,'reg':reg,'id':myid,'alt':a,'t':txt})
json.dump(blocks,open('civ_blocks.json','w'),ensure_ascii=False,indent=0)
print(len(blocks))
for b in blocks: print(b['pg'],b['reg'],b['id'],'|',b['alt'],'|',b['t'][:150])
