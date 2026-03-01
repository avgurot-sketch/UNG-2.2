#!/usr/bin/env python3
"""
Скрипт сборки исполняемого файла для UNG.
Использование: python build.py
"""
import os
import sys
import subprocess

def check_requirements():
    """Проверить установленные зависимости."""
    print("Проверка зависимостей...")
    
    try:
        import PyQt5
        print("✓ PyQt5 установлен")
    except ImportError:
        print("✗ PyQt5 не установлен! Установите: pip install PyQt5")
        return False
    
    try:
        import numpy
        print("✓ NumPy установлен")
    except ImportError:
        print("✗ NumPy не установлен! Установите: pip install numpy")
        return False
    
    try:
        import PyInstaller
        print("✓ PyInstaller установлен")
    except ImportError:
        print("✗ PyInstaller не установлен! Установите: pip install pyinstaller")
        return False
    
    return True


def build_exe():
    """Собрать исполняемый файл."""
    print("\n" + "="*50)
    print("Сборка UNG...")
    print("="*50 + "\n")
    
    # Команда PyInstaller
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=UNG",
        "--windowed",           # Без консоли
        "--onefile",            # Один файл
        "--icon=icon.ico",     # Иконка (если есть)
        "--add-data=core;core",  # Данные: папка core
        "--hidden-import=PyQt5",
        "--hidden-import=PyQt5.QtCore",
        "--hidden-import=PyQt5.QtGui",
        "--hidden-import=PyQt5.QtWidgets",
        "--hidden-import=numpy",
        "--collect-all=PyQt5",
        "main.py"
    ]
    
    # Если нет иконки, убираем этот параметр
    if not os.path.exists("icon.ico"):
        cmd.remove("--icon=icon.ico")
        print("Примечание: icon.ico не найден, будет использована стандартная иконка")
    
    # Запускаем сборку
    print("Запуск PyInstaller...\n")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("\n" + "="*50)
        print("✓ Сборка завершена успешно!")
        print("="*50)
        print("\nИсполняемый файл находится в папке:")
        print("  dist/UNG.exe")
        print("\nДля распространения скопируйте файл вместе с папкой core (если не onefile)")
    else:
        print("\n✗ Ошибка сборки:")
        print(result.stderr)
    
    return result.returncode == 0


def build_folder():
    """Собрать в папку (не один файл)."""
    print("\nСборка в папку (portable версия)...\n")
    
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=UNG",
        "--windowed",
        "--onedir",           # Папка вместо одного файла
        "--add-data=core;core",
        "--hidden-import=PyQt5",
        "--hidden-import=PyQt5.QtCore",
        "--hidden-import=PyQt5.QtGui",
        "--hidden-import=PyQt5.QtWidgets",
        "--hidden-import=numpy",
        "--collect-all=PyQt5",
        "main.py"
    ]
    
    if not os.path.exists("icon.ico"):
        cmd.remove("--icon=icon.ico")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("\n" + "="*50)
        print("✓ Сборка завершена!")
        print("="*50)
        print("\nПапка с приложением:")
        print("  dist/UNG/")
        print("\nЭту папку можно архивировать и распространять как portable версию")
    else:
        print("\n✗ Ошибка:", result.stderr)
    
    return result.returncode == 0


def main():
    print("="*50)
    print(" UNG Build Script")
    print("="*50)
    
    # Проверка зависимостей
    if not check_requirements():
        print("\nУстановите зависимости и повторите.")
        return 1
    
    print("\nВыберите тип сборки:")
    print("  1) Один exe файл (рекомендуется)")
    print("  2) Папка с файлами (portable)")
    
    choice = input("\nВаш выбор (1/2): ").strip()
    
    if choice == "1":
        success = build_exe()
    elif choice == "2":
        success = build_folder()
    else:
        print("Неверный выбор")
        return 1
    
    return 0 if success else 1


if __name__ == "__main__":
    exit(main())
