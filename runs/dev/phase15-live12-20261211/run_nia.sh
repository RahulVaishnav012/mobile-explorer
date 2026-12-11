#!/bin/bash
cd "$(dirname "$0")/../../.." || exit 1
L=runs/dev/phase15-live12-20261211
INS="Owner instruction (Phase 15 sixteenth step, quoted: 'I authorize exactly ONE additional NIA navigation-suite attempt'): one attempt of the existing approved sequence N1 Saved, N2 Interests (approved amended revision 47e8a98e), N3 For you on verified ME_Android14_API34 and the documented Now in Android build; necessary launch, observation and stop operations only; no typing, toggles, permissions, network changes, data clear, installation or other gestures; one attempt including an infrastructure-failed or blocked execution; no replacement run and no replay of delivered or unknown-delivery actions"
$L/full_run.sh nia-repeat $L/specs-nia nia-suite-repeat "$INS" </dev/null > $L/out-nia-repeat.txt 2>&1
echo done > $L/nia.done
