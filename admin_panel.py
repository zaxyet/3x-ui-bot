import streamlit as st
import sqlite3
import os
import signal
import psutil
import pandas as pd
import subprocess
import time
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
DB_PATH = os.path.join(BASE_DIR, "users.db")
DB_PATH_SRC = os.path.join(SRC_DIR, "users.db")
LOG_PATH = os.path.join(BASE_DIR, "bot_error.log")

st.set_page_config(page_title="RedWeb Admin Panel", layout="wide")

def get_bot_status():
    for proc in psutil.process_iter(['pid', 'cmdline']):
        try:
            cmd = proc.info.get('cmdline')
            if cmd and any('src/app.py' in s for s in cmd):
                return proc.info['pid']
        except: continue
    return None

# --- SIDEBAR ---
with st.sidebar:
    st.title("🛡️ RedWeb Control")
    menu = st.radio("Навигация:", ["📊 Мониторинг", "👥 Пользователи", "📝 Редактор кода", "📋 Логи бота"])
    
    st.divider()
    bot_pid = get_bot_status()
    if bot_pid:
        st.success(f"Бот Онлайн (PID: {bot_pid})")
        if st.button("⏹ Остановить бота", use_container_width=True):
            os.kill(bot_pid, signal.SIGTERM)
            time.sleep(1)
            st.rerun()
    else:
        st.error("Бот Оффлайн")
        if st.button("▶️ Запустить бота", use_container_width=True):
            subprocess.Popen(["python3", os.path.join(SRC_DIR, "app.py")], 
                             stdout=open(LOG_PATH, "a"), stderr=open(LOG_PATH, "a"), start_new_session=True)
            time.sleep(2)
            st.rerun()

    st.divider()
    st.write("⚠️ **Опасная зона**")
    # 👇 ВОТ ТА САМАЯ КНОПКА (ОНДА ТЕПЕРЬ КРАСНАЯ) 👇
    if st.button("🗑 УДАЛИТЬ БАЗУ ДАННЫХ", type="primary", use_container_width=True):
        deleted = False
        for path in [DB_PATH, DB_PATH_SRC]:
            if os.path.exists(path):
                try:
                    os.remove(path)
                    deleted = True
                except Exception as e:
                    st.error(f"Ошибка удаления: {e}")
        if deleted:
            st.success("✅ База данных удалена! Теперь перезапустите бота.")
        else:
            st.info("База данных и так пуста.")

# --- МЕНЮ: ПОЛЬЗОВАТЕЛИ ---
if menu == "👥 Пользователи":
    st.header("👥 База данных пользователей")
    
    # Проверяем оба возможных пути к базе
    db_found = None
    if os.path.exists(DB_PATH): db_found = DB_PATH
    elif os.path.exists(DB_PATH_SRC): db_found = DB_PATH_SRC

    if db_found:
        conn = sqlite3.connect(db_found)
        conn.row_factory = sqlite3.Row
        try:
            users = conn.execute("SELECT * FROM users").fetchall()
            if users:
                user_data = [{
                    "ID": u["telegram_id"],
                    "Имя": u["full_name"],
                    "Подписка до": str(u["subscription_end"])[:16],
                    "Тест": "Да" if u["trial_used"] else "Нет"
                } for u in users]
                st.dataframe(pd.DataFrame(user_data), use_container_width=True, hide_index=True)
            else:
                st.info("В базе пока нет пользователей (она пустая).")
        finally:
            conn.close()
    else:
        st.warning("База данных users.db не найдена (бот ее еще не создал или она удалена).")

# --- МЕНЮ: РЕДАКТОР ---
elif menu == "📝 Редактор кода":
    st.header("📝 Редактор файлов")
    try:
        files = [f for f in os.listdir(SRC_DIR) if f.endswith('.py')]
        target = st.selectbox("Файл:", files)
        path = os.path.join(SRC_DIR, target)
        with open(path, "r", encoding="utf-8") as f: content = f.read()
        new_content = st.text_area("Код:", content, height=600)
        if st.button("💾 Сохранить"):
            with open(path, "w", encoding="utf-8") as f: f.write(new_content)
            st.success("Файл обновлен! Не забудьте перезапустить бота.")
    except Exception as e:
        st.error(f"Ошибка: {e}")

# --- МЕНЮ: ЛОГИ ---
elif menu == "📋 Логи бота":
    st.header("📋 Журнал событий")
    if os.path.exists(LOG_PATH):
        with open(LOG_PATH, "r") as f:
            st.code(f.read()[-5000:], language="text")
    else:
        st.info("Лог-файл пуст или не создан.")

elif menu == "📊 Мониторинг":
    st.header("📊 Мониторинг")
    st.info("Мониторинг сервера доступен в панели 3x-ui.")