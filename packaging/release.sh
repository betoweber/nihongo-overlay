#!/bin/sh
# Publishes a version. Nothing goes to main without a pull request, so there are two steps:
# release.sh --homebrew   on the branch, once checks.yml has passed: commits the checksum for Homebrew, to go into the pull request
# release.sh              on main, after the merge: pushes the tag of packaging/version.txt, and release.yml does the rest
# release.sh --notes      what the releases page says: this version's part of CHANGELOG.md
# release.sh --find [N]   only the number of the run of checks.yml that built these programs, for all three systems or N of them, or nothing
set -eu
cd "$(dirname "$0")/.."

# The newest commit whose programs are the same as here, those of merged branches too, built for `$1` systems.
find_run() {
    for commit in $(git rev-list -n 20 HEAD); do
        git diff --quiet "$commit" HEAD -- . ':(exclude,glob)*.md' ':!docs' ':!deploy' ':!Casks' ':(exclude,glob)site/*/**' ':(exclude,glob)site/*.[!s]*' ':!packaging/release.sh' || continue
        for run in $(gh run list --workflow checks.yml --commit "$commit" --status success --json databaseId --jq '.[].databaseId'); do
            # A run may have built nothing, or its files may be too old to be kept.
            kept=$(gh api "repos/{owner}/{repo}/actions/runs/$run/artifacts" --jq '[.artifacts[] | select(.expired | not) | .name | select(startswith("yomibento-"))] | length')
            [ "$kept" -lt "${1:-3}" ] || { echo "$run"; return 0; }
        done
    done
}

notes() {
    changes=$(awk -v v="$(cat packaging/version.txt)" '/^\[/ { on = 0 } /^## \[/ { on = index($0, "## [" v "]") == 1; next } on' CHANGELOG.md)
    [ -n "$changes" ] || { echo "CHANGELOG.md says nothing about $(cat packaging/version.txt)." >&2; return 1; }
    printf '%s\n' "$changes"
}

if [ "${1:-}" = --find ]; then find_run "${2:-3}"; exit; fi
if [ "${1:-}" = --notes ]; then notes; exit; fi
[ -z "$(git status --porcelain)" ] || { echo "Commit your changes first." >&2; exit 1; }
tag=v$(cat packaging/version.txt)
! git rev-parse -q --verify "refs/tags/$tag" >/dev/null || { echo "$tag exists already: raise packaging/version.txt." >&2; exit 1; }
notes >/dev/null
run=$(find_run)
[ -n "$run" ] || { echo "checks.yml has not finished well for these programs on GitHub." >&2; exit 1; }
temporary=$(mktemp -d)
trap 'rm -rf "$temporary"' EXIT
gh run download "$run" --name yomibento-macos --dir "$temporary"
sum=$(cut -d' ' -f1 "$temporary/Ukiwa-macos-arm64-app.tar.gz.sha256")
if [ "${1:-}" = --homebrew ]; then
    sed -i.old -e "s/^  version .*/  version \"${tag#v}\"/" -e "s/^  sha256 .*/  sha256 \"$sum\"/" Casks/yomibento.rb
    rm Casks/yomibento.rb.old
    git diff --quiet || git commit -qm "Homebrew: $tag" Casks/yomibento.rb
    exit
fi
git fetch -q origin main
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ] || { echo "Do this on main, after the merge." >&2; exit 1; }
grep -q "sha256 \"$sum\"" Casks/yomibento.rb || { echo "The cask has another checksum: first a pull request with release.sh --homebrew." >&2; exit 1; }
git tag "$tag"
git push origin "$tag"
