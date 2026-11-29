from __future__ import annotations

import arcade

from settings import ASSETS_DIR


class AudioManager:
    """Управляет звуковыми эффектами и фоновой музыкой из assets/sounds/."""

    def __init__(self) -> None:
        self.enabled = True
        self._sounds: dict[str, arcade.Sound | None] = {}
        self._music_player = None  # -> плеер для текущей фоновой музыки
        self._current_music_name: str | None = None  # -> имя играющего трека

    def play(self, name: str, volume: float = 0.3) -> None:
        if not self.enabled:
            return
        if name not in self._sounds:
            self._sounds[name] = self._load_sound(name)
        sound = self._sounds[name]
        if sound is not None:
            arcade.play_sound(sound, volume=max(0.0, min(1.0, volume)))

    def play_music(self, name: str, volume: float = 0.25, loop: bool = True) -> None:  # -> запуск музыки
        if not self.enabled:
            return
        if self._current_music_name == name and self._music_player is not None:  # -> не перезапускаем, если этот трек уже играет
            return
        self.stop_music()  # -> выключаем предыдущую мелодию
        if name not in self._sounds:
            self._sounds[name] = self._load_sound(name)
        sound = self._sounds[name]
        if sound is not None:
            self._music_player = sound.play(volume=max(0.0, min(1.0, volume)), loop=loop)  # -> запускаем трек
            self._current_music_name = name

    def stop_music(self) -> None:  # -> остановка музыки
        if self._music_player is not None:
            self._music_player.pause()
            self._music_player.delete()
            self._music_player = None
        self._current_music_name = None

    def _load_sound(self, name: str) -> arcade.Sound | None:
        sounds_dir = ASSETS_DIR / "sounds"
        for ext in (".wav", ".ogg", ".mp3"):
            path = sounds_dir / f"{name}{ext}"
            if path.exists():
                return arcade.load_sound(str(path))
        return None
