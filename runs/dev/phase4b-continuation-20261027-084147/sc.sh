#!/bin/bash
# test-only convenience: one scroll request (chosen by hand) with a compact result
. "$(cat /tmp/p4d.txt)/env.sh"; cd "/home/kali/Desktop/Mobile Exploration"
ame agent act --action scroll "$@" | python3 -c "
import sys,json; d=json.load(sys.stdin)
if not d.get('gesture'): print(d.get('verdict'), d.get('refusal') or d.get('error')); sys.exit()
g=d['gesture']; c=d['coverage']; dg=d['digest']
print(d['verdict'], 'moved',g['moved'],'amb',g['ambiguous_motion'],'engine_more',g['engine_can_scroll_more'],'| cov',c['stop'],'resolved',c['resolved'],c['end_reported'],'| state',dg['state_ref'],'new' if dg['new_state'] else '','v',dg['version'])
print(' elements:',[e['label'][:14] for e in dg['elements']][:14]); print(' texts:',dg['texts'][:8])"
