# AI CODE DEPLOYMENT Specification

## 1. Purpose

This mechanism is designed to ease deployment of AI coding results into a users project:

Deliver new and modified files in a ZIP archive that can be previewed, validated and deployed into 
an existing project utilizing a tool (deploy_chatgpt) instead of manual file placement. Prevent incorrect destination paths, accidental 
duplicate modules and replacement of newer local source with changes based on stale source.

## 2. Project layout and destination

deploy_chatgpt runs from the directory containing all the project folders. For example:

```text
PyCharm/
    chatgpt/
    GeoFramework/
    LandWeaver/
    LandWeaverServer/
    GeoRasterTools/
    GeoVectorTools/
    LiteBuild/
```

`chatgpt/` is the zipfile download directory. A repository is an existing 
project directory.

Each archive targets exactly one project. Verify the exact project name, spelling, capitalization 
and repository-relative destination paths from current source, a supplied archive, a directory 
listing or explicit user instructions. 

## 3. Canonical ZIP layout

```text
GeoFramework_history_cleanup_20261203_01.zip
    deployment.json
    GeoFramework/
        geo_framework/
            yaml_util/
                yaml_configuration_history.py
                yaml_history_cleanup.py
```

- `deployment.json` is required at the ZIP root, outside the project directory.
- Every payload file is stored under the exact repository name, followed by its repository-relative
path.
- Include only new and modified files and their necessary changed dependencies/tests. Do not include
unchanged source, entire repositories, caches or unrelated artifacts unless 
 requested as deployable changes.
- Use a fresh, unique archive filename for each revision. The filename is descriptive only; it 
does not determine routing.
- Multiple projects require separate deployment ZIPs.
- Prefer regular ZIP members without explicit directory entries. If directory entries are present,
include only necessary ancestor directories.

## 4. Deployment manifest

The manifest is a UTF-8 JSON object with exactly two top-level keys: `repository` and `files`. No schema-version field or additional metadata is accepted by the current utility.

```json
{
  "repository": "GeoFramework",
  "files": {
    "geo_framework/yaml_util/yaml_configuration_history.py": {
      "action": "replace",
      "source_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    },
    "geo_framework/yaml_util/yaml_history_cleanup.py": {
      "action": "add"
    }
  }
}
```


| Field           | Requirement                                                                               |
|-----------------|-------------------------------------------------------------------------------------------|
| `repository`    | Exact name of one existing project directory; a single path component.                    |
| `files`         | Nonempty object mapping exact repository-relative POSIX paths to file declarations.       |
| `action`        | Exactly `add` or `replace`.                                                               |
| `source_sha256` | Required for `replace`; forbidden for `add`. Exactly 64 lowercase hexadecimal characters. |

An `add` declaration contains only `action`. A `replace` declaration contains exactly `action` and 
`source_sha256`. Duplicate JSON keys and additional fields are invalid. Manifest paths do not 
repeat the repository name. The set of manifest entries must match the archive payload exactly: 
for each key `path`, there must be one member `repository/path`, and no undeclared payload files.

The protocol does not 
support deleting, renaming or moving files. Handle such changes explicitly outside this archive 
contract with the user's agreement.

## 5. Source freshness and hashes

For every replacement:

1. Obtain the actual current original source file from the user or a  current source archive.
2. Calculate SHA-256 from its exact bytes **before editing**. Preserve the original independently 
from the working copy.
3. Modify a separate copy and package the complete resulting file, not a diff.
4. Record the original hash as `source_sha256`.

Use raw bytes, not decoded text, reserialized YAML, normalized line endings, copied snippets or a 
reconstructed file. Do not hash the modified output as the original. Do not invent a hash, use a 
hash of a different file, or obtain a fresh hash for a stale implementation merely to make 
deployment pass.

Do not reconstruct a replacement module from memory. If the current source is unavailable or its 
freshness is uncertain, request the current file. A previous assistant-generated revision is 
suitable as a baseline only when its deployment/current status is established and its exact bytes 
are accessible. Do not disguise a replacement as `add` to avoid source verification.

Example using Python's standard library:

```python
from hashlib import sha256
from pathlib import Path

original = Path("original/yaml_configuration_history.py")
source_sha256 = sha256(original.read_bytes()).hexdigest()
```

At deployment, a differing replacement target must match this hash. A missing replacement target or 
an existing addition target with different bytes is an error. If the destination already equals 
the payload byte-for-byte, the engine reports `UNCHANGED`; this permits safe retries of previously 
written files. No Git commit, clean working tree or tracked-file status is required.

## 6. Path and archive requirements

