
# from PyQt5.QtWidgets import QApplication
# from PyQt5.QtCore import QRect
# import sys


# class ScreenProfile:
#     """Profil layar yang menentukan semua ukuran dan perilaku UI."""

#     # Nama profil
#     MONITOR_LAMA   = "monitor_lama"     # ≤ 1024x768, NO scroll
#     TABLET         = "tablet"           # < 1280x800
#     LAPTOP_BIASA   = "laptop_biasa"     # 1280x800 – 1600x900
#     LAPTOP_GAMING  = "laptop_gaming"    # 1600x900 – 1920x1080
#     MONITOR_BESAR  = "monitor_besar"    # > 1920x1080

#     def __init__(self, name, w, h):
#         self.name   = name
#         self.width  = w
#         self.height = h

#     # ── Font sizes ────────────────────────────────────────────────────────────
#     @property
#     def font_title(self):
#         return {
#             self.MONITOR_LAMA  : 16,
#             self.TABLET        : 18,
#             self.LAPTOP_BIASA  : 22,
#             self.LAPTOP_GAMING : 28,
#             self.MONITOR_BESAR : 34,
#         }[self.name]

#     @property
#     def font_subtitle(self):
#         return {
#             self.MONITOR_LAMA  : 12,
#             self.TABLET        : 13,
#             self.LAPTOP_BIASA  : 15,
#             self.LAPTOP_GAMING : 18,
#             self.MONITOR_BESAR : 22,
#         }[self.name]

#     @property
#     def font_body(self):
#         return {
#             self.MONITOR_LAMA  : 10,
#             self.TABLET        : 11,
#             self.LAPTOP_BIASA  : 13,
#             self.LAPTOP_GAMING : 15,
#             self.MONITOR_BESAR : 18,
#         }[self.name]

#     @property
#     def font_clock(self):
#         return {
#             self.MONITOR_LAMA  : 18,
#             self.TABLET        : 22,
#             self.LAPTOP_BIASA  : 28,
#             self.LAPTOP_GAMING : 36,
#             self.MONITOR_BESAR : 44,
#         }[self.name]

#     # ── Sidebar ───────────────────────────────────────────────────────────────
#     @property
#     def sidebar_width_expanded(self):
#         return {
#             self.MONITOR_LAMA  : 160,
#             self.TABLET        : 180,
#             self.LAPTOP_BIASA  : 220,
#             self.LAPTOP_GAMING : 260,
#             self.MONITOR_BESAR : 300,
#         }[self.name]

#     @property
#     def sidebar_width_collapsed(self):
#         return {
#             self.MONITOR_LAMA  : 48,
#             self.TABLET        : 55,
#             self.LAPTOP_BIASA  : 60,
#             self.LAPTOP_GAMING : 70,
#             self.MONITOR_BESAR : 80,
#         }[self.name]

#     @property
#     def sidebar_icon_size(self):
#         return {
#             self.MONITOR_LAMA  : 18,
#             self.TABLET        : 20,
#             self.LAPTOP_BIASA  : 22,
#             self.LAPTOP_GAMING : 26,
#             self.MONITOR_BESAR : 32,
#         }[self.name]

#     # ── Spacing & Padding ─────────────────────────────────────────────────────
#     @property
#     def content_margin(self):
#         return {
#             self.MONITOR_LAMA  : 8,
#             self.TABLET        : 12,
#             self.LAPTOP_BIASA  : 20,
#             self.LAPTOP_GAMING : 28,
#             self.MONITOR_BESAR : 36,
#         }[self.name]

#     @property
#     def content_spacing(self):
#         return {
#             self.MONITOR_LAMA  : 5,
#             self.TABLET        : 8,
#             self.LAPTOP_BIASA  : 12,
#             self.LAPTOP_GAMING : 15,
#             self.MONITOR_BESAR : 20,
#         }[self.name]

#     # ── Widget Heights ────────────────────────────────────────────────────────
#     @property
#     def status_bar_height(self):
#         return {
#             self.MONITOR_LAMA  : 35,
#             self.TABLET        : 40,
#             self.LAPTOP_BIASA  : 50,
#             self.LAPTOP_GAMING : 60,
#             self.MONITOR_BESAR : 70,
#         }[self.name]

#     @property
#     def button_height(self):
#         return {
#             self.MONITOR_LAMA  : 30,
#             self.TABLET        : 35,
#             self.LAPTOP_BIASA  : 40,
#             self.LAPTOP_GAMING : 45,
#             self.MONITOR_BESAR : 55,
#         }[self.name]

