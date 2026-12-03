<a id="snapshot-và-đầu-ra-để-review"></a>

# Snapshots and outputs for review

`onecrew.snapshots.Snapshots` saves blobs under SHA-256 outside the project. Controller only captures specific file lists; does not auto - scan repo - wide. Not for common control/credential, symlink/junction, submodule, Windows device or case collision paths. The handler still needs to select context that does not contain secrets in regular named files.

Snapshot keeps working bytes (including binary, untracked, deleted) and each Git index stage/mode/blob in the scope, with HEAD. Read back working/index/HEAD before publication to detect simultaneous editing. Limit 2 MB/file, 16 MB/snapshot, 200 files; exceeding the limit, stop, do not cut content silently.

`overlay(base, changes, owned)` creates only new versions of the assigned files. `diff(before, after)` uses output cards. `materialize(revision, directory)` restores working bytes to the non - existing directory; `staged=True` outputs staged bytes separately, rejects unresolved conflicts. API does not fix the current source or Git index, does not auto - manifest. commit/integrate. Manifest keeps conflict stages for later processing.

Write blob/manifest via temporary file, flush + fsync + replace; hash is checked before returning reference. Failure blob/manifest or disk write failed to count as successful checkpoints. Orphan blob after crash may remain; garbage collect is not yet self - generating. This is to preserve content in the scope, not to clone the entire repository or restore executable permissions on all OS.

Evidence CP01–CP03: six tests in `tests/test_snapshots.py` check dirty/staged/untracked/deleted/binary, source race, corrupt hash, disk failure, ownership/path and do not overwrite destination. Cleanup error readonly Git object on Windows was fixed in fixture. Snapshot runtime and CLI output card are connected in the next round.