Use forward-slash-separated relative paths with exact case. Do not include absolute paths, drive 
prefixes, backslashes, NUL characters, empty components, `.` or `..` components, or colons. Do not 
target `.git` at any level. Do not package symlinks or other nonregular payloads. Avoid duplicate 
names, case-conflicting paths, and file/directory conflicts. Existing destination parents and 
files must not be symlinks. New destination subdirectories are permitted when explicitly intended.

## 7. Required packaging verification

Before delivering a ZIP, the assistant must:

- Confirm each project and destination path, and classify each file as an addition or 
replacement.
- Confirm replacement hashes against the actual preserved original bytes.
- Review the modified files and include every necessary changed dependency.
- Validate the strict manifest structure and exact one-to-one payload correspondence, including 
case and safe paths.

Generate the manifest programmatically from verified paths and original files rather than typing 
source hashes manually. If the deployment engine is available, validate the finished archive 
against a temporary project populated with the exact original source bytes. This does not 
substitute for the user's local preview.

## 8. User deployment workflow

From the projects root, after downloading the archive into `chatgpt/`:

```bash
python deploy_chatgpt.py --zipdir chatgpt
```

Optional:

```bash
python deploy_chatgpt.py --zipdir chatgpt --ignore_warnings
```

`--zipdir` defaults to `chatgpt`; `--ignore_warnings` defaults to false. PySide6 is required for the GUI.

Select the archive, review the planned `ADD`, `REPLACE` and `UNCHANGED` actions and diagnostics, then click **Deploy**. More than six declared files triggers a warning. Warnings remain visible even when dialogs are suppressed. Errors cannot be bypassed. No payload is written during preview.

The utility revalidates the approved plan, stages the payloads and rechecks targets before writing. Individual file replacements are atomic; multi-file deployment is not transactional. On a partial write failure, inspect the reported written paths before retrying. Identical already-deployed files can be skipped on a subsequent preview. The ZIP is deleted only after successful file deployment and successful archive deletion; otherwise it is retained where possible. No automatic backup or Git rollback is performed.

## 9. Diagnostic contract

The console provides readable messages and a structured JSON report. Copy Diagnostics copies both. The JSON includes archive, repository, diagnostics, files_written and written_paths; each diagnostic contains severity, code, message, path and details. Hash mismatches include expected and actual SHA-256 in details. Duplicate warnings include matching and affected paths.

| Code                       | Severity  | Meaning / corrective action                                                            |
|----------------------------|-----------|----------------------------------------------------------------------------------------|
| `MISSING_MANIFEST`         | Error     | Required root `deployment.json` is missing; regenerate using this specification.       |
| `INVALID_MANIFEST`         | Error     | Invalid JSON, schema, declarations or archive correspondence; regenerate.              |
| `SOURCE_HASH_MISMATCH`     | Error     | Obtain current destination source and reapply intended changes to it.                  |
| `REPLACE_TARGET_MISSING`   | Error     | Verify exact destination and obtain the current source; do not silently change to add. |
| `ADD_TARGET_EXISTS`        | Error     | Existing target differs from payload; investigate whether replacement was intended.    |
| `REPOSITORY_NOT_FOUND`     | Error     | Verify project directory and exact repository name.                                    |
| `REPOSITORY_SCAN_FAILED`   | Error     | Resolve filesystem scan failure.                                                       |
| `INVALID_DESTINATION_PATH` | Error     | Correct unsafe, conflicting or otherwise invalid archive/destination path.             |
| `ARCHIVE_CORRUPT`          | Error     | Archive cannot be read or verified; regenerate or download again.                      |
| `PLAN_CHANGED`             | Error     | Review a fresh plan; archive or destination changed after preview.                     |
| `WRITE_FAILED`             | Error     | Inspect written paths and resolve failure before retrying.                             |
| `ARCHIVE_DELETE_FAILED`    | Error     | Payload deployment completed but archive cleanup failed.                               |
| `DUPLICATE_BASENAME`       | Warning   | Review reported duplicate paths; never automatically delete or redirect a file.        |
| `FILE_COUNT_EXCEEDED`      | Warning   | More than six files; review intended scope.                                            |

When a deployment error is pasted into ChatGPT, use the diagnostic code and reported paths to 
resolve the specific issue. Preserve the intended changes, obtain fresh source when required, 
and produce a new uniquely named canonical archive. Do not recommend bypassing manifest or hash 
validation.

## 10. Standing instruction for coding assistants

For GeoSuite source-change deliveries intended for this utility, follow this document without 
requiring the user to repeat it. Deliver only the changed files in the canonical ZIP format, 
with a manifest generated from verified destinations and exact original bytes. 

**One canonical packaging format. No guessing. No manual installs.**