#     @property
#     def cam_min_height(self):
#         return {
#             self.MONITOR_LAMA  : 130,
#             self.TABLET        : 160,
#             self.LAPTOP_BIASA  : 200,
#             self.LAPTOP_GAMING : 240,
#             self.MONITOR_BESAR : 300,
#         }[self.name]

#     @property
#     def table_height(self):
#         return {
#             self.MONITOR_LAMA  : 80,
#             self.TABLET        : 100,
#             self.LAPTOP_BIASA  : 130,
#             self.LAPTOP_GAMING : 150,
#             self.MONITOR_BESAR : 200,
#         }[self.name]

#     @property
#     def clock_height(self):
#         return {
#             self.MONITOR_LAMA  : 35,
#             self.TABLET        : 45,
#             self.LAPTOP_BIASA  : 60,
#             self.LAPTOP_GAMING : 75,
#             self.MONITOR_BESAR : 90,
#         }[self.name]

#     @property
#     def logo_size(self):
#         return {
#             self.MONITOR_LAMA  : 50,
#             self.TABLET        : 60,
#             self.LAPTOP_BIASA  : 80,
#             self.LAPTOP_GAMING : 100,
#             self.MONITOR_BESAR : 120,
#         }[self.name]

#     @property
#     def nav_padding(self):
#         return {
#             self.MONITOR_LAMA  : "6px 8px",
#             self.TABLET        : "8px 10px",
#             self.LAPTOP_BIASA  : "10px 12px",
#             self.LAPTOP_GAMING : "12px 15px",
#             self.MONITOR_BESAR : "14px 18px",
#         }[self.name]

#     # ── Behaviour flags ───────────────────────────────────────────────────────
#     @property
#     def use_scroll(self):
#         return self.name != self.MONITOR_LAMA

#     @property
#     def show_logo(self):
#         return self.name not in (self.MONITOR_LAMA, self.TABLET)

#     @property
#     def show_logo_text(self):
#         return self.name != self.MONITOR_LAMA

#     @property
#     def table_rows_visible(self):
#         return {
#             self.MONITOR_LAMA  : 3,
#             self.TABLET        : 4,
#             self.LAPTOP_BIASA  : 5,
#             self.LAPTOP_GAMING : 6,
#             self.MONITOR_BESAR : 8,
#         }[self.name]

#     @property
#     def header_row_height(self):
#         return {
#             self.MONITOR_LAMA  : 22,
#             self.TABLET        : 26,
#             self.LAPTOP_BIASA  : 30,
#             self.LAPTOP_GAMING : 35,
#             self.MONITOR_BESAR : 40,
#         }[self.name]


# class ResponsiveManager:
#     _instance: "ResponsiveManager | None" = None

#     def __init__(self):
#         self._profile: ScreenProfile | None = None

#     @classmethod
#     def instance(cls) -> "ResponsiveManager":
#         if cls._instance is None:
#             cls._instance = cls()
#         return cls._instance

#     def detect(self, width: int, height: int) -> ScreenProfile:
#         """Deteksi profil berdasarkan resolusi saat ini."""
#         if width <= 1024 or height <= 768:
#             name = ScreenProfile.MONITOR_LAMA
#         elif width < 1280 or height < 800:
#             name = ScreenProfile.TABLET
#         elif width <= 1600 and height <= 900:
#             name = ScreenProfile.LAPTOP_BIASA
#         elif width <= 1920 and height <= 1080:
#             name = ScreenProfile.LAPTOP_GAMING
#         else:
#             name = ScreenProfile.MONITOR_BESAR

#         self._profile = ScreenProfile(name, width, height)
#         return self._profile

#     def detect_from_app(self) -> ScreenProfile:
#         """Otomatis detect dari QApplication primary screen."""
#         app = QApplication.instance()
#         if app:
#             screen = app.primaryScreen()
#             geo: QRect = screen.availableGeometry()
#             return self.detect(geo.width(), geo.height())
#         return self.detect(1366, 768)  # fallback

#     def detect_from_widget(self, widget) -> ScreenProfile:
#         return self.detect(widget.width(), widget.height())

#     @property
#     def profile(self) -> ScreenProfile:
#         if self._profile is None:
#             return self.detect_from_app()
#         return self._profile

#     def is_old_monitor(self) -> bool:
#         return self.profile.name == ScreenProfile.MONITOR_LAMA

#     def get_font_size(self, base: int, weight: float = 1.0) -> int:
#         # Gunakan font_body sebagai referensi skala
#         p = self.profile
#         scale = p.font_body / 13.0  # 13 = ukuran referensi laptop biasa
#         return max(8, int(base * scale * weight))
