# DOLBY & DTS CINEMA 3D PRO 🎬🎧

[![GitHub release](https://img.shields.io/github/v/release/DolphinPS2/Dolby-DTS-Cinema-3D-Pro)](https://github.com/DolphinPS2/Dolby-DTS-Cinema-3D-Pro)
[![Snapcraft](https://snapcraft.io/dolby-dts-cinema-3d/badge.svg)](https://snapcraft.io/dolby-dts-cinema-3d)

Гибридная аудиоконсоль 5.1 / 7.1 для Linux (CachyOS / KDE Plasma / PipeWire).
Проект объединяет в себе лучшие алгоритмы объемного звука, визуализацию VFD и удобное управление профилями.

## 📸 Скриншоты
![Главное окно](screenshots/main.png)

## 🚀 Возможности
- **5.1 Cinema:** Матричный апмикс стерео в 5.1 с использованием PSD, 12 профилей EQ и задержек.
- **7.1 HRTF:** Бинауральный конвольвер на базе HeSuVi (поддержка 55+ WAV файлов).
- **Функция «Широкий центр»:** Психоакустическое расширение сцены (эффект Хааса) без потери разборчивости диалогов.
- **Регулировка тылов:** Усиление задних каналов до +6 дБ для компенсации тихого мастеринга.
- **Поддержка Bypass:** Возможность наложить эффект «Широкий центр» прямо на оригинальный звук без эквалайзеров.
- **Современный UI:** Поддержка 12 цветовых тем, VFD-дисплей с анализом спектра.

## 📦 Установка
### Способ 1: Snap (Рекомендуемый)
`sudo snap install dolby-dts-cinema-3d
sudo snap connect dolby-dts-cinema-3d:pipewire && sudo snap connect dolby-dts-cinema-3d:audio-record  # Разрешить доступ к PipeWire и спектру`

### Способ 2: Из исходного кода
1. Установите зависимости: `pip install -r requirements.txt`
2. Убедитесь, что установлены `pipewire`, `pipewire-pulse`, `wireplumber`.
3. Запустите приложение: `python3 main.py`

## 📝 Лицензия
MIT License. Проект не является официальным продуктом Dolby или DTS. Все торговые марки принадлежат их владельцам.

### ⚡ Быстрый запуск (Linux / CachyOS / Arch)
```bash
./install.sh  # Создаст .venv, поставит зависимости и ярлык в меню
./run.sh      # Запуск консоли
```

### 🎧 Сторонние ресурсы (HRIR-слепки)
Импульсные отклики (WAV-файлы в каталоге `hrir/`), используемые для бинауральной виртуализации 7.1 HRTF, взяты из открытого проекта **HeSuVi** и принадлежат их соответствующим авторам.
