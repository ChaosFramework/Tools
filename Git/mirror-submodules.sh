#!/usr/bin/env bash

# This script accepts the path to a .gitmodules file and adds all its submodules
# to the git repository at the current working directory.

set -euo pipefail

GITMODULES="${1:-.gitmodules}"

if [[ ! -f "$GITMODULES" ]]; then
    echo "Error: .gitmodules file not found: $GITMODULES" >&2
    exit 1
fi

declare -a order_paths=()
declare -A url_by_path=()

in_block=0
path=""
url=""

flush_block()
{
    if (( in_block )); then
        if [[ -z "${path:-}" ]]; then
            echo "Error: incomplete submodule entry - missing path" >&2
            exit 1
        elif [[ -z "${url:-}" ]]; then
            echo "Error: incomplete submodule entry - missing url" >&2
            exit 1
        else
            [[ -z "${url_by_path[$path]+_}" ]] && order_paths+=("$path")
            url_by_path["$path"]="$url"
        fi
    fi
}

while IFS= read -r line; do
    line="${line#"${line%%[![:space:]]*}"}"

    if [[ "$line" =~ ^\[submodule\ \" ]]; then
        flush_block
        in_block=1
        path=""
        url=""
        continue
    fi

    if [[ "$line" == \[* ]]; then
        echo "Error: malformed .gitmodules" >&2
        exit 1
    fi

    if (( in_block )); then
        if [[ "$line" =~ ^path[[:space:]]*=[[:space:]]*(.+)$ ]]; then
            path="${BASH_REMATCH[1]}"
        elif [[ "$line" =~ ^url[[:space:]]*=[[:space:]]*(.+)$ ]]; then
            url="${BASH_REMATCH[1]}"
        fi
    fi
done < "$GITMODULES"

flush_block

if (( ${#url_by_path[@]} == 0 )); then
    echo "No submodules found in $GITMODULES" >&2
    exit 1
fi

max_len=0
for p in "${order_paths[@]}"; do
    (( ${#p} > max_len )) && max_len=${#p}
done

echo "This adds the following submodules:"
for p in "${order_paths[@]}"; do
    pad=$((max_len - ${#p}))
    printf '    %s%*s = %s\n' "$p" "$pad" '' "${url_by_path[$p]}"
done

read -r -p "Proceed? (y/n): " answer
case "$answer" in
    y|Y)
        for p in "${order_paths[@]}"; do
            git submodule add "${url_by_path[$p]}" "$p"
        done
        ;;
    n|N)
        echo "Aborted."
        ;;
    *)
        echo "Answer 'y' or 'n'. Aborting."
        exit 1
        ;;
esac
