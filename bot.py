import logging
import sqlite3
import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
    CallbackQueryHandler,
    ConversationHandler,
)

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- Configuration ---
BOT_TOKEN = "8208219306:AAGrcgoJyevVDiLaK2nH1Atnr3SArZ3V_GQ"  # <-- Replace with your bot token
ADMIN_IDS = [5181327981, 9279881884]  # <-- Replace with your Telegram user ID(s)

# States for ConversationHandler
(
    ADD_NOTE_TITLE, ADD_NOTE_FILE,
    ADD_FACULTY_NAME, ADD_FACULTY_DEPT, ADD_FACULTY_COLLEGE,
    ADD_EVENT_TITLE, ADD_EVENT_DATE, ADD_EVENT_DESCRIPTION,
    ADD_ALERT_TEXT, BROADCAST_ALERT,
    ADD_TIMETABLE_SECTION, ADD_TIMETABLE_FILE,
    # --- NEW STATES FOR PERSONAL HUB ---
    ADD_TODO_TASK,
    ADD_ASSIGNMENT_TITLE, ADD_ASSIGNMENT_DEADLINE,
    SET_MONTHLY_TARGET,
) = range(16)


# --- Database Setup ---
def init_db():
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    # Existing tables
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            file_id TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS faculty (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            department TEXT,
            college TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            date TEXT,
            description TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS timetables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            section TEXT NOT NULL UNIQUE,
            file_id TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            is_admin INTEGER NOT NULL DEFAULT 0
        )
    """)
    # --- NEW TABLES FOR PERSONAL HUB ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            task TEXT NOT NULL,
            is_completed INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            deadline TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS monthly_targets (
            user_id INTEGER NOT NULL,
            month_year TEXT NOT NULL,
            target_text TEXT NOT NULL,
            PRIMARY KEY (user_id, month_year),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    conn.commit()
    conn.close()


def save_user(user_id):
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (user_id,))
    conn.commit()
    conn.close()


def get_all_user_ids():
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users")
    users = cursor.fetchall()
    conn.close()
    return [user[0] for user in users]


# --- General Bot Handlers ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a welcome message and the main menu keyboard."""
    save_user(update.effective_user.id)
    welcome_message = (
        "📢 **Welcome to KIIT Newz – Your Campus Companion!**\n\n"
        "Stay updated and connected with everything happening at KIIT University."
    )
    keyboard = [
        [InlineKeyboardButton("📝 Notes & PYQs", callback_data="notes_pyqs_menu")],
        [InlineKeyboardButton("🏫 Faculty & Department Info", callback_data="faculty_menu")],
        [InlineKeyboardButton("📚 YouTube Playlists & Study Materials", callback_data="study_materials")],
        [InlineKeyboardButton("🎯 Special Alerts", callback_data="special_alerts_menu")],
        [InlineKeyboardButton("📅 Events & Schedules", callback_data="events_schedule_menu")],
        [InlineKeyboardButton("🗓️ Timetables", callback_data="timetables_menu")],
        [InlineKeyboardButton("👤 My Personal Hub", callback_data="personal_hub_menu")],
    ]
    if update.effective_user.id in ADMIN_IDS:
        keyboard.append([InlineKeyboardButton("👑 Admin Panel", callback_data="admin_panel")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(welcome_message, reply_markup=reply_markup, parse_mode="Markdown")


async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends the main menu, used as a callback to go back."""
    query = update.callback_query
    user_id = query.from_user.id
    keyboard = [
        [InlineKeyboardButton("📝 Notes & PYQs", callback_data="notes_pyqs_menu")],
        [InlineKeyboardButton("🏫 Faculty & Department Info", callback_data="faculty_menu")],
        [InlineKeyboardButton("📚 YouTube Playlists & Study Materials", callback_data="study_materials")],
        [InlineKeyboardButton("🎯 Special Alerts", callback_data="special_alerts_menu")],
        [InlineKeyboardButton("📅 Events & Schedules", callback_data="events_schedule_menu")],
        [InlineKeyboardButton("🗓️ Timetables", callback_data="timetables_menu")],
        [InlineKeyboardButton("👤 My Personal Hub", callback_data="personal_hub_menu")],
    ]
    if user_id in ADMIN_IDS:
        keyboard.append([InlineKeyboardButton("👑 Admin Panel", callback_data="admin_panel")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.answer()
    await query.edit_message_text(text="Welcome back to the main menu!", reply_markup=reply_markup)


# --- Personal Hub Section ---
async def personal_hub_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    text = "👤 **My Personal Hub**\n\nManage your tasks, assignments, and goals here."
    keyboard = [
        [InlineKeyboardButton("✅ To-Do List", callback_data="todo_menu")],
        [InlineKeyboardButton("🎓 Assignments", callback_data="assignments_menu")],
        [InlineKeyboardButton("🎯 Monthly Target", callback_data="monthly_target_menu")],
        [InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


# --- To-Do List Handlers ---
async def todo_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Displays the user's to-do list. Can be called by a button or after a conversation."""
    user_id = update.callback_query.from_user.id if update.callback_query else update.effective_user.id
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, task, is_completed FROM todos WHERE user_id = ? ORDER BY id", (user_id,))
    user_todos = cursor.fetchall()
    conn.close()
    text = "✅ **Your To-Do List**\n\n_Tap a task to mark it as complete._\n\n"
    keyboard_layout = []
    if user_todos:
        for todo_id, task, is_completed in user_todos:
            status_icon = "✅" if is_completed else "⬜️"
            keyboard_layout.append([InlineKeyboardButton(f"{status_icon} {task}", callback_data=f"toggle_todo_{todo_id}")])
    else:
        text += "_Your to-do list is empty. Add a task to get started!_"
    keyboard_layout.append([InlineKeyboardButton("➕ Add Task", callback_data="add_todo_entry")])
    keyboard_layout.append([InlineKeyboardButton("🗑️ Delete Completed Tasks", callback_data="delete_completed_todos")])
    keyboard_layout.append([InlineKeyboardButton("🔙 Back to Personal Hub", callback_data="personal_hub_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard_layout)
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await context.bot.send_message(chat_id=user_id, text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def toggle_todo_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    todo_id = query.data.split("_")[2]
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE todos SET is_completed = 1 - is_completed WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()
    await todo_menu(update, context)


async def delete_completed_todos(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    user_id = query.from_user.id
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM todos WHERE user_id = ? AND is_completed = 1", (user_id,))
    conn.commit()
    conn.close()
    await query.answer("Completed tasks have been deleted.")
    await todo_menu(update, context)


async def add_todo_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Please reply with the new task you want to add.")
    return ADD_TODO_TASK


async def add_todo_task(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.effective_user.id
    task_text = update.message.text
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO todos (user_id, task) VALUES (?, ?)", (user_id, task_text))
    conn.commit()
    conn.close()
    await update.message.reply_text(f"✅ Task '{task_text}' added!")
    await todo_menu(update, context)
    return ConversationHandler.END


# --- Assignment Handlers ---
async def assignments_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.callback_query.from_user.id if update.callback_query else update.effective_user.id
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, deadline FROM assignments WHERE user_id = ? ORDER BY deadline ASC", (user_id,))
    user_assignments = cursor.fetchall()
    conn.close()
    text = "🎓 **Your Assignments**\n\n"
    keyboard_layout = []
    if user_assignments:
        for ass_id, title, deadline in user_assignments:
            text += f"▪️ **{title}**\n   _Deadline: {deadline}_\n"
            keyboard_layout.append([InlineKeyboardButton(f"🗑️ Delete '{title}'", callback_data=f"delete_assignment_{ass_id}")])
    else:
        text += "_You have no pending assignments tracked._"
    keyboard_layout.append([InlineKeyboardButton("➕ Add Assignment", callback_data="add_assignment_entry")])
    keyboard_layout.append([InlineKeyboardButton("🔙 Back to Personal Hub", callback_data="personal_hub_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard_layout)
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await context.bot.send_message(chat_id=user_id, text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def delete_assignment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    ass_id = query.data.split("_")[2]
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM assignments WHERE id = ?", (ass_id,))
    conn.commit()
    conn.close()
    await query.answer("Assignment deleted.")
    await assignments_menu(update, context)


async def add_assignment_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Please reply with the title for the new assignment.")
    return ADD_ASSIGNMENT_TITLE


async def add_assignment_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['assignment_title'] = update.message.text
    await update.message.reply_text("Great! Now, what's the deadline? (e.g., 'Aug 15, 2025 11:59 PM')")
    return ADD_ASSIGNMENT_DEADLINE


async def add_assignment_deadline(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.effective_user.id
    title = context.user_data['assignment_title']
    deadline = update.message.text
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO assignments (user_id, title, deadline) VALUES (?, ?, ?)", (user_id, title, deadline))
    conn.commit()
    conn.close()
    await update.message.reply_text(f"✅ Assignment '{title}' has been added.")
    await assignments_menu(update, context)
    return ConversationHandler.END


# --- Monthly Target Handlers ---
async def monthly_target_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.callback_query.from_user.id if update.callback_query else update.effective_user.id
    current_month_year = datetime.datetime.now().strftime("%Y-%m")
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT target_text FROM monthly_targets WHERE user_id = ? AND month_year = ?", (user_id, current_month_year))
    target = cursor.fetchone()
    conn.close()
    month_name = datetime.datetime.now().strftime("%B %Y")
    text = f"🎯 **Your Target for {month_name}**\n\n"
    keyboard_layout = []
    if target:
        text += f"_{target[0]}_"
        keyboard_layout.append([InlineKeyboardButton("✏️ Edit Target", callback_data="set_monthly_target_entry")])
    else:
        text += "_You haven't set a target for this month yet._"
        keyboard_layout.append([InlineKeyboardButton("🎯 Set Target", callback_data="set_monthly_target_entry")])
    keyboard_layout.append([InlineKeyboardButton("🔙 Back to Personal Hub", callback_data="personal_hub_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard_layout)
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    else:
        await context.bot.send_message(chat_id=user_id, text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def set_monthly_target_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Please reply with your main target for this month.")
    return SET_MONTHLY_TARGET


async def set_monthly_target(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.effective_user.id
    target_text = update.message.text
    current_month_year = datetime.datetime.now().strftime("%Y-%m")
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO monthly_targets (user_id, month_year, target_text) VALUES (?, ?, ?)",
                   (user_id, current_month_year, target_text))
    conn.commit()
    conn.close()
    await update.message.reply_text("✅ Your monthly target has been set!")
    await monthly_target_menu(update, context)
    return ConversationHandler.END


# --- Existing User-Facing Handlers ---
async def handle_notes_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Displays the notes menu, using note IDs in callbacks to prevent errors."""
    query = update.callback_query
    await query.answer()
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM notes")
    notes = cursor.fetchall()
    conn.close()
    text = "📝 **Available Notes & PYQs:**\n\n"
    if notes:
        for _, title in notes:
            text += f"- {title}\n"
    else:
        text += "No notes or PYQs are available yet."
    keyboard = [[InlineKeyboardButton(title, callback_data=f"download_{note_id}")] for note_id, title in notes]
    keyboard.append([InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def download_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Downloads a note by its ID."""
    query = update.callback_query
    await query.answer()
    note_id = query.data.split("_", 1)[1]
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT file_id, title FROM notes WHERE id=?", (note_id,))
    note_data = cursor.fetchone()
    conn.close()
    if note_data:
        file_id, note_title = note_data
        try:
            await context.bot.send_document(chat_id=query.from_user.id, document=file_id, caption=f"Here is your note: {note_title}")
        except Exception as e:
            logger.error(f"Failed to send file: {e}")
            await query.message.reply_text("Sorry, I couldn't send that file. It might have been deleted from Telegram's servers.")
    else:
        await query.message.reply_text("Sorry, that file was not found in the database.")


async def handle_faculty_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT college FROM faculty")
    colleges = cursor.fetchall()
    conn.close()
    text = "🏫 **Faculty & Department Info:**\n\n_Choose a college to view details._"
    keyboard = [[InlineKeyboardButton(college[0], callback_data=f"faculty_college_{college[0]}")] for college in colleges]
    keyboard.append([InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def show_college_faculty(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    college_name = query.data.split("_", 2)[2]
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT name, department FROM faculty WHERE college=?", (college_name,))
    faculty = cursor.fetchall()
    conn.close()
    text = f"**Faculty of {college_name}**\n\n"
    if faculty:
        for name, department in faculty:
            text += f"**{name}** - _Department of {department}_\n"
    else:
        text += "No faculty information available for this college."
    keyboard = [[InlineKeyboardButton("🔙 Back to Faculty Menu", callback_data="faculty_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def handle_study_materials(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    text = "📚 **YouTube Playlists & Study Materials:**\n\n"
    text += "Here are curated playlists and links to study materials for your courses.\n\n"
    text += "[KIITNewzBot](https://drive.google.com/drive/folders/1-fvFoac0Aa_Z8nX2ydVqRV_tmJGRnmk6?usp=drive_link)\n"
    keyboard = [[InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown", disable_web_page_preview=True)


async def handle_special_alerts_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT text, timestamp FROM alerts ORDER BY timestamp DESC LIMIT 5")
    alerts = cursor.fetchall()
    conn.close()
    text = "🎯 **Special Alerts:**\n\n"
    if alerts:
        for alert_text, timestamp in alerts:
            text += f"**[{datetime.datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S').strftime('%d %b %Y')}]**\n{alert_text}\n\n"
    else:
        text += "No recent special alerts."
    keyboard = [[InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def handle_events_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT title, date, description FROM events")
    events = cursor.fetchall()
    conn.close()
    text = "📅 **Upcoming Events & Schedules:**\n\n"
    if events:
        for title, date, description in events:
            text += f"**{title}**\n- Date: {date}\n- Description: {description}\n\n"
    else:
        text += "No events or schedules are available at the moment."
    keyboard = [[InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def handle_timetables_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT section FROM timetables")
    sections = cursor.fetchall()
    conn.close()
    text = "🗓️ **Timetables:**\n\n_Select your section to view the timetable._"
    if not sections:
        text = "No timetables have been uploaded yet."
        keyboard = [[InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")]]
    else:
        keyboard = [[InlineKeyboardButton(section[0], callback_data=f"show_timetable_{section[0]}")] for section in sections]
        keyboard.append([InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def show_timetable(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    section = query.data.split("_", 2)[2]
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT file_id FROM timetables WHERE section=?", (section,))
    file_id = cursor.fetchone()
    conn.close()
    if file_id:
        try:
            await context.bot.send_document(chat_id=query.from_user.id, document=file_id[0], caption=f"Timetable for section {section}")
        except Exception as e:
            logger.error(f"Failed to send timetable: {e}")
            await query.message.reply_text("Sorry, I couldn't send that timetable.")
    else:
        await query.message.reply_text("Sorry, that timetable was not found.")


# --- Admin Panel Handlers ---
def is_admin(update: Update) -> bool:
    """Checks if the user is an admin."""
    user_id = update.callback_query.from_user.id if update.callback_query else update.effective_user.id
    return user_id in ADMIN_IDS


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Displays the admin panel."""
    query = update.callback_query
    await query.answer()
    if not is_admin(update):
        await query.edit_message_text("You are not authorized to view this panel.")
        return
    text = "👑 **Admin Panel**\n\n_Choose an action to manage bot content._"
    keyboard = [
        [InlineKeyboardButton("📝 Manage Notes & PYQs", callback_data="admin_notes_menu")],
        [InlineKeyboardButton("🏫 Manage Faculty", callback_data="admin_faculty_menu")],
        [InlineKeyboardButton("🎯 Broadcast Special Alerts", callback_data="admin_alerts_menu")],
        [InlineKeyboardButton("📅 Manage Events & Schedules", callback_data="admin_events_menu")],
        [InlineKeyboardButton("🗓️ Manage Timetables", callback_data="admin_timetables_menu")],
        [InlineKeyboardButton("🔙 Back to Main Menu", callback_data="main_menu")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


# --- Notes & PYQs Admin ---
async def admin_notes_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    text = "📝 **Manage Notes & PYQs**"
    keyboard = [[InlineKeyboardButton("➕ Add New Note", callback_data="add_note")],
                [InlineKeyboardButton("🗑️ Delete a Note", callback_data="delete_note_menu")],
                [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_panel")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def add_note_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return ConversationHandler.END
    await query.edit_message_text("Please reply with the title for the new note/PYQ.")
    return ADD_NOTE_TITLE


async def add_note_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['note_title'] = update.message.text
    await update.message.reply_text("Now, please upload the PDF/document file or a photo for the note.")
    return ADD_NOTE_FILE


async def add_note_file(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Saves a note file which can be a document or a photo."""
    file_id = None
    if update.message.document:
        file_id = update.message.document.file_id
    elif update.message.photo:
        file_id = update.message.photo[-1].file_id

    if file_id:
        note_title = context.user_data['note_title']
        conn = sqlite3.connect("kiit_data.db")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO notes (title, file_id) VALUES (?, ?)", (note_title, file_id))
        conn.commit()
        conn.close()
        await update.message.reply_text(f"✅ Note '{note_title}' has been successfully added!")
    else:
        await update.message.reply_text("That's not a document or photo. Please try again or use /cancel.")
        return ADD_NOTE_FILE

    return ConversationHandler.END


async def delete_note_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM notes")
    notes = cursor.fetchall()
    conn.close()
    text = "🗑️ **Select a note to delete:**" if notes else "No notes available to delete."
    keyboard = [[InlineKeyboardButton(title, callback_data=f"delnote_{note_id}")] for note_id, title in notes]
    keyboard.append([InlineKeyboardButton("🔙 Back to Notes Admin", callback_data="admin_notes_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def delete_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    note_id = query.data.split("_")[1]
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM notes WHERE id=?", (note_id,))
    conn.commit()
    conn.close()
    await query.edit_message_text("✅ Note has been deleted.")
    await admin_notes_menu(update, context)


# --- Faculty Admin ---
async def admin_faculty_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    text = "🏫 **Manage Faculty & Department Info**"
    keyboard = [[InlineKeyboardButton("➕ Add New Faculty", callback_data="add_faculty")],
                [InlineKeyboardButton("🗑️ Delete Faculty", callback_data="delete_faculty_menu")],
                [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_panel")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def add_faculty_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return ConversationHandler.END
    await query.edit_message_text("Please reply with the faculty's name.")
    return ADD_FACULTY_NAME


async def add_faculty_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['faculty_name'] = update.message.text
    await update.message.reply_text("Now, please provide their department (e.g., CSE, ECE, Law).")
    return ADD_FACULTY_DEPT


async def add_faculty_dept(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['faculty_dept'] = update.message.text
    await update.message.reply_text("Finally, please provide their college (e.g., Engineering, Law, Management).")
    return ADD_FACULTY_COLLEGE


async def add_faculty_college(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO faculty (name, department, college) VALUES (?, ?, ?)",
                   (context.user_data['faculty_name'], context.user_data['faculty_dept'], update.message.text))
    conn.commit()
    conn.close()
    await update.message.reply_text(f"✅ Faculty member '{context.user_data['faculty_name']}' has been added.")
    return ConversationHandler.END


async def delete_faculty_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM faculty")
    faculty = cursor.fetchall()
    conn.close()
    text = "🗑️ **Select a faculty to delete:**" if faculty else "No faculty members available to delete."
    keyboard = [[InlineKeyboardButton(name, callback_data=f"delfac_{fac_id}")] for fac_id, name in faculty]
    keyboard.append([InlineKeyboardButton("🔙 Back to Faculty Admin", callback_data="admin_faculty_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def delete_faculty(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    fac_id = query.data.split("_")[1]
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM faculty WHERE id=?", (fac_id,))
    conn.commit()
    conn.close()
    await query.edit_message_text("✅ Faculty member has been deleted.")
    await admin_faculty_menu(update, context)


# --- Special Alerts Admin ---
async def admin_alerts_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    text = "🎯 **Broadcast Special Alerts**"
    keyboard = [[InlineKeyboardButton("Create & Send New Alert", callback_data="add_alert")],
                [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_panel")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def add_alert_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return ConversationHandler.END
    await query.edit_message_text("Please type the message for the special alert you want to broadcast.")
    return ADD_ALERT_TEXT


async def broadcast_alert(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not is_admin(update): return ConversationHandler.END
    alert_text = update.message.text
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO alerts (text, timestamp) VALUES (?, ?)", (alert_text, timestamp))
    conn.commit()
    conn.close()
    all_users = get_all_user_ids()
    for user_id in all_users:
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=f"📢 **SPECIAL ALERT:**\n\n{alert_text}",
                parse_mode="Markdown"
            )
        except Exception as e:
            logger.error(f"Failed to send alert to user {user_id}: {e}")
    await update.message.reply_text(f"✅ Special alert has been broadcasted to {len(all_users)} users.")
    return ConversationHandler.END


# --- Events Admin ---
async def admin_events_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    text = "📅 **Manage Events & Schedules**"
    keyboard = [[InlineKeyboardButton("➕ Add New Event", callback_data="add_event")],
                [InlineKeyboardButton("🗑️ Delete an Event", callback_data="delete_event_menu")],
                [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_panel")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def add_event_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return ConversationHandler.END
    await query.edit_message_text("Please reply with the title of the new event.")
    return ADD_EVENT_TITLE


async def add_event_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['event_title'] = update.message.text
    await update.message.reply_text("Now, provide the date of the event (e.g., '25th Dec, 2025' or 'Every Monday').")
    return ADD_EVENT_DATE


async def add_event_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['event_date'] = update.message.text
    await update.message.reply_text("Finally, provide a brief description for the event.")
    return ADD_EVENT_DESCRIPTION


async def add_event_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO events (title, date, description) VALUES (?, ?, ?)",
                   (context.user_data['event_title'], context.user_data['event_date'], update.message.text))
    conn.commit()
    conn.close()
    await update.message.reply_text(f"✅ Event '{context.user_data['event_title']}' has been added.")
    return ConversationHandler.END


async def delete_event_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM events")
    events = cursor.fetchall()
    conn.close()
    text = "🗑️ **Select an event to delete:**" if events else "No events available to delete."
    keyboard = [[InlineKeyboardButton(title, callback_data=f"delevent_{event_id}")] for event_id, title in events]
    keyboard.append([InlineKeyboardButton("🔙 Back to Events Admin", callback_data="admin_events_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def delete_event(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    event_id = query.data.split("_")[1]
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM events WHERE id=?", (event_id,))
    conn.commit()
    conn.close()
    await query.edit_message_text("✅ Event has been deleted.")
    await admin_events_menu(update, context)


# --- Timetables Admin ---
async def admin_timetables_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    text = "🗓️ **Manage Timetables**"
    keyboard = [[InlineKeyboardButton("➕ Add New Timetable", callback_data="add_timetable")],
                [InlineKeyboardButton("🗑️ Delete a Timetable", callback_data="delete_timetable_menu")],
                [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_panel")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def add_timetable_entry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return ConversationHandler.END
    await query.edit_message_text("Please reply with the section name for the timetable (e.g., 'BTech CSE-A').")
    return ADD_TIMETABLE_SECTION


async def add_timetable_section(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['timetable_section'] = update.message.text
    await update.message.reply_text("Now, please upload the image or PDF file for the timetable.")
    return ADD_TIMETABLE_FILE


async def add_timetable_file(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    file_id = None
    if update.message.document:
        file_id = update.message.document.file_id
    elif update.message.photo:
        file_id = update.message.photo[-1].file_id
    if file_id:
        section = context.user_data['timetable_section']
        conn = sqlite3.connect("kiit_data.db")
        cursor = conn.cursor()
        cursor.execute("INSERT OR REPLACE INTO timetables (section, file_id) VALUES (?, ?)", (section, file_id))
        conn.commit()
        conn.close()
        await update.message.reply_text(f"✅ Timetable for section '{section}' has been successfully added/updated!")
    else:
        await update.message.reply_text("That's not a file or photo. Please try again or use /cancel.")
        return ADD_TIMETABLE_FILE
    return ConversationHandler.END


async def delete_timetable_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, section FROM timetables")
    timetables = cursor.fetchall()
    conn.close()
    text = "🗑️ **Select a timetable to delete:**" if timetables else "No timetables available to delete."
    keyboard = [[InlineKeyboardButton(section, callback_data=f"deltimetable_{tt_id}")] for tt_id, section in timetables]
    keyboard.append([InlineKeyboardButton("🔙 Back to Timetable Admin", callback_data="admin_timetables_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode="Markdown")


async def delete_timetable(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update): return
    tt_id = query.data.split("_")[1]
    conn = sqlite3.connect("kiit_data.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM timetables WHERE id=?", (tt_id,))
    conn.commit()
    conn.close()
    await query.edit_message_text("✅ Timetable has been deleted.")
    await admin_timetables_menu(update, context)


# --- Fallback and Help Handlers ---
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancels and ends the conversation."""
    await update.message.reply_text("Operation canceled.")
    return ConversationHandler.END


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Displays a help message."""
    await update.message.reply_text("Use the /start command to see the main menu.")


async def invalid_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles any message that isn't a recognized command or part of a conversation."""
    await update.message.reply_text("Please use the buttons or the /start command to navigate the bot.")


def main() -> None:
    """Sets up and runs the Telegram bot."""
    init_db()

    application = Application.builder().token(BOT_TOKEN).build()

    # --- Conversation Handlers ---
    add_note_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_note_entry, pattern="^add_note$")],
        states={
            ADD_NOTE_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_note_title)],
            ADD_NOTE_FILE: [MessageHandler((filters.Document.ALL | filters.PHOTO) & ~filters.COMMAND, add_note_file)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    add_faculty_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_faculty_entry, pattern="^add_faculty$")],
        states={
            ADD_FACULTY_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_faculty_name)],
            ADD_FACULTY_DEPT: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_faculty_dept)],
            ADD_FACULTY_COLLEGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_faculty_college)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    add_event_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_event_entry, pattern="^add_event$")],
        states={
            ADD_EVENT_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_event_title)],
            ADD_EVENT_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_event_date)],
            ADD_EVENT_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_event_description)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    add_alert_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_alert_entry, pattern="^add_alert$")],
        states={ADD_ALERT_TEXT: [MessageHandler(filters.TEXT & ~filters.COMMAND, broadcast_alert)]},
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    add_timetable_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_timetable_entry, pattern="^add_timetable$")],
        states={
            ADD_TIMETABLE_SECTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_timetable_section)],
            ADD_TIMETABLE_FILE: [MessageHandler(filters.Document.ALL | filters.PHOTO, add_timetable_file)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    add_todo_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_todo_entry, pattern="^add_todo_entry$")],
        states={ADD_TODO_TASK: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_todo_task)]},
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    add_assignment_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_assignment_entry, pattern="^add_assignment_entry$")],
        states={
            ADD_ASSIGNMENT_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_assignment_title)],
            ADD_ASSIGNMENT_DEADLINE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_assignment_deadline)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    set_monthly_target_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(set_monthly_target_entry, pattern="^set_monthly_target_entry$")],
        states={SET_MONTHLY_TARGET: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_monthly_target)]},
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    # Add all handlers
    application.add_handler(add_note_conv)
    application.add_handler(add_faculty_conv)
    application.add_handler(add_event_conv)
    application.add_handler(add_alert_conv)
    application.add_handler(add_timetable_conv)
    application.add_handler(add_todo_conv)
    application.add_handler(add_assignment_conv)
    application.add_handler(set_monthly_target_conv)
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    
    application.add_handler(CallbackQueryHandler(main_menu, pattern="^main_menu$"))
    application.add_handler(CallbackQueryHandler(admin_panel, pattern="^admin_panel$"))
    
    application.add_handler(CallbackQueryHandler(handle_notes_menu, pattern="^notes_pyqs_menu$"))
    application.add_handler(CallbackQueryHandler(download_note, pattern="^download_"))
    application.add_handler(CallbackQueryHandler(handle_faculty_menu, pattern="^faculty_menu$"))
    application.add_handler(CallbackQueryHandler(show_college_faculty, pattern="^faculty_college_"))
    application.add_handler(CallbackQueryHandler(handle_study_materials, pattern="^study_materials$"))
    application.add_handler(CallbackQueryHandler(handle_special_alerts_menu, pattern="^special_alerts_menu$"))
    application.add_handler(CallbackQueryHandler(handle_events_menu, pattern="^events_schedule_menu$"))
    application.add_handler(CallbackQueryHandler(handle_timetables_menu, pattern="^timetables_menu$"))
    application.add_handler(CallbackQueryHandler(show_timetable, pattern="^show_timetable_"))
    
    application.add_handler(CallbackQueryHandler(personal_hub_menu, pattern="^personal_hub_menu$"))
    application.add_handler(CallbackQueryHandler(todo_menu, pattern="^todo_menu$"))
    application.add_handler(CallbackQueryHandler(toggle_todo_status, pattern="^toggle_todo_"))
    application.add_handler(CallbackQueryHandler(delete_completed_todos, pattern="^delete_completed_todos$"))
    application.add_handler(CallbackQueryHandler(assignments_menu, pattern="^assignments_menu$"))
    application.add_handler(CallbackQueryHandler(delete_assignment, pattern="^delete_assignment_"))
    application.add_handler(CallbackQueryHandler(monthly_target_menu, pattern="^monthly_target_menu$"))
    
    application.add_handler(CallbackQueryHandler(admin_notes_menu, pattern="^admin_notes_menu$"))
    application.add_handler(CallbackQueryHandler(delete_note_menu, pattern="^delete_note_menu$"))
    application.add_handler(CallbackQueryHandler(delete_note, pattern="^delnote_"))
    application.add_handler(CallbackQueryHandler(admin_faculty_menu, pattern="^admin_faculty_menu$"))
    application.add_handler(CallbackQueryHandler(delete_faculty_menu, pattern="^delete_faculty_menu$"))
    application.add_handler(CallbackQueryHandler(delete_faculty, pattern="^delfac_"))
    application.add_handler(CallbackQueryHandler(admin_alerts_menu, pattern="^admin_alerts_menu$"))
    application.add_handler(CallbackQueryHandler(admin_events_menu, pattern="^admin_events_menu$"))
    application.add_handler(CallbackQueryHandler(delete_event_menu, pattern="^delete_event_menu$"))
    application.add_handler(CallbackQueryHandler(delete_event, pattern="^delevent_"))
    application.add_handler(CallbackQueryHandler(admin_timetables_menu, pattern="^admin_timetables_menu$"))
    application.add_handler(CallbackQueryHandler(delete_timetable_menu, pattern="^delete_timetable_menu$"))
    application.add_handler(CallbackQueryHandler(delete_timetable, pattern="^deltimetable_"))

    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, invalid_command))

    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main() 