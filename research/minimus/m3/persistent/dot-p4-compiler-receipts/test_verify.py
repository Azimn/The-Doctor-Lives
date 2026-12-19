from pathlib import Path
import sys
from verify import matched
sha=sys.argv[1]
logs=[Path(p).read_text() for p in sys.argv[2:]]
assert matched(sha,logs)['p4']==23
for name, i, a, b in [
 ('zero P4',0,'"native_p4_thoughts": 23','"native_p4_thoughts": 0'),
 ('wrong checkout',0,sha,'bad'),
 ('no linked goal recovery',1,'"full_failed_goal_recovery_qualified": true','"full_failed_goal_recovery_qualified": false'),
 ('deferral not resumed',4,'"full_deferral_resumption_qualified": true','"full_deferral_resumption_qualified": false'),
 ('compiler divergence',3,'"distinct_protected_sources": 23','"distinct_protected_sources": 22'),
 ('no acquisitions',5,'"authentic_tower_acquisitions": 3','"authentic_tower_acquisitions": 0'),
]:
    x=list(logs)
    assert a in x[i]
    x[i]=x[i].replace(a,b)
    try:
        matched(sha,x)
    except ValueError as e:
        print(f'PASS {name}: {e}')
    else:
        raise AssertionError(name)
print('7/7 checks')
