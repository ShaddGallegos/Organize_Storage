# Organize_Storage

A multi-implementation (Python, Bash, Ansible) file-organization and synchronization tool. It scans directories recursively, categorizes files by type (Documents, Videos, Music, Pictures, Archives), de-duplicates using SHA256 hashing, resolves naming conflicts by comparing modification time and size, removes empty directories, logs every action, and can bidirectionally sync two directories via `rsync`. Git-related directories are always skipped so version control is never disrupted.

> See also [Storage_Organize_v2](../Storage_Organize_v2) — a simpler, standalone Python-only rewrite of this tool with dry-run-by-default and reversible operations, if you don't need the Ansible orchestration layer here.

## Contents

| File/Folder | Purpose |
|---|---|
| [Makefile](Makefile) | Standard project entry points: `setup`, `run`, `lint`, `test`, `encrypt`/`decrypt` vault files, `clean` |
| [python/storage_organize_up.py](python/storage_organize_up.py) | Main entry point — organizes a target/source directory pair, dedupes, syncs via rsync, cleans empty dirs |
| [python/organize_storage.py](python/organize_storage.py) | Placeholder module (stub) |
| [python/tests/](python/tests/) | Python test suite |
| [bash/lib/common.sh](bash/lib/common.sh) | Shared bash helpers for command/package checks |
| [bash/lib/utils.sh](bash/lib/utils.sh) | OS-detection utility functions |
| [bash/tests/test.sh](bash/tests/test.sh) | Bash test suite |
| [ansible/](ansible/) | Ansible role/playbook structure (tasks, templates, vars) |
| [env.yml.example](env.yml.example) | Template for environment variables (copy to `env.yml`) |
| [vault.yml.example](vault.yml.example) | Template for encrypted secrets (copy to `vault.yml` and encrypt) |

## Usage

**Direct Python execution**
```bash
python3 python/storage_organize_up.py
# Prompts for a TARGET directory and a SOURCE directory to organize/sync
```

**Via Makefile**
```bash
make setup      # Initialize env.yml, vault.yml, and vault password file
make run        # Execute the main playbook (site-Organize_Storage.yml)
make lint       # Lint Ansible files
make test       # Syntax-check playbooks
make encrypt    # Encrypt vault files
make decrypt    # Decrypt vault files
make clean      # Remove generated artifacts
```

## Requirements

- Python 3.x (standard library: `pathlib`, `shutil`, `hashlib`, `logging`, `subprocess`)
- `rsync`
- `ansible` and `ansible-vault` (for the Ansible workflow)
- Optional: `ansible-lint`

## Notes

- **No dry-run flag** — operations run live. Test against a copy of your data first.
- All actions are logged to `organize_log.txt`.
- File category mapping (extensions → Documents/Videos/Music/Pictures/Archives) lives in `python/storage_organize_up.py`.
