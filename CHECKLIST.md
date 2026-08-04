# Organize_Storage — Checklist

Purpose: Ansible + Python project to categorize and sync files across directories.

Prerequisites
- `ansible-core`, `ansible-vault` (if using vault files)
- Python 3 and `rsync`

Quick start
```bash
cd Organize_Storage
# Use Makefile helpers
make setup
make run
# Or run Python directly
python3 python/storage_organize_up.py
```

Verify
- Check logs `organize_log.txt` and any test output in `python/tests/`

Notes
- For simple operations prefer `Storage_Organize_v2` Python-only tool.
- Configure `env.yml` by copying `env.yml.example` and encrypting sensitive fields.
