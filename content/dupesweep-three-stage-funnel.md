---
title: What I Actually Tested Before Shipping a CLI That Deletes Your Files
subtitle: czkawka and fclones already solve deduplication well. This is about the parts that are easy to get wrong when a tool's job is moving your files.
tags: dotnet, open-source, software-engineering, cli, programming
publish_status: draft
---
There are already excellent duplicate-file finders: [czkawka](https://github.com/qarmin/czkawka)
(30k+ stars), [fclones](https://github.com/pkolaczk/fclones), fdupes, rmlint, dupeguru. If you
need one today, use one of those — they're mature, fast, and have years of real-world use
behind them. This isn't a pitch for a better one.

I shipped [DupeSweep](https://github.com/amasen02/dupesweep) (`dsweep`) anyway — a
duplicate-file finder and reclaimer for .NET 10, initial commit to feature-complete in one
sitting — because I wanted to show something more specific than "I can write a dedup tool."
The detection algorithm below isn't novel; it's the same staged size-then-hash approach
czkawka and fclones already use, because it's the correct way to do this, not a new way. What
I actually want a reader to look at is what happens *after* detection: the deliberate asymmetry
between quarantine and delete, restore's no-overwrite guarantee, and the 71 tests that exist
because a duplicate finder that's wrong about *reporting* something is annoying, but one that's
wrong about *moving or deleting* it is a data-loss bug.

## The three-stage funnel

DupeSweep never decides "these are duplicates" from a single signal — the same staged
approach the established tools in this space already use. It runs candidates through three
stages, each one more expensive than the last, and each one only sees the files that survived
the stage before it:

| Stage | Cost | What it does |
|---|---|---|
| 1. Group by size | Free — already have it from the directory listing | Files with a unique size can't have a duplicate. Discarded immediately. |
| 2. Quick hash | Cheap | SHA-256 of just the first 64 KB, computed in parallel across CPU cores. Narrows same-size files down to real candidates. |
| 3. Full hash | Only for survivors | A full-file SHA-256 confirms a true byte-for-byte match before anything is ever reported as a duplicate. |

The effect compounds: a file with a size no other file shares never gets hashed at all. A file
that shares a size with something else but differs in its first 64 KB never gets fully read.
Only files that are *still* indistinguishable after two cheap checks pay for a full-file hash.
Point `dsweep` at a photo library or a Downloads folder — the kind of place that accumulates
`report.pdf`, `report (1).pdf`, and `report (2).pdf` — and the tool spends its time on the
handful of files actually worth comparing, not on re-reading a 4 GB video nothing else in the
directory happens to resemble.

```
$ dsweep ~/Downloads
[1] 4.2 MB x 3 copies  (sha256 74c18fa049de…)
    KEEP      /home/ama/Downloads/report.pdf
    DUPLICATE /home/ama/Downloads/report (1).pdf
    DUPLICATE /home/ama/Downloads/old/report.pdf

dsweep: 1 duplicate group(s), 2 reclaimable file(s), 8.4 MB reclaimable.
```

## Reporting is not the dangerous part. Deleting is.

The funnel decides *what's* a duplicate. A separate, more conservative decision governs what
`dsweep` is allowed to *do* about it. By default, it does nothing but report — no file ever
moves or disappears just from running a scan.

When you do ask it to act, there are two modes, and they are not treated as equivalent:

- `--apply quarantine` moves every duplicate (never the file chosen to keep) into a
  `.dupesweep-quarantine` folder and writes a `manifest.json` recording each file's original
  location. You can review the quarantine folder at your leisure, and if you change your mind,
  `dsweep restore manifest.json` puts everything back — skipping, not overwriting, any file
  that was recreated at its original path since quarantining.
- `--apply delete` is permanent. There's no manifest, no undo. It exists for people who have
  already reviewed a report and know exactly what they want gone.

Quarantine is the one the README recommends, and it's the one I use myself. The asymmetry is
deliberate: recovering from "I quarantined the wrong thing" costs you opening a folder.
Recovering from "I deleted the wrong thing" doesn't have a fix. A tool whose whole job is
finding things to remove from your disk should make the safe path the default path, not an
opt-in flag you have to know to reach for.

## Testing a tool whose job is moving your files

A duplicate finder that reports something incorrectly is annoying. One that *quarantines* or
*deletes* something incorrectly is a data-loss bug. DupeSweep ships 71 xUnit tests, and they
lean hardest on exactly the paths where being wrong is expensive:

- The funnel is tested against same-size-but-different-content files specifically, because
  that's the case a size-only or first-bytes-only detector gets wrong silently.
- All four keep strategies (`first`, `oldest`, `newest`, `shortest-path`) are tested for which
  file in a group survives.
- Quarantine collision handling and restore's no-overwrite guarantee both have dedicated tests
  — restore skipping a file that was recreated since quarantine isn't an edge case I want to
  discover from a bug report.

Every filesystem-touching test builds its own isolated temp directory and cleans up after
itself, so the suite is deterministic and safe to run in parallel. CI runs it on both Ubuntu
and Windows on every change, plus CodeQL for static analysis. All of that — the funnel, the
four keep strategies, quarantine and restore, the JSON and text reporters, and the 71 tests
covering them — is the [initial commit](https://github.com/amasen02/dupesweep/commit/7afdbbbec55f54f737e5f1c09040e24fe063ed51).
The next day I came back and added Docker support: a multi-stage build that runs the full test
suite as a gate before it ever produces a runtime image, so a broken build can't ship a working
binary.

## Where this fits

I'm not going to pretend `dsweep` competes with a decade of czkawka releases on feature count.
If you're deciding what to actually run on your disk, use the mature tool. What I wanted this
project to demonstrate — and what I'd want someone evaluating my work to look at — is whether I
can identify the actually dangerous part of a problem (here: the tool can permanently delete
your files) and put the engineering effort where it matters, instead of spreading it evenly
across everything including the parts that don't carry risk.

## Try it

```bash
git clone https://github.com/amasen02/dupesweep.git
cd dupesweep
dotnet publish src/DupeSweep -c Release -r win-x64 --self-contained false -p:PublishSingleFile=true -o dist
# Linux: -r linux-x64   macOS (Apple Silicon): -r osx-arm64
```

```bash
dsweep ~/Photos ~/Backups/Photos --ext .jpg,.png --keep oldest
dsweep . --exclude node_modules --exclude .git --json
dsweep ~/Downloads --apply quarantine
```

It's [MIT-licensed](https://github.com/amasen02/dupesweep/blob/master/LICENSE), the issue
templates are open, and green CI (build + test on two OSes) is required on every pull request.
If you've got a keep strategy or apply mode you think is missing, I'd rather see it as an
issue than build it speculatively myself.
