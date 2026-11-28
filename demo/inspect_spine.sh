#!/usr/bin/env bash
S=$1

ssh -t "$MININET_USER@$MININET_VM" "sudo mnexec -a \$(pgrep -f 'mininet:S$S\$') tcpdump -i S$S-L1 -n -q src net 10.0.1.0/24"
