#!/bin/bash
# usage: snap.sh SUBDIR LABEL  (read-only storage snapshot of the fixture, root form, series c1-20261124)
cd "/home/kali/Desktop/Mobile Exploration"; D=runs/dev/phase10-storage-20261124/07-c1-fixture
$D/me.sh $1 storage-snapshot --package me.fixture.statelab --serial emulator-5556 --label "$2" --series c1-20261124 --access root > $D/$1/$2.json 2> $D/$1/$2.err
echo "$(date +%T) storage snapshot $2: $(python3 -c "import json;r=json.load(open('$D/$1/$2.json')).get('result',{});print(r.get('access_used'),r.get('evidence_completeness'),'entries',r.get('entries'),'dbs',r.get('databases'),'gaps',r.get('gaps'))")" | tee -a $D/steps.log
