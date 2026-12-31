"""Die ADX wie TunerPro abarbeiten: Befehl senden, Echo+Antwort gegen Laenge/Kopf pruefen, Werte mit
Offset/Formel lesen und mit tune.live() vergleichen. Ersetzt keinen Versuch mit TunerPro selbst."""
import re, ctypes as C, xml.etree.ElementTree as ET
exec(open('test_kline.py').read().split('# Modell-Firmware')[0])
import make_adx
x=ET.fromstring(make_adx.build()); obj={e.get('id'):e for e in x if e.get('id')}
hsh={e.get('idhash') for e in obj.values()}
check('Kennungen und Verweise', all(r.text in hsh for r in x.iter('parentcmdidhash')) and
      all(e.get('itemidhash') in hsh for e in x.iter() if e.get('itemidhash')) and int(x.find('ADXHEADER/objectcount').text)==len(obj))
cfg=start(3000); d=Draht(); e=tune.Ecu(d)
def austausch(send, listen):
    s=bytes.fromhex(obj[send].find('bytestring').text); d.reset_input_buffer(); d.write(s)
    buf=s                                         # auf der K-Line sieht der PC zuerst sein eigenes Echo
    for _ in range(20): buf+=d.read(300)
    l=obj[listen]; n=int(l.find('packetbodylength').text); h=l.find('headerstring')
    if h is not None:
        h=bytes.fromhex(h.text); i=buf.find(h); assert i>=0; buf=buf[i+len(h):]
    return buf, n, buf[int(l.find('packetoffsetinbody').text):n]
buf,n,_=austausch('IDENT','IDREPLY'); check('Verbinden: Laenge wie erwartet', len(buf)==n, '%d / %d Byte'%(len(buf),n))
ref=e.live(); buf,n,body=austausch('REQUEST','REPLY'); check('Messwerte: Laenge wie erwartet', len(buf)==n, '%d / %d Byte'%(len(buf),n))
def wert(v):
    o=int(v.find('packetoffset').text,16); k=2 if v.find('sizeinbits') is not None else 1
    return int.from_bytes(body[o:o+k],'big',signed=v.find('flags') is not None)
feld={i:f for i,f,*_ in make_adx.VALUES}; falsch=[]
for i,v in obj.items():
    if v.tag!='ADXVALUE': continue
    w=eval(v.find('MATH').get('equation'),{'X':wert(v)}); eq=v.find('MATH').get('equation')
    soll=eval(eq,{'X':ref[feld[i]]})
    if abs(w-soll)>abs(soll)*0.03+0.11: falsch.append((i,w,soll))
check('Alle %d Werte wie tune.live()'%len(feld), not falsch, str(falsch[:4]))
bit=lambda i: bool(wert(obj[i]) & int(obj[i].find('operand').text,16))
check('Statusbits', bit('ST_ON') and not bit('ST_LIMIT') and not bit('CFG_ENGINE') and not bit('ERR_MAP'))
print('GESAMT','ok' if ok else 'FEHLER')
