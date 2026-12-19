import json, sys
from pathlib import Path
b=json.loads(Path(sys.argv[1]).read_text())
arms=b['arms']
assert len(arms)==7
assert arms['sham']==arms['restored']==arms['full']
written={k for k,v in arms.items() if v['dispatch']['acknowledged']}
assert written=={'off','identity_only','both_removed'},written
assert all(v['dispatch']['cold_restart_duplicated_no_pulse_or_delivery'] for v in arms.values())
out={k:dict(choice=v['choice'],converse_rank=v['ranking'].index('converse')+1,
            talk_score=v['scores']['converse'],**v['dispatch']) for k,v in arms.items()}
print(json.dumps({'prior_actions':b['prior_choices'],'real_physical_offers':b['physical_offers'],
                  'written_count':len(written),'arms':out,'held_out_human_qualification':False},indent=2))
