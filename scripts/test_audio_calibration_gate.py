"""Contract tests: missing pause coverage cannot become a correction audition."""
import copy,json
from audio_calibration_gate import calibration_errors
p={'turns':[{'id':'T','boundaries':[{'afterChar':3,'minMs':140,'maxMs':180},{'afterChar':8,'minMs':370,'maxMs':430}]}]}
r={'sampleRate':24000,'sampleCount':24000,'boundaries':[{'turnId':'T','afterChar':3,'actualMs':160,'outputStartSample':2400,'outputEndSample':6240},{'turnId':'T','afterChar':8,'actualMs':400,'outputStartSample':14400,'outputEndSample':24000}],'unresolvedUnexpectedPauses':[]};assert not calibration_errors(p,r);checks=['complete sample-consistent coverage accepted']
for name,mutate in [('missing comma blocks correction',lambda x:x['boundaries'].pop(0)),('wrong comma length blocks correction',lambda x:x['boundaries'][0].update(actualMs=100,outputEndSample=4800)),('nominal160 with only25ms samples blocked',lambda x:x['boundaries'][0].update(outputEndSample=3000)),('unresolved warning blocks correction',lambda x:x['unresolvedUnexpectedPauses'].append({'turnId':'T','reason':'no verified pause'})),('measurement beyond actual samples blocked',lambda x:x.update(sampleCount=23000))]:
 bad=copy.deepcopy(r);mutate(bad);assert calibration_errors(p,bad),name;checks.append(name)
print(json.dumps({'passed':True,'scope':'coverage/timing assertions only, not acoustic or listening validation','checks':checks},indent=2))
