import re,json,cal
src=open('engine.h').read()
body=src[src.rindex('typedef struct {',0,src.index('} cfg_t;')-200) if False else src.index('    int16_t  tooth0_btdc'):src.index('} cfg_t;')]
names=[n for n,_ in cal.Cfg._fields_]
help={};section='';open_c=None
body=re.sub(r'struct (aux|gpo)_s \{.*?\}',  '', body, flags=re.S)
for line in body.split('\n'):
    s=line.strip()
    if open_c is not None:
        open_c+=' '+s.lstrip('* ')
        if '*/' in s: section=open_c.split('*/')[0].strip(); open_c=None
        continue
    if s.startswith('/*'):
        if '*/' in s: section=s[2:s.index('*/')].strip()
        else: open_c=s[2:]
        continue
    m=re.search(r'/\*(.*?)(\*/|$)',s)
    com=m.group(1).strip() if m else ''
    decl=s[:m.start()] if m else s
    found=[n for n in names if re.search(r'(?<![\w.])%s\s*(\[[^\]]*\])*\s*[,;]'%n,decl)]
    for n in found: help[n]={'t':com,'s':section}
for k,v in help.items():
    for f in v: v[f]=re.sub(r'\s+',' ',v[f])
open('params_help.py','w').write('"""Aus den Feldkommentaren in engine.h erzeugt (gen_help.py)."""\nHELP = '+json.dumps(help,ensure_ascii=False,indent=1)+'\n')
print(len(help),len(names),[n for n in names if n not in help][:60])
