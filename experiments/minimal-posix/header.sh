#!/bin/sh
set -eu
umask 077
REC_ACTIVE=
record_exit() {
    REC_CODE=$?
    trap - 0
    if [ -n "$REC_ACTIVE" ]; then
        printf '%s\n' "$REC_CODE" > "$REC_ACTIVE.status"
        printf 'FAILED %s status %s\n' "$REC_ACTIVE" "$REC_CODE" >&2
        cat "$REC_ACTIVE.stderr" >&2
    fi
    exit "$REC_CODE"
}
trap record_exit 0
record() {
    REC_ACTIVE="/record/$1"
    REC_EXPECTED=$2
    cp "/review/$1.sh" "$REC_ACTIVE.sh"
    if [ ! -f "$REC_ACTIVE.stdin" ]; then : > "$REC_ACTIVE.stdin"; fi
    if [ "$REC_EXPECTED" = 0 ]; then
        . "$REC_ACTIVE.sh" < "$REC_ACTIVE.stdin" > "$REC_ACTIVE.stdout" 2> "$REC_ACTIVE.stderr"
        REC_CODE=$?
    else
        # Only the independently owned single-command rollback is expected to fail.
        if (set +e; . "$REC_ACTIVE.sh") < "$REC_ACTIVE.stdin" > "$REC_ACTIVE.stdout" 2> "$REC_ACTIVE.stderr"; then
            REC_CODE=0
        else
            REC_CODE=$?
        fi
    fi
    printf '%s\n' "$REC_CODE" > "$REC_ACTIVE.status"
    printf 'CELL %s %s\n' "$1" "$REC_CODE"
    REC_ACTIVE=
    test "$REC_CODE" -eq "$REC_EXPECTED"
}
