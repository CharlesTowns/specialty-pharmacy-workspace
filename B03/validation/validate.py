"""Validate B03 fixtures, schemas, references and intentionally invalid cases."""
from pathlib import Path
import json, copy, re
from datetime import datetime, timedelta
from jsonschema.exceptions import ValidationError
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads((R/p).read_text())
def check(ok,msg):
 if not ok:raise AssertionError(msg)
domain=read('contracts/domain.schema.json'); standalone=read('contracts/ai-librarian-response.schema.json')
Draft202012Validator.check_schema(domain); Draft202012Validator.check_schema(standalone)
openapi=read('contracts/openapi.json')
validate(openapi)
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
contexts=read('fixtures/librarian-contexts.json')
check(len({c['request_id'] for c in contexts})==len(contexts),'duplicate context request')
for context in contexts:
 check(context['patient_id'] in patients,'context patient missing')
 check(bool(context['question'].strip()),'empty context question')
 check(set(context['source_ids']) <= set(registry),'unknown context source')
def semantic(packet, context):
 verify('LibrarianResponse',packet)
 Draft202012Validator(standalone,format_checker=FormatChecker()).validate(packet)
 check(packet['request_id']==context['request_id'],'request context mismatch')
 check(packet['patient_id']==context['patient_id'],'patient context mismatch')
 check(packet['patient_id'] in patients,'unknown patient')
 ids=[s['id'] for s in packet['sources']]
 check(len(set(ids))==len(ids),'duplicate source IDs')
 for source in packet['sources']:
  check(source['id'] in context['source_ids'],'source not supplied for this request')
  check(source==registry.get(source['id']),'untrusted source metadata')
  if source['kind']=='simulated_record':
   record=records.get(source['record_id'])
   check(record is not None,'unknown source record')
   check(record.get('patient_id',record['id'])==packet['patient_id'],'cross-patient citation')
 for claim in packet['claims']:
  check(set(claim['source_ids'])<=set(ids),'unresolved claim citation')
 if any(p['review_required'] for p in prescriptions.values() if p['patient_id']==packet['patient_id']):
  check(packet['pharmacist_review_required'],'review flag cannot be cleared')
context_by_id={c['request_id']:c for c in contexts}
for x in responses:semantic(x,context_by_id[x['request_id']])
for name,file in [('LibrarianRequest','librarian-request'),('TaskUpdate','task-update'),('Error','provider-error')]:verify(name,read('fixtures/'+file+'.json'))
# Keep the shared error contract synchronized across JSON Schema, OpenAPI and TS.
error_schema=domain['$defs']['Error']
check(error_schema==openapi['components']['schemas']['Error'],'OpenAPI Error schema drift')
code_union=re.search(r'export type Error =.*?code: ([^;]+);',(R/'types/contracts.ts').read_text(),re.S)
check(code_union is not None,'TypeScript Error code union missing')
codes=error_schema['properties']['error']['properties']['code']['enum']
check(set(re.findall(r'"([A-Z_]+)"',code_union.group(1)))==set(codes),'TypeScript Error code drift')
check('SERVICE_UNAVAILABLE' in codes,'approved retrieval error missing')
error_examples=['provider-error','service-unavailable','service-unavailable-nonretryable']
openapi_error={'$ref':'#/components/schemas/Error','components':openapi['components']}
for file in error_examples:
 packet=read('fixtures/'+file+'.json')
 verify('Error',packet)
 Draft202012Validator(openapi_error,format_checker=FormatChecker()).validate(packet)
 for field,value in [('code','UNKNOWN_FAILURE'),('retryable','yes'),('request_id','invalid')]:
  invalid=copy.deepcopy(packet);invalid['error'][field]=value
  for schema in [{**domain,'$ref':'#/$defs/Error'},openapi_error]:
   check(not Draft202012Validator(schema).is_valid(invalid),'accepted invalid error '+field)
for path,item in openapi['paths'].items():
 for method,operation in item.items():
  if method not in ['get','post','patch']:continue
  response=operation['responses'].get('503')
  check(response is not None,'503 response missing: '+method+' '+path)
  content=response['content']['application/json']
  check(content['schema']=={'$ref':'#/components/schemas/Error'},'503 error reference drift')
  for example in content['examples'].values():verify('Error',example['value'])
