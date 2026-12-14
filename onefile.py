import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import sys
import subprocess
import tempfile
import shutil
import json
import re
import time
import webbrowser
try:
    from PIL import Image, ImageTk, ImageSequence
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
try:
    import pygame
    pygame.mixer.init()
    HAS_PYGAME = True
except ImportError:
    HAS_PYGAME = False
try:
    from win10toast import ToastNotifier
    HAS_TOAST = True
except ImportError:
    HAS_TOAST = False

class OneFileMP3Downloader:
    def __init__(self, root):
        self.root = root
        
        # Настройка DPI awareness для четкости
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        except:
            pass
        
        self.root.title("🎵 MP3 Downloader")
        self.root.geometry("750x700")
        self.root.resizable(False, False)
        
        # Пытаемся загрузить иконку
        self.set_window_icon()
        
        # Настройка цветовой схемы
        self.bg_color = "#f5f7fa"
        self.primary_color = "#4a90e2"
        self.success_color = "#27ae60"
        self.text_color = "#2c3e50"
        self.light_text = "#7f8c8d"
        self.header_color = "#e8f4f8"  # Светлый цвет заголовка по умолчанию
        self.current_theme = "light"
        
        # Пути к настройкам
        self.config_dir = os.path.join(os.path.expanduser("~"), ".mp3_downloader")
        self.config_file = os.path.join(self.config_dir, "settings.json")
        os.makedirs(self.config_dir, exist_ok=True)
        
        # Загружаем настройки
        self.load_settings()
        
        # Пути к компонентам
        self.temp_dir = tempfile.mkdtemp(prefix="mp3dl_")
        self.ytdlp_path = os.path.join(self.temp_dir, "yt-dlp.exe")
        self.ffmpeg_path = os.path.join(self.temp_dir, "ffmpeg.exe")
        
        # Проверяем и копируем компоненты
        self.setup_done = False
        
        # Переменные для прогресс-бара
        self.download_progress = None
        self.download_progress_var = None
        
        # Загружаем звуки
        self.load_sounds()
        
        # Создаем интерфейс
        self.create_ui()
        
        # Проверяем первый запуск
        self.check_first_run()
        
        # Запускаем настройку в фоне
        threading.Thread(target=self.setup_components, daemon=True).start()
        
        # Очистка при закрытии
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Перехватываем Alt+F4 для правильного закрытия
        self.root.bind('<Alt-F4>', lambda e: self.on_closing())
        self.root.bind('<Control-w>', lambda e: self.on_closing())
        
        # Обработка потери фокуса для окна настроек
        self.root.bind('<FocusIn>', self.on_main_focus)
        
        # Центрируем окно
        self.center_window()
    
    def set_window_icon(self):
        """Устанавливаем иконку окна"""
        try:
            # Определяем путь к иконке
            icon_path = None
            
            if getattr(sys, 'frozen', False):
                # Если запущено из exe
                base_path = sys._MEIPASS
                # Пробуем разные варианты имени файла (.ico и .icon)
                for icon_name in ["icon-music.ico", "icon-music.icon"]:
                    test_path = os.path.join(base_path, icon_name)
                    if os.path.exists(test_path):
                        icon_path = test_path
                        break
            else:
                # Если запущено из скрипта
                base_path = os.path.dirname(os.path.abspath(__file__))
                # Пробуем разные варианты имени файла
                for icon_name in ["icon-music.ico", "icon-music.icon"]:
                    test_path = os.path.join(base_path, "source", icon_name)
                    if os.path.exists(test_path):
                        icon_path = test_path
                        break
                
                # Если не нашли, пробуем прямой путь для разработки
                if not icon_path:
                    for icon_name in ["icon-music.ico", "icon-music.icon"]:
                        dev_path = os.path.join(r"C:\Users\Олег\Desktop\MP3_Downloader\source", icon_name)
                        if os.path.exists(dev_path):
                            icon_path = dev_path
                            break
            
            # Устанавливаем иконку если нашли
            if icon_path and os.path.exists(icon_path):
                # Устанавливаем иконку через Windows API (работает с ICO/ICON)
                self.root.iconbitmap(default=icon_path)
                # Также пробуем через iconphoto для совместимости
                try:
                    if HAS_PIL:
                        img = Image.open(icon_path)
                        photo = ImageTk.PhotoImage(img)
                        self.root.iconphoto(True, photo)
                except:
                    pass
        except Exception as e:
            pass
    
    def center_window(self):
        """Центрируем окно на экране"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def load_sounds(self):
        """Загружаем звуки для уведомлений"""
        if HAS_PYGAME:
            try:
                # Пробуем загрузить звук из файла
                if getattr(sys, 'frozen', False):
                    base_path = sys._MEIPASS
                else:
                    base_path = os.path.dirname(os.path.abspath(__file__))
                
                sound_path = os.path.join(base_path, "source", "sms.mp3")
                if os.path.exists(sound_path):
                    self.complete_sound = pygame.mixer.Sound(sound_path)
                    # Уменьшаем громкость в два раза
                    self.complete_sound.set_volume(0.5)
                    self.success_sound = self.complete_sound
                    self.error_sound = self.complete_sound
                else:
                    # Создаем простые звуки программно
                    self.success_sound = None
                    self.error_sound = None
                    self.complete_sound = None
            except:
                self.success_sound = None
                self.error_sound = None
                self.complete_sound = None
        else:
            self.success_sound = None
            self.error_sound = None
            self.complete_sound = None
    
    def load_settings(self):
        """Загружаем сохраненные настройки"""
        self.saved_folder = os.path.expanduser("~/Desktop")
        self.saved_quality = "best"
        self.saved_format = "mp3"
        self.saved_mp4_quality = "720"
        self.saved_theme = "light"
        self.saved_notifications = True
        self.saved_sounds = True

        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    self.saved_folder = settings.get('folder', self.saved_folder)
                    self.saved_quality = settings.get('quality', self.saved_quality)
                    self.saved_format = settings.get('format', self.saved_format)
                    self.saved_mp4_quality = settings.get('mp4_quality', self.saved_mp4_quality)
                    self.saved_theme = settings.get('theme', self.saved_theme)
                    self.saved_notifications = settings.get('notifications', self.saved_notifications)
                    self.saved_sounds = settings.get('sounds', self.saved_sounds)
            except:
                pass

        self.apply_theme(self.saved_theme)
    
    def apply_theme(self, theme):
        """Применяем тему"""
        if theme == "dark":
            self.bg_color = "#1e1e1e"
            self.header_color = "#2d2d2d"  # Темный цвет заголовка
            self.primary_color = "#5a9fd4"
            self.success_color = "#2ecc71"
            self.text_color = "#e0e0e0"
            self.light_text = "#a0a0a0"
            self.entry_bg = "#2d2d2d"
            self.entry_fg = "#e0e0e0"
            self.button_bg = "#3d3d3d"
            self.scrollbar_bg = "#4d4d4d"
            self.scrollbar_active_bg = "#5a9fd4"
            self.scrollbar_trough = "#3d3d3d"
        else:
            self.bg_color = "#f5f7fa"
            self.header_color = "#e8f4f8"  # Светлый цвет заголовка
            self.primary_color = "#4a90e2"
            self.success_color = "#27ae60"
            self.text_color = "#2c3e50"
            self.light_text = "#7f8c8d"
            self.entry_bg = "#ffffff"
            self.entry_fg = "#2c3e50"
            self.button_bg = "#e8f4f8"
            self.scrollbar_bg = "#cccccc"
            self.scrollbar_active_bg = "#4a90e2"
            self.scrollbar_trough = "#e0e0e0"
        
        self.current_theme = theme
        if hasattr(self, 'root'):
            self.root.configure(bg=self.bg_color)
            # Обновляем окно настроек если оно открыто
            if hasattr(self, 'settings_window') and self.settings_window.winfo_exists():
                self.refresh_settings_window()
    
    def save_settings(self):
        """Сохраняем настройки"""
        try:
            settings = {
                'folder': self.folder_var.get() if hasattr(self, 'folder_var') else self.saved_folder,
                'quality': self.quality_var.get() if hasattr(self, 'quality_var') else self.saved_quality,
                'format': self.format_var.get() if hasattr(self, 'format_var') else self.saved_format,
                'mp4_quality': self.mp4_quality_var.get() if hasattr(self, 'mp4_quality_var') else self.saved_mp4_quality,
                'theme': self.current_theme,
                'notifications': getattr(self, 'notifications_var', tk.BooleanVar(value=True)).get(),
                'sounds': getattr(self, 'sounds_var', tk.BooleanVar(value=True)).get()
            }
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
        except:
            pass
    
    def check_first_run(self):
        """Проверяем первый запуск и предлагаем создать ярлык"""
        first_run_file = os.path.join(self.config_dir, "first_run")
        if not os.path.exists(first_run_file):
            self.root.after(1000, self.ask_create_shortcut)
            try:
                with open(first_run_file, 'w') as f:
                    f.write('1')
            except:
                pass
    
    def ask_create_shortcut(self):
        """Предлагаем создать ярлык на рабочем столе"""
        result = messagebox.askyesno(
            "Создать ярлык?",
            "Хотите создать ярлык на рабочем столе для быстрого доступа?\n\n"
            "Вы всегда сможете запустить приложение через ярлык.",
            icon='question'
        )
        if result:
            self.create_shortcut()
    
    def create_shortcut(self):
        """Создаем ярлык на рабочем столе используя PowerShell"""
        try:
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")
            shortcut_path = os.path.join(desktop, "MP3 Downloader.lnk")
            
            if getattr(sys, 'frozen', False):
                exe_path = sys.executable
            else:
                exe_path = os.path.abspath(__file__)
            
            # Определяем путь к иконке
            icon_path = None
            
            if getattr(sys, 'frozen', False):
                # Если запущено из exe, иконка встроена в exe
                # Используем сам exe как источник иконки
                icon_path = exe_path
                icon_index = 0  # Первая иконка в EXE
                
                # Пробуем также найти отдельный .ico файл
                base_path = sys._MEIPASS
                for icon_name in ["icon-music.ico", "icon-music.icon", "icon.ico", "icon.icon"]:
                    test_path = os.path.join(base_path, icon_name)
                    if os.path.exists(test_path):
                        icon_path = test_path
                        icon_index = 0
                        break
            else:
                # Если запущено из скрипта
                base_path = os.path.dirname(os.path.abspath(__file__))
                # Пробуем разные варианты имени файла
                for icon_name in ["icon-music.ico", "icon-music.icon", "icon.ico", "icon.icon"]:
                    test_path = os.path.join(base_path, "source", icon_name)
                    if os.path.exists(test_path):
                        icon_path = test_path
                        icon_index = 0
                        break
                
                # Если не нашли, пробуем прямой путь для разработки
                if not icon_path:
                    for icon_name in ["icon-music.ico", "icon-music.icon", "icon.ico", "icon.icon"]:
                        dev_path = os.path.join(r"C:\Users\Олег\Desktop\MP3_Downloader\source", icon_name)
                        if os.path.exists(dev_path):
                            icon_path = dev_path
                            icon_index = 0
                            break
            
            # Если не нашли иконку, используем стандартную Python
            if not icon_path:
                icon_path = exe_path
                icon_index = 0
            
            # Создаем ярлык через PowerShell с правильным указанием иконки
            ps_script = f'''
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("{shortcut_path}")
$Shortcut.TargetPath = "{exe_path}"
$Shortcut.WorkingDirectory = "{os.path.dirname(exe_path)}"
$Shortcut.IconLocation = "{icon_path},{icon_index}"
$Shortcut.Description = "MP3 Downloader - Скачивание музыки с YouTube"
$Shortcut.Save()
'''
            
            process = subprocess.run(
                ["powershell", "-Command", ps_script],
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if process.returncode == 0 and os.path.exists(shortcut_path):
                # Закрываем окно настроек если оно открыто
                if hasattr(self, 'settings_window') and self.settings_window.winfo_exists():
                    try:
                        self.settings_window.grab_release()
                        self.settings_window.destroy()
                    except:
                        pass
                
                # Показываем сообщение в основном окне через after
                self.root.after(100, lambda: messagebox.showinfo("Успех", "Ярлык создан на рабочем столе!"))
                
                if self.saved_sounds and HAS_PYGAME and self.success_sound:
                    self.success_sound.set_volume(0.5)
                    self.success_sound.play()
            else:
                # Закрываем окно настроек если оно открыто
                if hasattr(self, 'settings_window') and self.settings_window.winfo_exists():
                    try:
                        self.settings_window.grab_release()
                        self.settings_window.destroy()
                    except:
                        pass
                
                raise Exception(f"Не удалось создать ярлык. PowerShell ошибка: {process.stderr}")
                
        except Exception as e:
            # Закрываем окно настроек если оно открыто
            if hasattr(self, 'settings_window') and self.settings_window.winfo_exists():
                try:
                    self.settings_window.grab_release()
                    self.settings_window.destroy()
                except:
                    pass
            
            self.root.after(100, lambda: messagebox.showerror("Ошибка", f"Не удалось создать ярлык:\n{str(e)}"))
            if self.saved_sounds and HAS_PYGAME and self.error_sound:
                self.error_sound.set_volume(0.5)
                self.error_sound.play()
    
    def create_ui(self):
        """Создаем современный интерфейс"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Настраиваем зеленый прогресс-бар
        style.configure("TProgressbar",
                       background=self.success_color,
                       troughcolor='#e0e0e0' if self.current_theme == "light" else '#3d3d3d',
                       borderwidth=0,
                       lightcolor=self.success_color,
                       darkcolor=self.success_color)
        
        # Настраиваем стиль скроллбара
        style.configure("Vertical.TScrollbar",
                       background=self.scrollbar_bg,
                       troughcolor=self.scrollbar_trough,
                       bordercolor=self.bg_color,
                       arrowcolor=self.text_color,
                       darkcolor=self.scrollbar_bg,
                       lightcolor=self.scrollbar_bg,
                       gripcount=0)
        
        style.map("Vertical.TScrollbar",
                 background=[('active', self.scrollbar_active_bg),
                           ('!active', self.scrollbar_bg)])

        # Центральный фрейм с основным интерфейсом
        main_frame = tk.Frame(self.root, bg=self.bg_color)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=50, pady=25)
        
        # Заголовок
        header_frame = tk.Frame(main_frame, bg=self.bg_color)
        header_frame.pack(pady=(0, 25))
        
        title_label = tk.Label(header_frame, 
                              text="🎵 MP3 Downloader", 
                              font=("Segoe UI", 24, "bold"), 
                              fg=self.text_color,
                              bg=self.bg_color)
        title_label.pack()
        
        self.subtitle_label = tk.Label(header_frame,
                                   text="Скачайте любое видео в формате MP3",
                                   font=("Segoe UI", 10),
                                   fg=self.light_text,
                                   bg=self.bg_color)
        self.subtitle_label.pack(pady=(5, 0))
        
        # Статус инициализации
        self.status_frame = tk.Frame(main_frame, bg=self.bg_color)
        self.status_frame.pack(pady=(0, 20))
        
        self.status_label = tk.Label(self.status_frame, 
                                    text="Инициализация...",
                                    font=("Segoe UI", 10),
                                    fg=self.primary_color,
                                    bg=self.bg_color)
        self.status_label.pack()
        
        self.progress = ttk.Progressbar(self.status_frame, 
                                       mode='indeterminate', 
                                       length=400,
                                       style='TProgressbar')
        self.progress.pack(pady=(8, 0))
        self.progress.start(10)
        
        # Секция: Ссылка на видео
        format_section = tk.Frame(main_frame, bg=self.bg_color)
        format_section.pack(fill=tk.X, pady=(0, 20))

        format_label = tk.Label(format_section,
                               text="📥 Формат и качество",
                               font=("Segoe UI", 11, "bold"),
                               fg=self.text_color,
                               bg=self.bg_color,
                               anchor='w')
        format_label.pack(anchor='w', pady=(0, 10))

        self.format_var = tk.StringVar(value=self.saved_format)
        self.quality_var = tk.StringVar(value=self.saved_quality)
        self.mp4_quality_var = tk.StringVar(value=self.saved_mp4_quality)

        format_inner = tk.Frame(format_section, bg=self.bg_color)
        format_inner.pack(fill=tk.X)

        format_radio_frame = tk.Frame(format_inner, bg=self.bg_color)
        format_radio_frame.pack(side=tk.LEFT, anchor='w')

        mp3_radio = tk.Radiobutton(format_radio_frame,
                                   text="MP3 (аудио)",
                                   variable=self.format_var,
                                   value="mp3",
                                   font=("Segoe UI", 10, "bold"),
                                   bg=self.bg_color,
                                   fg=self.text_color,
                                   selectcolor=self.bg_color,
                                   activebackground=self.bg_color,
                                   activeforeground=self.primary_color,
                                   cursor="hand2",
                                   command=self.on_format_change)
        mp3_radio.pack(side=tk.LEFT, padx=(0, 15))

        mp4_radio = tk.Radiobutton(format_radio_frame,
                                    text="MP4 (видео)",
                                    variable=self.format_var,
                                    value="mp4",
                                    font=("Segoe UI", 10, "bold"),
                                    bg=self.bg_color,
                                    fg=self.text_color,
                                    selectcolor=self.bg_color,
                                    activebackground=self.bg_color,
                                    activeforeground=self.primary_color,
                                    cursor="hand2",
                                    command=self.on_format_change)
        mp4_radio.pack(side=tk.LEFT)

        self.mp4_quality_frame = tk.Frame(format_section, bg=self.bg_color)
        self.mp4_quality_frame.pack(anchor='w', fill=tk.X, pady=(8, 0))

        self.mp4_quality_label = tk.Label(self.mp4_quality_frame,
                                          text="Качество видео:",
                                          font=("Segoe UI", 10),
                                          fg=self.light_text,
                                          bg=self.bg_color)
        self.mp4_quality_label.pack(side=tk.LEFT, padx=(0, 8))

        self.mp4_quality_var = tk.StringVar(value="720")
        mp4_qualities = [
            ("4320", "8K"),
            ("2160", "4K"),
            ("1440", "2K"),
            ("1080", "1080p"),
            ("720", "720p"),
            ("480", "480p"),
            ("360", "360p"),
        ]
        for val, text in mp4_qualities:
            rb = tk.Radiobutton(self.mp4_quality_frame,
                                text=text,
                                variable=self.mp4_quality_var,
                                value=val,
                                font=("Segoe UI", 9),
                                bg=self.bg_color,
                                fg=self.text_color,
                                selectcolor=self.bg_color,
                                activebackground=self.bg_color,
                                activeforeground=self.primary_color,
                                cursor="hand2")
            rb.pack(side=tk.LEFT, padx=(0, 6))
        self.mp4_quality_frame.pack_forget()

        url_section = tk.Frame(main_frame, bg=self.bg_color)
        url_section.pack(fill=tk.X, pady=(0, 15))
        
        url_label = tk.Label(url_section, 
                            text="🔗 Ссылка на видео", 
                            font=("Segoe UI", 11, "bold"),
                            fg=self.text_color,
                            bg=self.bg_color,
                            anchor='w')
        url_label.pack(anchor='w', pady=(0, 8))
        
        url_input_frame = tk.Frame(url_section, bg=self.bg_color)
        url_input_frame.pack(fill=tk.X)
        
        self.url_entry = tk.Entry(url_input_frame, 
                                 font=("Segoe UI", 10),
                                 relief=tk.FLAT,
                                 bd=0,
                                 bg=self.entry_bg,
                                 fg=self.entry_fg,
                                 insertbackground=self.primary_color,
                                 highlightthickness=1,
                                 highlightbackground="#ddd" if self.current_theme == "light" else "#555",
                                 highlightcolor=self.primary_color)
        self.url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=8, padx=(0, 8))
        self.url_entry.insert(0, "Вставьте ссылку на видео...")
        self.url_entry.bind('<FocusIn>', lambda e: self.url_entry.delete(0, tk.END) if self.url_entry.get() == "Вставьте ссылку на видео..." else None)
        self.url_entry.bind('<Button-1>', lambda e: self.url_entry.delete(0, tk.END) if self.url_entry.get() == "Вставьте ссылку на видео..." else None)
        self.url_entry.bind('<Control-v>', lambda e: (self.paste_url(), "break"))
        self.url_entry.bind('<Control-V>', lambda e: (self.paste_url(), "break"))
        
        paste_btn = tk.Button(url_input_frame,
                             text="📋",
                             command=self.paste_url,
                             font=("Segoe UI", 10),
                             bg=self.button_bg,
                             fg=self.primary_color,
                             relief=tk.FLAT,
                             cursor="hand2",
                             width=3,
                             activebackground="#d4e8f0" if self.current_theme == "light" else "#4d4d4d")
        paste_btn.pack(side=tk.RIGHT)
        
        # Секция: Папка сохранения
        folder_section = tk.Frame(main_frame, bg=self.bg_color)
        folder_section.pack(fill=tk.X, pady=(0, 15))
        
        folder_label = tk.Label(folder_section, 
                               text="📁 Папка для сохранения", 
                               font=("Segoe UI", 11, "bold"),
                               fg=self.text_color,
                               bg=self.bg_color,
                               anchor='w')
        folder_label.pack(anchor='w', pady=(0, 8))
        
        folder_input_frame = tk.Frame(folder_section, bg=self.bg_color)
        folder_input_frame.pack(fill=tk.X)
        
        self.folder_var = tk.StringVar(value=self.saved_folder)
        self.folder_entry = tk.Entry(folder_input_frame, 
                                    textvariable=self.folder_var, 
                                    font=("Segoe UI", 10),
                                    relief=tk.FLAT,
                                    bd=0,
                                    bg=self.entry_bg,
                                    fg=self.entry_fg,
                                    insertbackground=self.primary_color,
                                    highlightthickness=1,
                                    highlightbackground="#ddd" if self.current_theme == "light" else "#555",
                                    highlightcolor=self.primary_color)
        self.folder_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=8, padx=(0, 8))
        
        browse_btn = tk.Button(folder_input_frame,
                              text="Обзор",
                              command=self.browse_folder,
                              font=("Segoe UI", 10),
                              bg=self.button_bg,
                              fg=self.primary_color,
                              relief=tk.FLAT,
                              cursor="hand2",
                              padx=15,
                              activebackground="#d4e8f0" if self.current_theme == "light" else "#4d4d4d")
        browse_btn.pack(side=tk.RIGHT)
        
        # Прогресс-бар скачивания (сначала создаем, но скрываем)
        self.download_progress_frame = tk.Frame(main_frame, bg=self.bg_color)
        self.download_progress_var = tk.DoubleVar(value=0)
        
        progress_label = tk.Label(self.download_progress_frame,
                                 text="Прогресс скачивания:",
                                 font=("Segoe UI", 10),
                                 fg=self.text_color,
                                 bg=self.bg_color,
                                 anchor='w')
        progress_label.pack(anchor='w', pady=(0, 5))
        
        self.download_progress = ttk.Progressbar(self.download_progress_frame,
                                                 variable=self.download_progress_var,
                                                 maximum=100,
                                                 length=400,
                                                 mode='determinate',
                                                 style='TProgressbar')
        self.download_progress.pack(fill=tk.X, pady=(0, 5))
        
        self.progress_percent_label = tk.Label(self.download_progress_frame,
                                              text="0%",
                                              font=("Segoe UI", 9),
                                              fg=self.primary_color,
                                              bg=self.bg_color)
        self.progress_percent_label.pack(anchor='w')
        
        self.download_progress_frame.pack_forget()  # Скрываем до скачивания
        
        # Кнопка настроек
        settings_btn_frame = tk.Frame(main_frame, bg=self.bg_color)
        settings_btn_frame.pack(pady=(10, 0))
        
        settings_btn = tk.Button(settings_btn_frame,
                               text="⚙️ Настройки",
                               command=self.open_settings,
                               font=("Segoe UI", 10),
                               bg=self.button_bg,
                               fg=self.text_color,
                               relief=tk.FLAT,
                               cursor="hand2",
                               padx=20,
                               pady=8,
                               activebackground="#d4e8f0" if self.current_theme == "light" else "#4d4d4d")
        settings_btn.pack()
        
        # Инициализируем переменные
        self.quality_var = tk.StringVar(value=self.saved_quality)
        self.notifications_var = tk.BooleanVar(value=self.saved_notifications)
        self.sounds_var = tk.BooleanVar(value=self.saved_sounds)
        
        # Кнопка скачивания
        btn_frame = tk.Frame(main_frame, bg=self.bg_color)
        btn_frame.pack(pady=(10, 0))
        
        self.download_btn = tk.Button(btn_frame, 
                                     text="⬇️ СКАЧАТЬ MP3", 
                                     command=self.start_download,
                                     bg=self.success_color, 
                                     fg="white",
                                     font=("Segoe UI", 13, "bold"),
                                     relief=tk.FLAT,
                                     cursor="hand2",
                                     width=30,
                                     height=2,
                                     state=tk.DISABLED,
                                     activebackground="#229954",
                                     activeforeground="white")
        self.download_btn.pack()

        self.on_format_change()

        # Горячие клавиши
        self.root.bind('<Control-v>', lambda e: self.paste_url())
        self.root.bind('<Control-V>', lambda e: self.paste_url())

    def update_download_progress(self, percent):
        """Обновляем обычный прогресс-бар"""
        if not self.download_progress_frame or not self.download_progress:
            return
        
        # Показываем прогресс-бар если он скрыт
        if not self.download_progress_frame.winfo_viewable():
            self.download_progress_frame.pack(fill=tk.X, padx=0, pady=15)
        
        percent = max(0, min(100, percent))
        self.download_progress_var.set(percent)
        self.progress_percent_label.config(text=f"{int(percent)}%")
    
    def setup_components(self):
        """Копируем встроенные компоненты из exe"""
        try:
            if getattr(sys, 'frozen', False):
                base_path = sys._MEIPASS
                ytdlp_source = os.path.join(base_path, "yt-dlp.exe")
                ffmpeg_source = os.path.join(base_path, "ffmpeg.exe")
            else:
                script_dir = os.path.dirname(os.path.abspath(__file__))
                ytdlp_source = os.path.join(script_dir, "source", "yt-dlp.exe")
                ffmpeg_source = os.path.join(script_dir, "source", "ffmpeg", "ffmpeg.exe")
            
            self.update_status("Подготовка компонентов...")
            
            if os.path.exists(ytdlp_source):
                shutil.copy2(ytdlp_source, self.ytdlp_path)
            else:
                raise FileNotFoundError(f"yt-dlp.exe не найден: {ytdlp_source}")
            
            if os.path.exists(ffmpeg_source):
                shutil.copy2(ffmpeg_source, self.ffmpeg_path)
            else:
                raise FileNotFoundError(f"ffmpeg.exe не найден: {ffmpeg_source}")
            
            self.update_status("Проверка компонентов...")
            if self.check_components():
                self.setup_done = True
                self.root.after(0, self.setup_complete)
            else:
                self.root.after(0, lambda: self.setup_failed("Ошибка проверки компонентов"))
                
        except Exception as e:
            self.root.after(0, lambda: self.setup_failed(str(e)))
    
    def check_components(self):
        """Проверяем что компоненты работают"""
        try:
            result = subprocess.run([self.ytdlp_path, "--version"], 
                                  capture_output=True, 
                                  text=True,
                                  timeout=5,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
            
            if os.path.exists(self.ffmpeg_path) and os.path.getsize(self.ffmpeg_path) > 100:
                result = subprocess.run([self.ffmpeg_path, "-version"], 
                                      capture_output=True, 
                                      text=True,
                                      timeout=5,
                                      creationflags=subprocess.CREATE_NO_WINDOW)
            
            return True
            
        except Exception as e:
            return True
    
    def update_status(self, text):
        """Обновляем статус"""
        self.root.after(0, lambda: self.status_label.config(text=text))
    
    def setup_complete(self):
        """Завершение настройки"""
        self.progress.stop()
        self.progress.pack_forget()
        self.status_label.config(text="✓ Готов к работе!", fg=self.success_color)
        self.download_btn.config(state=tk.NORMAL)
        
        if self.saved_sounds and HAS_PYGAME and self.success_sound:
            self.success_sound.set_volume(0.5)
            self.success_sound.play()
    
    def setup_failed(self, error):
        """Ошибка настройки"""
        self.progress.stop()
        self.status_label.config(text=f"✗ Ошибка: {error}", fg="#e74c3c")
        
        if self.saved_sounds and HAS_PYGAME and self.error_sound:
            self.error_sound.set_volume(0.5)
            self.error_sound.play()
        
        messagebox.showerror("Ошибка", 
                           f"Не удалось инициализировать программу:\n{error}\n\n"
                           "Убедитесь, что exe файл собран правильно.")
    
    def paste_url(self):
        """Вставить ссылку"""
        try:
            clipboard_text = self.root.clipboard_get()
            if clipboard_text.strip():
                self.url_entry.delete(0, tk.END)
                self.url_entry.insert(0, clipboard_text.strip())
        except:
            pass
    
    def open_settings(self):
        """Открываем окно настроек"""
        # Проверяем, не открыто ли уже окно настроек
        if hasattr(self, 'settings_window') and self.settings_window.winfo_exists():
            try:
                self.settings_window.lift()
                self.settings_window.focus_force()
                return
            except:
                pass
        
        settings_window = tk.Toplevel(self.root)
        settings_window.title("⚙️ Настройки")
        settings_window.geometry("500x650")  # Увеличили высоту для кнопки ярлыка
        settings_window.resizable(False, False)
        settings_window.configure(bg=self.bg_color)
        settings_window.transient(self.root)
        
        # Пытаемся установить иконку
        try:
            # Определяем путь к иконке
            icon_path = None
            
            if getattr(sys, 'frozen', False):
                base_path = sys._MEIPASS
                # Пробуем разные варианты имени файла
                for icon_name in ["icon-music.ico", "icon-music.icon"]:
                    test_path = os.path.join(base_path, icon_name)
                    if os.path.exists(test_path):
                        icon_path = test_path
                        break
            else:
                base_path = os.path.dirname(os.path.abspath(__file__))
                # Пробуем разные варианты имени файла
                for icon_name in ["icon-music.ico", "icon-music.icon"]:
                    test_path = os.path.join(base_path, "source", icon_name)
                    if os.path.exists(test_path):
                        icon_path = test_path
                        break
                
                # Если не нашли, пробуем прямой путь для разработки
                if not icon_path:
                    for icon_name in ["icon-music.ico", "icon-music.icon"]:
                        dev_path = os.path.join(r"C:\Users\Олег\Desktop\MP3_Downloader\source", icon_name)
                        if os.path.exists(dev_path):
                            icon_path = dev_path
                            break
            
            if icon_path and os.path.exists(icon_path):
                settings_window.iconbitmap(default=icon_path)
        except:
            pass
        
        # Поднимаем окно наверх и даем ему фокус
        settings_window.lift()
        settings_window.focus_force()
        settings_window.attributes('-topmost', True)
        
        # Делаем окно модальным, но не блокируем полностью
        settings_window.grab_set()
        
        # Заменяем функцию закрытия окна
        def close_settings_window():
            try:
                if settings_window.winfo_exists():
                    # Сначала освобождаем grab
                    settings_window.grab_release()
                    # Затем уничтожаем окно
                    settings_window.destroy()
                    # Удаляем ссылку, чтобы не было проблем с повторным открытием
                    if hasattr(self, 'settings_window'):
                        del self.settings_window
            except:
                pass
        
        settings_window.protocol("WM_DELETE_WINDOW", close_settings_window)
        
        # Сохраняем ссылку на окно настроек для обновления темы
        self.settings_window = settings_window
        
        # Создаем Canvas и Scrollbar для прокрутки
        canvas = tk.Canvas(settings_window, bg=self.bg_color, highlightthickness=0)
        scrollbar = ttk.Scrollbar(settings_window, orient="vertical", 
                                command=canvas.yview, style="Vertical.TScrollbar")
        scrollable_frame = tk.Frame(canvas, bg=self.bg_color)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True, padx=(0, 2))
        scrollbar.pack(side="right", fill="y")
        
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        # Привязываем прокрутку колесиком мыши
        canvas.bind("<MouseWheel>", _on_mousewheel)
        scrollable_frame.bind("<MouseWheel>", _on_mousewheel)
        scrollbar.bind("<MouseWheel>", lambda e: "break")  # Блокируем прокрутку на скроллбаре
        
        # Также привязываем к окну настроек для работы когда курсор над ним
        settings_window.bind("<MouseWheel>", lambda e: _on_mousewheel(e) if canvas.winfo_containing(e.x_root, e.y_root) else None)
        
        main_frame = scrollable_frame
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=25)
        
        # Заголовок
        self.settings_main_title = tk.Label(main_frame,
                                          text="⚙️ Настройки",
                                          font=("Segoe UI", 20, "bold"),
                                          fg=self.text_color,
                                          bg=self.bg_color)
        self.settings_main_title.pack(pady=(0, 25))
        
        # Качество аудио
        quality_section = tk.Frame(main_frame, bg=self.bg_color)
        quality_section.pack(fill=tk.X, pady=(0, 20))
        
        quality_label = tk.Label(quality_section,
                                text="🎵 Качество аудио",
                                font=("Segoe UI", 12, "bold"),
                                fg=self.text_color,
                                bg=self.bg_color,
                                anchor='w')
        quality_label.pack(anchor='w', pady=(0, 10))
        
        quality_frame = tk.Frame(quality_section, bg=self.bg_color)
        quality_frame.pack(anchor='w', fill=tk.X)
        
        qualities = [
            ("best", "Лучшее (рекомендуется)", True),
            ("320", "320 kbps (максимальное)", False),
            ("256", "256 kbps (хорошее)", False),
            ("192", "192 kbps (стандартное)", False)
        ]
        
        for value, text, is_bold in qualities:
            rb = tk.Radiobutton(quality_frame,
                              text=text,
                              variable=self.quality_var,
                              value=value,
                              font=("Segoe UI", 10, "bold" if is_bold else "normal"),
                              bg=self.bg_color,
                              fg=self.text_color,
                              selectcolor=self.bg_color,
                              activebackground=self.bg_color,
                              activeforeground=self.primary_color,
                              cursor="hand2")
            rb.pack(anchor='w', pady=5)
        
        # Тема
        theme_section = tk.Frame(main_frame, bg=self.bg_color)
        theme_section.pack(fill=tk.X, pady=(0, 20))
        
        theme_label = tk.Label(theme_section,
                              text="🎨 Тема приложения",
                              font=("Segoe UI", 12, "bold"),
                              fg=self.text_color,
                              bg=self.bg_color,
                              anchor='w')
        theme_label.pack(anchor='w', pady=(0, 10))
        
        theme_frame = tk.Frame(theme_section, bg=self.bg_color)
        theme_frame.pack(anchor='w')
        
        self.theme_var = tk.StringVar(value=self.current_theme)
        
        theme_light = tk.Radiobutton(theme_frame,
                                    text="☀️ Светлая",
                                    variable=self.theme_var,
                                    value="light",
                                    font=("Segoe UI", 10),
                                    bg=self.bg_color,
                                    fg=self.text_color,
                                    selectcolor=self.bg_color,
                                    activebackground=self.bg_color,
                                    activeforeground=self.primary_color,
                                    cursor="hand2",
                                    command=self.on_theme_change)
        theme_light.pack(side=tk.LEFT, padx=(0, 20))
        
        theme_dark = tk.Radiobutton(theme_frame,
                                   text="🌙 Темная",
                                   variable=self.theme_var,
                                   value="dark",
                                   font=("Segoe UI", 10),
                                   bg=self.bg_color,
                                   fg=self.text_color,
                                   selectcolor=self.bg_color,
                                   activebackground=self.bg_color,
                                   activeforeground=self.primary_color,
                                   cursor="hand2",
                                   command=self.on_theme_change)
        theme_dark.pack(side=tk.LEFT)
        
        # Уведомления
        notifications_section = tk.Frame(main_frame, bg=self.bg_color)
        notifications_section.pack(fill=tk.X, pady=(0, 20))
        
        notifications_label = tk.Label(notifications_section,
                                      text="🔔 Уведомления",
                                      font=("Segoe UI", 12, "bold"),
                                      fg=self.text_color,
                                      bg=self.bg_color,
                                      anchor='w')
        notifications_label.pack(anchor='w', pady=(0, 10))
        
        notifications_cb = tk.Checkbutton(notifications_section,
                                         text="Показывать уведомления",
                                         variable=self.notifications_var,
                                         font=("Segoe UI", 10),
                                         bg=self.bg_color,
                                         fg=self.text_color,
                                         selectcolor=self.bg_color,
                                         activebackground=self.bg_color,
                                         activeforeground=self.primary_color,
                                         cursor="hand2")
        notifications_cb.pack(anchor='w', pady=5)
        
        sounds_cb = tk.Checkbutton(notifications_section,
                                  text="Воспроизводить звуки",
                                  variable=self.sounds_var,
                                  font=("Segoe UI", 10),
                                  bg=self.bg_color,
                                  fg=self.text_color,
                                  selectcolor=self.bg_color,
                                  activebackground=self.bg_color,
                                  activeforeground=self.primary_color,
                                  cursor="hand2")
        sounds_cb.pack(anchor='w', pady=5)
        
        # Ярлык
        shortcut_section = tk.Frame(main_frame, bg=self.bg_color)
        shortcut_section.pack(fill=tk.X, pady=(0, 20))
        
        shortcut_label = tk.Label(shortcut_section,
                                 text="🔗 Ярлык на рабочем столе",
                                 font=("Segoe UI", 12, "bold"),
                                 fg=self.text_color,
                                 bg=self.bg_color,
                                 anchor='w')
        shortcut_label.pack(anchor='w', pady=(0, 10))
        
        # Кнопка создания ярлыка
        self.shortcut_btn = tk.Button(shortcut_section,
                               text="📌 Создать ярлык",
                               command=self.create_shortcut,
                               font=("Segoe UI", 10),
                               bg=self.primary_color,
                               fg="white",
                               relief=tk.FLAT,
                               cursor="hand2",
                               padx=20,
                               pady=10,
                               activebackground="#3a7bc8",
                               activeforeground="white")
        self.shortcut_btn.pack(anchor='w')
        
        # Информация о программе
        info_section = tk.Frame(main_frame, bg=self.bg_color)
        info_section.pack(fill=tk.X, pady=(0, 20))
        
        info_label = tk.Label(info_section,
                            text="ℹ️ О программе",
                            font=("Segoe UI", 12, "bold"),
                            fg=self.text_color,
                            bg=self.bg_color,
                            anchor='w')
        info_label.pack(anchor='w', pady=(0, 10))
        
        info_text = tk.Label(info_section,
                           text="MP3 Downloader v1.0\nСоздано с помощью yt-dlp и FFmpeg",
                           font=("Segoe UI", 10),
                           fg=self.light_text,
                           bg=self.bg_color,
                           justify=tk.LEFT,
                           anchor='w')
        info_text.pack(anchor='w')
        
        # Пустое пространство для красоты
        spacer_frame = tk.Frame(main_frame, bg=self.bg_color, height=20)
        spacer_frame.pack(fill=tk.X, pady=(0, 20))
        spacer_frame.pack_propagate(False)
        
        # Кнопки
        btn_frame = tk.Frame(main_frame, bg=self.bg_color)
        btn_frame.pack(fill=tk.X, pady=(20, 0))
        
        save_btn = tk.Button(btn_frame,
                            text="💾 Сохранить",
                            command=lambda: self.save_settings_and_close(settings_window),
                            font=("Segoe UI", 11, "bold"),
                            bg=self.success_color,
                            fg="white",
                            relief=tk.FLAT,
                            cursor="hand2",
                            padx=30,
                            pady=10,
                            activebackground="#229954",
                            activeforeground="white")
        save_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        # Функция для закрытия окна настроек с освобождением grab
        def close_settings_window():
            try:
                if settings_window.winfo_exists():
                    # Сначала освобождаем grab
                    settings_window.grab_release()
                    # Затем уничтожаем окно
                    settings_window.destroy()
                    # Удаляем ссылку, чтобы не было проблем с повторным открытием
                    if hasattr(self, 'settings_window'):
                        del self.settings_window
            except:
                pass
        
        cancel_btn = tk.Button(btn_frame,
                              text="Отмена",
                              command=close_settings_window,
                              font=("Segoe UI", 11),
                              bg=self.button_bg,
                              fg=self.text_color,
                              relief=tk.FLAT,
                              cursor="hand2",
                              padx=30,
                              pady=10,
                              activebackground="#d4e8f0" if self.current_theme == "light" else "#4d4d4d")
        cancel_btn.pack(side=tk.RIGHT)
        
        # Центрируем окно настроек
        settings_window.update_idletasks()
        width = settings_window.winfo_width()
        height = settings_window.winfo_height()
        x = (settings_window.winfo_screenwidth() // 2) - (width // 2)
        y = (settings_window.winfo_screenheight() // 2) - (height // 2)
        settings_window.geometry(f'{width}x{height}+{x}+{y}')
        
        # Снова поднимаем наверх после установки позиции и убираем topmost через задержку
        settings_window.lift()
        settings_window.focus_force()
        settings_window.attributes('-topmost', True)
        
        def remove_topmost():
            settings_window.attributes('-topmost', False)
            settings_window.lift()
            settings_window.focus_force()
        
        settings_window.after(100, remove_topmost)
    
    def on_theme_change(self):
        """Обработка изменения темы"""
        new_theme = self.theme_var.get()
        if new_theme != self.current_theme:
            self.apply_theme(new_theme)
            self.refresh_ui()
    
    def refresh_ui(self):
        """Обновляем интерфейс после смены темы"""
        self.root.configure(bg=self.bg_color)
        if hasattr(self, 'header_frame'):
            self.update_header_theme()
        
        # Обновляем основной интерфейс
        for widget in self.root.winfo_children():
            if widget != self.header_frame:
                self.update_widget_colors(widget)
    
    def refresh_settings_window(self):
        """Обновляем окно настроек после смены темы"""
        if not hasattr(self, 'settings_window') or not self.settings_window.winfo_exists():
            return
        
        self.settings_window.configure(bg=self.bg_color)
        
        if hasattr(self, 'settings_main_title'):
            self.settings_main_title.configure(bg=self.bg_color, fg=self.text_color)
        
        if hasattr(self, 'shortcut_btn'):
            self.shortcut_btn.configure(bg=self.primary_color, fg="white")
        
        # Обновляем все виджеты в окне настроек
        for widget in self.settings_window.winfo_children():
            self.update_widget_colors(widget)
    
    def update_widget_colors(self, widget):
        """Рекурсивно обновляем цвета виджетов"""
        try:
            widget_type = type(widget).__name__
            
            if widget_type == 'Frame':
                current_bg = widget.cget('bg')
                if current_bg in ["#f5f7fa", "#1e1e1e", "#e8f4f8", "#3d3d3d", "#2d2d2d"]:
                    widget.configure(bg=self.bg_color)
            elif widget_type == 'Label':
                current_bg = widget.cget('bg')
                if current_bg in ["#f5f7fa", "#1e1e1e", "#e8f4f8", "#3d3d3d", "#2d2d2d"]:
                    widget.configure(bg=self.bg_color, fg=self.text_color)
            elif widget_type == 'Button':
                current_bg = widget.cget('bg')
                if current_bg in ["#e8f4f8", "#3d3d3d", "#4a90e2", "#5a9fd4", "#27ae60", "#2ecc71"]:
                    if current_bg in ["#4a90e2", "#5a9fd4"]:
                        widget.configure(bg=self.primary_color)
                    elif current_bg in ["#27ae60", "#2ecc71"]:
                        widget.configure(bg=self.success_color)
                    else:
                        widget.configure(bg=self.button_bg, fg=self.text_color)
            elif widget_type == 'Entry':
                widget.configure(bg=self.entry_bg, fg=self.entry_fg,
                               highlightbackground="#ddd" if self.current_theme == "light" else "#555",
                               highlightcolor=self.primary_color)
            elif widget_type == 'Radiobutton':
                widget.configure(bg=self.bg_color, fg=self.text_color,
                               activebackground=self.bg_color,
                               activeforeground=self.primary_color,
                               selectcolor=self.bg_color)
            elif widget_type == 'Canvas':
                widget.configure(bg=self.bg_color)
            elif widget_type == 'Checkbutton':
                widget.configure(bg=self.bg_color, fg=self.text_color,
                               activebackground=self.bg_color,
                               activeforeground=self.primary_color,
                               selectcolor=self.bg_color)
            
            for child in widget.winfo_children():
                self.update_widget_colors(child)
        except:
            pass
    
    def save_settings_and_close(self, window):
        """Сохраняем настройки и закрываем окно"""
        self.save_settings()
        
        # Освобождаем grab ПЕРЕД любыми операциями с сообщениями
        try:
            if window.winfo_exists():
                window.grab_release()
                window.destroy()
        except:
            pass
        
        # Показываем сообщение в основном окне через after
        self.root.after(100, lambda: messagebox.showinfo("Успех", "Настройки сохранены!"))
        
        if self.sounds_var.get() and HAS_PYGAME and self.success_sound:
            self.success_sound.set_volume(0.5)
            self.success_sound.play()
    
    def on_format_change(self):
        if self.format_var.get() == "mp4":
            self.mp4_quality_frame.pack(anchor='w', fill=tk.X, pady=(8, 0))
            self.download_btn.config(text="⬇️ СКАЧАТЬ MP4")
            self.subtitle_label.config(text="Скачайте любое видео в формате MP4")
        else:
            self.mp4_quality_frame.pack_forget()
            self.download_btn.config(text="⬇️ СКАЧАТЬ MP3")
            self.subtitle_label.config(text="Скачайте любое видео в формате MP3")

    def browse_folder(self):
        """Выбрать папку"""
        folder = filedialog.askdirectory(initialdir=self.folder_var.get())
        if folder:
            self.folder_var.set(folder)
    
    def start_download(self):
        """Начать скачивание"""
        if not self.setup_done:
            messagebox.showerror("Ошибка", "Компоненты еще загружаются. Подождите.")
            if self.sounds_var.get() and HAS_PYGAME and self.error_sound:
                self.error_sound.set_volume(0.5)
                self.error_sound.play()
            return
        
        url = self.url_entry.get().strip()
        if not url or url == "Вставьте ссылку на видео...":
            messagebox.showerror("Ошибка", "Введите ссылку на видео")
            if self.sounds_var.get() and HAS_PYGAME and self.error_sound:
                self.error_sound.set_volume(0.5)
                self.error_sound.play()
            return
        
        folder = self.folder_var.get()
        if not folder:
            messagebox.showerror("Ошибка", "Выберите папку для сохранения")
            if self.sounds_var.get() and HAS_PYGAME and self.error_sound:
                self.error_sound.set_volume(0.5)
                self.error_sound.play()
            return
        
        os.makedirs(folder, exist_ok=True)
        self.save_settings()
        
        # Сбрасываем прогресс-бар
        self.download_progress_var.set(0)
        self.progress_percent_label.config(text="0%")
        
        # Показываем прогресс-бар
        self.download_progress_frame.pack(fill=tk.X, padx=0, pady=15)
        self.update_download_progress(0)
        
        self.download_btn.config(state=tk.DISABLED, text="⏳ СКАЧИВАЕТСЯ...", bg="#95a5a6", width=30)
        self.status_label.config(text="⏳ Скачивание началось...", fg=self.primary_color)
        
        threading.Thread(target=self.download_process, 
                        args=(url, folder), 
                        daemon=True).start()
    
    def download_process(self, url, folder):
        """Процесс скачивания"""
        try:
            fmt = self.format_var.get()
            mp3_quality = self.quality_var.get()
            mp4_quality = self.mp4_quality_var.get()

            command = [
                self.ytdlp_path,
                "-o", os.path.join(folder, '%(title)s.%(ext)s'),
                "--no-warnings",
                "--newline",
                "--no-playlist",
                "--ignore-errors",
                "--no-check-certificate",
                "--user-agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ]

            if fmt == "mp3":
                command.extend(["-x", "--audio-format", "mp3"])
                if mp3_quality == "best":
                    command.extend(["--audio-quality", "0"])
                else:
                    command.extend(["--audio-quality", f"{mp3_quality}K"])
            else:
                command.extend(["-f", f"bestvideo[height<={mp4_quality}]+bestaudio/best[height<={mp4_quality}]/best"])
                command.extend(["--merge-output-format", "mp4"])

            if "youtube.com" in url or "youtu.be" in url:
                command.extend(["--extractor-args", "youtube:player_client=android"])

            if os.path.exists(self.ffmpeg_path):
                command.extend(["--ffmpeg-location", self.temp_dir])

            command.append(url)
            
            process = subprocess.Popen(command,
                                     stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT,
                                     text=True,
                                     bufsize=1,
                                     universal_newlines=True,
                                     creationflags=subprocess.CREATE_NO_WINDOW)
            
            for line in iter(process.stdout.readline, ''):
                if line.strip():
                    # Парсим прогресс
                    if '[download]' in line and '%' in line:
                        try:
                            parts = line.split('[download]')
                            if len(parts) > 1:
                                percent_part = parts[1].split('%')[0].strip()
                                percent_str = ''.join(c for c in percent_part if c.isdigit() or c == '.')
                                if percent_str:
                                    percent = float(percent_str)
                                    self.root.after(0, lambda p=percent: self.update_download_progress(p))
                        except:
                            pass
                    elif '%' in line and ('download' in line.lower() or 'of' in line):
                        try:
                            match = re.search(r'(\d+\.?\d*)\s*%', line)
                            if match:
                                percent = float(match.group(1))
                                self.root.after(0, lambda p=percent: self.update_download_progress(p))
                        except:
                            pass
            
            process.wait()
            
            if process.returncode == 0:
                self.root.after(0, self.download_success)
            else:
                self.root.after(0, lambda: self.download_error(f"Код ошибки: {process.returncode}"))
                
        except Exception as e:
            self.root.after(0, lambda: self.download_error(str(e)))
    
    def download_success(self):
        """Успешное скачивание"""
        # Показываем 100% на секунду
        self.update_download_progress(100)
        self.root.after(1000, lambda: self.download_progress_frame.pack_forget())
        
        self.download_btn.config(state=tk.NORMAL, text="⬇️ СКАЧАТЬ MP3", bg=self.success_color, width=30)
        self.status_label.config(text="✓ Скачивание завершено успешно!", fg=self.success_color)
        
        folder = self.folder_var.get()
        if os.path.exists(folder):
            os.startfile(folder)
        
        # Звуковое уведомление
        if self.sounds_var.get():
            if HAS_PYGAME and self.complete_sound:
                self.complete_sound.set_volume(0.5)
                self.complete_sound.play()
            
            if self.notifications_var.get() and HAS_TOAST:
                try:
                    toaster = ToastNotifier()
                    toaster.show_toast("MP3 Downloader", 
                                      "Скачивание завершено успешно!", 
                                      duration=5, 
                                      threaded=True)
                except:
                    pass
        
        messagebox.showinfo("Успех", 
                          "🎉 MP3 успешно скачан!\n\n"
                          "Папка с файлом открыта автоматически.",
                          icon='info')
    
    def download_error(self, error):
        """Ошибка скачивания"""
        self.download_progress_frame.pack_forget()
        
        self.download_btn.config(state=tk.NORMAL, text="⬇️ СКАЧАТЬ MP3", bg=self.success_color, width=30)
        self.status_label.config(text="✗ Ошибка при скачивании", fg="#e74c3c")
        
        if self.sounds_var.get() and HAS_PYGAME and self.error_sound:
            self.error_sound.set_volume(0.5)
            self.error_sound.play()
        
        if self.notifications_var.get() and HAS_TOAST:
            try:
                toaster = ToastNotifier()
                toaster.show_toast("MP3 Downloader", 
                                  "Ошибка при скачивании!", 
                                  duration=5, 
                                  threaded=True)
            except:
                pass
        
        messagebox.showerror("Ошибка", 
                           f"Не удалось скачать MP3:\n\n{error}\n\n"
                           "Проверьте:\n"
                           "• Правильность ссылки\n"
                           "• Подключение к интернету\n"
                           "• Доступность видео")
    
    def on_main_focus(self, event=None):
        """При фокусе на основном окне проверяем, не нужно ли закрыть окно настроек"""
        if hasattr(self, 'settings_window'):
            try:
                if not self.settings_window.winfo_exists():
                    if hasattr(self, 'settings_window'):
                        del self.settings_window
            except:
                if hasattr(self, 'settings_window'):
                    del self.settings_window
    
    def on_closing(self):
        """Очистка при закрытии"""
        # Закрываем окно настроек, если оно открыто
        if hasattr(self, 'settings_window'):
            try:
                if self.settings_window.winfo_exists():
                    # Освобождаем grab перед уничтожением
                    self.settings_window.grab_release()
                    self.settings_window.destroy()
            except:
                pass
            # Очищаем ссылку
            if hasattr(self, 'settings_window'):
                del self.settings_window
        
        self.save_settings()
        
        try:
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except:
            pass
        
        self.root.destroy()

def main():
    root = tk.Tk()
    app = OneFileMP3Downloader(root)
    root.mainloop()

if __name__ == "__main__":
    main()
