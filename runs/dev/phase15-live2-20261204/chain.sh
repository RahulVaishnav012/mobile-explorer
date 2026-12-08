#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live2-20261204
W=Q1-ad3b52fea9f021a1,Q1-37df9e7121d247df,Q1-e70c417ca75d434a
run(){ $L/full_run2.sh "$@" </dev/null > $L/out-$2.txt 2>&1; }
run wdio wdio2-run1 $L/specs-wdio2 $W '{}' '{}' wdio2-suite "Owner instruction (second live step, item 2): run the corrected W1->W2->W3 suite twice, navigation-only scope; this is run 1 of 2"
run wdio wdio2-run2 $L/specs-wdio2 $W '{}' '{}' wdio2-suite "Owner instruction (second live step, item 2): run the corrected W1->W2->W3 suite twice, navigation-only scope; this is run 2 of 2"
run authlab authlab-c $L/specs-authlab-c Q3-a5bdb816a148696e '{"persistent_state_change": true, "cleanup": true}' '{"account:reg-email": "env:ME_FIX_EMAIL", "account:reg-password": "env:ME_FIX_PW"}' authlab-c "Owner instruction (second live step, item 4): one execution of Group C, case Q3-a5bdb816a148696e rev 03666240..4855 with the approved cleanup record and runtime no-account precondition; no reset, reinstall or deletion of an existing account" private
run nia nia-d $L/specs-nia-d Q1-1733ca355ac07578,Q1-a2aa2f2197d25ebc '{}' '{}' nia-d "Owner instruction (second live step, item 5, group D): one execution of N1 then N2 with one Interests-container scroll and one scroll-until-UI sequence of at most six gestures; UI is an inferred exploratory target"
run wdio wdio-e $L/specs-wdio-e Q1-f7579282d45dcf9c '{"swipe_gestures": true, "persistent_state_change": true}' '{}' wdio-e "Owner instruction (second live step, item 5, group E): one execution of Swipe tap Q1-f7579282d45dcf9c rev 99985f5b...8f2 and one left swipe 0.6 on the uniquely bound card containing FULLY OPEN SOURCE; no swipe-result expectation"
echo done > $L/chain.done
