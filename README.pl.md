![RGL Task Watch](docs/banner.svg)

# RGL Task Watch
[English](README.md) · [Licencja MIT](LICENSE)

Lokalny monitor usług systemd. Wykrywa zmianę wykonania, błędy, restarty i opcjonalnie brak postępu zadania na podstawie liczników cgroup v2. Nie odczytuje prywatnych logów ani linii poleceń, nie restartuje usług.

    git clone https://github.com/RGL-Ai-Lab/RGL-Task-Watch.git
    cd RGL-Task-Watch
    python3 task_watch.py --unit example-backup.service

Podstaw nazwę istniejącej usługi. Dodaj kolejne --unit dla wielu usług lub --user dla usług bieżącego użytkownika. Osobny --state dla każdej konfiguracji. Uruchamiaj cyklicznie przez wybrany harmonogram.

--stall-seconds 1200 włącza ostrzeganie o możliwym braku postępu. Stosuj do skończonych zadań, nie do bezczynnych usług stałych. Brak zmian CPU/I/O nie jest dowodem zawieszenia.

SUCCESS to normalne zakończenie procesu, a nie dowód prawidłowej kopii lub działania aplikacji. UNKNOWN oznacza brak wiarygodnych danych. Monitor może przeoczyć krótkie wykonania między pomiarami.

    python3 -m unittest -v

Linux, Python 3.9+, systemd. Wersja 0.1.0, wyłącznie odczyt i lokalny stan deduplikacji; brak automatycznych napraw.
