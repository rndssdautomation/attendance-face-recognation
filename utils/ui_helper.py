from PyQt5.QtWidgets import QApplication

class StyleScaler:
    @staticmethod
    def get_font_size(base_size, weight=0.9):
        screen = QApplication.primaryScreen()
        if not screen:
            return base_size
            
        current_width = screen.geometry().width()
        ratio = current_width / 1920
        
        scaled_size = int(base_size * (1 + (ratio - 1) * weight))
        
        return max(base_size, scaled_size)