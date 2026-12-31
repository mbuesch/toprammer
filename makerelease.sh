#!/bin/sh

srcdir="$(dirname "$(realpath "$0")")"
srcdir="$srcdir" # git repos root

die() { echo "$*"; exit 1; }

# Import the makerelease.lib
# https://bues.ch/cgit/misc.git/plain/makerelease.lib
for path in $(echo "$PATH" | tr ':' ' '); do
	[ -f "$MAKERELEASE_LIB" ] && break
	MAKERELEASE_LIB="$path/makerelease.lib"
done
[ -f "$MAKERELEASE_LIB" ] && . "$MAKERELEASE_LIB" || die "makerelease.lib not found."

hook_get_version()
{
	local file="$1/libtoprammer/main.py"
	version="$(sed -n 's/^[[:space:]]*VERSION[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' "$file" | head -n1)"
	[ -n "$version" ] ||\
		die "Failed to get version"
}

project=toprammer
default_archives=py-sdist-xz
makerelease "$@"