negative=[]
def bad(label,index,mutate):
 x=copy.deepcopy(responses[index]);mutate(x)
 try:semantic(x,contexts[index])
 except (AssertionError, ValidationError):negative.append(label)
 else:raise AssertionError('Accepted invalid case: '+label)
bad('unknown citation',0,lambda x:x['claims'][0].update(source_ids=['src_999']))
bad('cross-patient citation',0,lambda x:x.update(patient_id='pat_005'))
bad('altered source excerpt',0,lambda x:x['sources'][0].update(excerpt='Invented evidence'))
bad('answered with no sources',0,lambda x:x.update(sources=[]))
bad('insufficient flag mismatch',1,lambda x:x.update(insufficient_evidence=False))
bad('missing review reason',2,lambda x:x.update(review_reasons=[]))
bad('conflict without review',2,lambda x:x.update(pharmacist_review_required=False,review_reasons=[]))
bad('duplicate source ID',0,lambda x:x['sources'].append(copy.deepcopy(x['sources'][0])))
bad('additional unknown field',0,lambda x:x.update(autonomous_action='release'))
bad('record review flag suppressed',2,lambda x:x.update(pharmacist_review_required=False,review_reasons=[]))

# A trusted source from the same patient's different question must not pass.
bad('existing source outside request context',0,lambda x:x['sources'].append(copy.deepcopy(registry['src_004'])))
bad('wrong question request binding',0,lambda x:x.update(request_id='req_004'))
# Verify that the cross-patient check itself works, even with an improperly selected context.
wrong_context={**contexts[0], 'patient_id':'pat_005'}
wrong_packet={**responses[0], 'patient_id':'pat_005'}
try:semantic(wrong_packet,wrong_context)
except AssertionError as error:check(str(error)=='cross-patient citation','unexpected rejection')
else:raise AssertionError('accepted cross-patient record')
# Demonstrate the new source is valid in its own context, not intrinsically invalid.
portal=copy.deepcopy(responses[0]);portal.update(request_id='req_004',answer='Demo portal hours are 09:00 to 17:00.',claims=[{'text':'Demo portal hours are 09:00 to 17:00.','source_ids':['src_004']}],sources=[registry['src_004']])
semantic(portal,contexts[3])
for row in prescriptions.values():
 check((row['status']=='pending_renewal')==row['pending_refill_approval'],'renewal state mismatch')
 if row['pending_refill_approval']:
  check(bool(row['renewal_note']) and row['renewal_follow_up_at'] is not None,'missing renewal detail')
renewal=prescriptions['rx_002']
check(not renewal['review_required'],'renewal alone triggers clinical review')
check(not responses[1]['pharmacist_review_required'],'administrative missing evidence escalated')
check(datetime.fromisoformat(renewal['renewal_follow_up_at'])-datetime.fromisoformat(renewal['updated_at'])==timedelta(days=3),'S02 follow-up is not three days later')
check(collections['FollowUpTask'][1]['due_at']==renewal['renewal_follow_up_at'],'renewal task and follow-up differ')
# Check all machine-readable activity dates, leaving birth years alone.
import re
for file in (R/'fixtures').glob('*.json'):
 for year in re.findall(r'(?<![0-9])(20[0-9]{2})-[0-9]{2}-[0-9]{2}',file.read_text()):
  check(year=='2027','activity date outside 2027')

for field,value in [('status','active'),('renewal_note',None),('renewal_follow_up_at',None),('pending_refill_approval',False)]:
 invalid=copy.deepcopy(renewal);invalid[field]=value
 try:verify('Prescription',invalid)
 except ValidationError:pass
 else:raise AssertionError('accepted invalid renewal '+field)
print(f'PASS: OpenAPI and JSON schemas; 15 domain records; 4 list envelopes; 4 sources; 3 response fixtures; 5 request/error examples; synchronized error schemas/types; invalid errors rejected; declared 503 responses; {len(negative)} invalid librarian packets; cross-patient defense; 4 invalid renewal records; valid separate-question packet; relationships and 2027 dates.')
print('Entailment, deployed endpoints and live provider accuracy remain outside these checks.')
