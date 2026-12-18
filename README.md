![RGL Task Watch](docs/banner.svg)

# RGL Task Watch
**See execution failures, restarts and possible stalls without reading private logs.**

[Polski](README.pl.md) · [MIT](LICENSE) · [Validation](docs/VALIDATION.md)

A small, local, read-only systemd observer derived from the task watcher used in RGL AI Lab. It reports execution states, identifies new invocations, deduplicates events, and optionally observes cgroup CPU and I/O counters for batch jobs.

![Illustrated monitoring flow](docs/flow.svg)

## Quick start

Linux with systemd, Python 3.9+; cgroup v2 is needed only for optional progress observations.

    git clone https://github.com/RGL-Ai-Lab/RGL-Task-Watch.git
    cd RGL-Task-Watch
    python3 task_watch.py --unit example-backup.service --unit example-worker.service

Replace unit names with existing services. Use --user for your current user's systemd manager. Choose a separate --state file per configuration. Each execution prints one JSON report and saves bounded deduplication state. Run periodically using your preferred scheduler. No administrator privileges are required for readable properties; unavailable evidence stays UNKNOWN.

Optional batch-job progress warning:

    python3 task_watch.py --unit example-backup.service --stall-seconds 1200

Enable only for finite jobs expected to make measurable progress. Unchanged CPU/I/O counters do not prove a hang; idle services can legitimately do no work. The monitor never restarts, kills, or repairs a service.

## Report

RUNNING, SUCCESS, FAILED, IDLE, UNKNOWN; events include RESTART and POSSIBLE_STALL. SUCCESS means a normal exit code 0, not application-level acceptance or successful recovery. The first run reports observable states. Exit 2 means a failed unit, 3 unknown evidence, 0 otherwise.

This is polling, not an exhaustive journal; very short jobs between samples may be missed. Restart counts depend on systemd. The watcher writes local state only; no journal content, credentials, command lines or remote notification transports are collected.

    python3 -m unittest -v

Version 0.1.0 · [RGL Open Source](https://github.com/RGL-Ai-Lab) · [YouTube](https://www.youtube.com/channel/UCF1jxJh6JCfRQazdSQlh79g) · [Patronite](https://patronite.pl/retrogaminglab)
