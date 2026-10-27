"""Validate B03 fixtures, schemas, references and intentionally invalid cases."""
from pathlib import Path
import json, copy
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads((R/p).read_text())
def check(ok,msg):
 if not ok:raise AssertionError(msg)
domain=read('contracts/domain.schema.json'); standalone=read('contracts/ai-librarian-response.schema.json')
Draft202012Validator.check_schema(domain); Draft202012Validator.check_schema(standalone)
validate(read('contracts/openapi.json'))
def verify(name,data):
 schema={**domain,'$ref':'#/$defs/'+name}
 Draft202012Validator(schema,format_checker=FormatChecker()).validate(data)
collections={name:read('fixtures/'+file+'.json') for name,file in [('Patient','patients'),('Prescription','prescriptions'),('FollowUpTask','follow-up-tasks'),('Shipment','shipments')]}
for name,records in collections.items():
 for rec in records:verify(name,rec)
 verify(name+'List',{'items':records,'next_cursor':None})
 check(len({x['id'] for x in records})==len(records),'duplicate IDs')
patients={x['id']:x for x in collections['Patient']}; prescriptions={x['id']:x for x in collections['Prescription']}
records={x['id']:x for rows in collections.values() for x in rows}
for name in ['Prescription','FollowUpTask','Shipment']:
 for row in collections[name]:
  check(row['patient_id'] in patients,'patient reference')
  if row.get('prescription_id'):
   check(row['prescription_id'] in prescriptions,'prescription reference')
   check(prescriptions[row['prescription_id']]['patient_id']==row['patient_id'],'cross-patient link')
  if name=='FollowUpTask':check((row['status']=='completed')==(row['completed_at'] is not None),'task completion date')
  if name=='Shipment':check((row['status']=='delivered')==(row['delivered_at'] is not None),'shipment delivery date')
registry={x['id']:x for x in read('fixtures/sources.json')}
for x in registry.values():verify('Source',x)
responses=read('fixtures/librarian-responses.json')
def semantic(packet):
 verify('LibrarianResponse',packet)
 Draft202012Validator(standalone,format_checker=FormatChecker()).validate(packet)
 check(packet['patient_id'] in patients,'unknown patient')
 ids=[s['id'] for s in packet['sources']]
 check(len(set(ids))==len(ids),'duplicate source IDs')
 for source in packet['sources']:
  check(source==registry.get(source['id']),'untrusted source metadata')
  if source['kind']=='simulated_record':
   record=records.get(source['record_id'])
   check(record is not None,'unknown source record')
   check(record.get('patient_id',record['id'])==packet['patient_id'],'cross-patient citation')
 for claim in packet['claims']:
  check(set(claim['source_ids'])<=set(ids),'unresolved claim citation')
 if any(p['review_required'] for p in prescriptions.values() if p['patient_id']==packet['patient_id']):
  check(packet['pharmacist_review_required'],'review flag cannot be cleared')
for x in responses:semantic(x)
for name,file in [('LibrarianRequest','librarian-request'),('TaskUpdate','task-update'),('Error','provider-error')]:verify(name,read('fixtures/'+file+'.json'))
negative=[]
def bad(label,index,mutate):
 x=copy.deepcopy(responses[index]);mutate(x)
 try:semantic(x)
 except Exception:negative.append(label)
 else:raise AssertionError('Accepted invalid case: '+label)
bad('unknown citation',0,lambda x:x['claims'][0].update(source_ids=['src_999']))
bad('cross-patient citation',0,lambda x:x.update(patient_id='pat_005'))
bad('altered source excerpt',0,lambda x:x['sources'][0].update(excerpt='Invented evidence'))
bad('answered with no sources',0,lambda x:x.update(sources=[]))
bad('insufficient flag mismatch',1,lambda x:x.update(insufficient_evidence=False))
bad('missing review reason',1,lambda x:x.update(review_reasons=[]))
bad('conflict without review',2,lambda x:x.update(pharmacist_review_required=False,review_reasons=[]))
bad('duplicate source ID',0,lambda x:x['sources'].append(copy.deepcopy(x['sources'][0])))
bad('additional unknown field',0,lambda x:x.update(autonomous_action='release'))
bad('record review flag suppressed',1,lambda x:x.update(pharmacist_review_required=False,review_reasons=[]))
print(f'PASS: OpenAPI 3.1; domain and standalone schemas; {sum(map(len,collections.values()))} domain records; 4 list envelopes; 3 librarian responses; 3 request/error examples; relationship checks; {len(negative)} negative cases.')
print('Semantic entailment, deployed endpoint behavior and live provider accuracy are outside these checks.')
