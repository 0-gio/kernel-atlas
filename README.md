# Kernel Atlas

Read the [mission](MISSION.md) and browse the [AVM inventory](archives.csv).
Each [release record](releases) links the archive to commits in the component repositories.
An inventory entry alone says only that AVM listed the file. Versions are filename hints.
A missing component means the extractor did not identify a full source tree.

## Repeating an import

Use Python 3.11 or later, Git, curl, jq and libarchive. Run the following in
kernel-atlas, substituting a release filename stem for ID. Use a fresh directory
to keep the verification independent of the published trees.

    id=ID
    record=releases/$id.json
    work=$(mktemp -d)
    curl -fLSs "$(jq -r .url "$record")" -o "$work/vendor.tar"
    echo "$(jq -r .sha256 "$record")  $work/vendor.tar" | sha256sum -c -
    git worktree add --detach "$work/recipe" "$(jq -r .atlas_revision "$record")"
    for project in linux busybox iproute2 u-boot; do git init "$work/$project"; done
    python3 -m venv "$work/env"
    "$work/env/bin/pip" install -r "$work/recipe/requirements.txt"
    mkdir "$work/data"
    "$work/env/bin/python" "$work/recipe/extract.py" "$id" "$work/vendor.tar" "$work/data" > "$work/data/$id.json"
    jq -S '[.components[]|[.project,.path,.tree,.package]]' "$record" > "$work/expected"
    jq -S '[.components[]|[.project,.path,.tree,.package]]' "$work/data/$id.json" | diff -u "$work/expected" -

An exclamation mark in a path denotes an inner archive. Git retains file contents,
executable bits and symlinks. Archive ordering, owner, timestamps and empty
directories are outside the tree. The first 12 hex digits of SHA-256 over the URL
identify the publication.

For new imports, refresh the inventory with `python3 discover.py > archives.csv`
and commit the tools and inventory first. Use sibling component repositories.
Start their imports and packages branches at the published main and packages tips
where available. Run `python3 publish.py data/ID.json` with extraction output saved
next to its configuration files. Push imports to main and packages to packages
before publishing the records. Parents track ingestion order only. Compare snapshots
directly by commit ID. A separate package commit retains the vendor patch series
when supplied with an inner tarball.

## Build checks

[Actions](https://github.com/0-gio/kernel-atlas/actions/workflows/build.yml) reads
the queue at the triggering revision. Each task names a release, a zero-based
component index and a project. Run `bash build.sh TASK` in a disposable Ubuntu
24.04 environment with the dependencies in the workflow. Vendor makefiles execute
code. Use an isolated environment without credentials.

Linux targets vmlinux with the published configuration. BusyBox and iproute2 are
native host compilation checks. The build script documents configuration selection
and compatibility adjustments. A linked ELF establishes compilation for those
inputs only. Firmware assembly, boot and device tests are separate questions.

Run `python3 plan.py 4` after adding release records to schedule new inputs
with a concurrency limit of four. [builds.json](builds.json) maps every component
to its CI task. Identical source trees, vendor packages and relevant configuration
sets share one build. The map tracks assignments. Consult the corresponding
workflow run for the result. A new queue triggers a build on push.
