#!/bin/bash

# Matches configuration and platform for all projects in the provided solution file
# to those defined in the corresponding solution build configuration
# regardless of whether the project defines said configuration or platform.
#
# Arguments
#   $1: The solution file to process.

if [ ! -f "$1" ]; then
    echo "Solution file not found." >&2
    exit 404
fi

sed -i -E "s/(Debug|Release)\|([^\.]+).(ActiveCfg|Build.0)\ =\ .*/\1|\2.\3 = \1|\2/g" "$1"
