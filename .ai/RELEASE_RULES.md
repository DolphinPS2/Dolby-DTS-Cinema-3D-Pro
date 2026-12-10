# Правила сборки, упаковки и публикации Linux-проектов (для ИИ)

При подготовке любого Linux-проекта к публикации на GitHub обязательно соблюдать следующие стандарты:

## 1. Обязательный набор установочных пакетов в GitHub Releases
Каждый релиз должен автоматически собирать и прикреплять в Assets все 6 форматов:
1. **`.deb`** (`*_all.deb`) — для Ubuntu, Debian, Linux Mint, Deepin.
2. **`.pkg.tar.zst`** (`*-any.pkg.tar.zst`) — для CachyOS, Arch Linux, Manjaro, EndeavourOS (через `packaging/aur/PKGBUILD`).
3. **`.AppImage`** (`*-x86_64.AppImage`) — портативный запуск на любом дистрибутиве.
4. **`.run`** (`*-linux.run`) — самораспаковывающийся универсальный установщик в 1 клик.
5. **`-gui-installer.tar.gz`** — архив с `INSTALL.desktop` для графической установки.
6. **`.snap`** (`*_amd64.snap`) — через `snapcraft.yaml` и `snapcore/action-build@v1`.

## 2. Кросс-дистрибутивная совместимость кода
* **Только XDG-пути для записи:** Никогда не сохранять конфиги, логи, кэш или состояние рядом со скриптом (`BASE_DIR`). Все пользовательские данные писать строго в `~/.config/<app-name>/` или `~/.local/share/<app-name>/`, так как `/usr/share/`, `AppImage` и `Snap` доступны только для чтения.
* **Проверка реального GUI-фреймворка:** Перед генерацией зависимостей проверять импорты в `main.py` (`PySide6` или `PyQt6`) и прописывать точные имена системных пакетов для каждого дистрибутива.
* **Универсальный фолбэк (`compat/install_universal.sh`):** Если при запуске в системе не хватает зависимостей, автоматически запускать установщик (через `pacman` / `apt` / `dnf` / `zypper` или изолированное `.venv` через `uv`).

## 3. Автоматическая проверка и публикация (GitHub Actions)
* Обязательная матрица проверки в контейнерах: **Ubuntu 24.04 (с Xvfb GUI)**, **Debian 12**, **Fedora 41**, **openSUSE Tumbleweed**, **Arch Linux**.
* Все собранные файлы автоматически публикуются в **GitHub Releases** через `softprops/action-gh-release@v2` с описанием возможностей и команд установки на русском языке.
* Папка `dist/` должна быть в `.gitignore` и не коммититься в репозиторий.

## 4. Защита от регулярных ошибок (обязательно проверять)
* **Отсутствие `python3-pyside6` в репозиториях Ubuntu/Debian:** Если приложение использует `PySide6`, запрещено добавлять `python3-pyside6*` в `Depends` пакета `.deb` или в `apt-get install`. В `.deb` указывать только `python3, python3-venv, python3-pip` (и системные `numpy`/`scipy`), а `PySide6` разворачивать в `~/.local/share/<app-name>/venv` через `python3 -m venv --system-site-packages`.
* **Запуск строго через обёртку `/usr/bin/<app-name>`:** В `.desktop`-файлах и CI-тестах (`xvfb-run`) запускать приложение только через лаунчер `/usr/bin/<app-name>`, а не напрямую через `python3 /usr/share/.../main.py`, иначе системный Python не увидит `PySide6` внутри `venv`.
* **Никакого `fpm` и ограничений по тегам:** Не заменять `compat/build_releases.sh` на генераторы вроде `fpm` и не ограничивать запуск CI только тегами `v*` — релиз со всеми 6 форматами должен собираться при каждом пуше в `main`.
* **Полный URL для `appimagetool`:** При скачивании `appimagetool-x86_64.AppImage` всегда указывать полный путь `https://github.com` и проверять файл через `file` (чтобы не скачался HTML `<!DOCTYPE html>`).
* **Защита длинных URL от обрезания в чате:** Никогда не вставлять прямые длинные ссылки целиком в команды — разбивать URL на две переменные (`BASE="https://github.com"` и `URL_PATH="/AppImage/..."`) и склеивать их при выполнении, чтобы фильтр интерфейса не обрезал путь до домена.
* **Точечная дозагрузка ассетов (`gh release upload --clobber`):** Если в релизе не хватает одного файла или его нужно пересобрать, собирать его локально и заливать напрямую через `gh release upload <tag> <file> --clobber` вместо перезапуска всего 5-минутного CI/CD.
* **Зависимости графики в `snapcraft.yaml` (`stage-packages`):** Для любого приложения на `PySide6` / `PyQt6` обязательно включать в `stage-packages` пакеты `libxkbcommon0`, `libxkbcommon-x11-0`, `libgl1`, `libegl1`, `libdbus-1-3`, `libfontconfig1`, `libxcb-cursor0`, иначе Snap упадет с `ImportError: libxkbcommon.so.0`.
* **Переменная `LD_LIBRARY_PATH` в `snapcraft.yaml`:** Для Snap на базе `core24` без `gnome` extension обязательно прописывать в `apps.<name>.environment` путь `LD_LIBRARY_PATH: $SNAP/usr/lib/x86_64-linux-gnu:$SNAP/lib/x86_64-linux-gnu`, иначе Python/PySide6 не найдет библиотеки из `stage-packages` (`libxkbcommon.so.0`).
* **Соответствие `base` и `QT_PLUGIN_PATH` в `snapcraft.yaml`:** Для `base: core22` путь к плагинам PySide6 всегда `$SNAP/lib/python3.10/site-packages/PySide6/Qt/plugins`, а для `base: core24` — `$SNAP/lib/python3.12/site-packages/PySide6/Qt/plugins`. Всегда включать полный набор `libxcb-*` и `libxkbcommon*` в `stage-packages`.
* **Утилиты `pactl` и `parec` в `snapcraft.yaml`:** Для аудиоприложений на PipeWire/PulseAudio обязательно добавлять `pulseaudio-utils` в `stage-packages` и `PATH: $SNAP/usr/bin:$SNAP/bin:$PATH` в `environment`.
