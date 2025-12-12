import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from instagrapi import Client  # pip install instagrapi

BOT_TOKEN = "8309261621:AAEEaMEJ9KYM-igjbZP43_NwaVsHdaa2Jyo"

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")


# We will keep the current sessionid only in memory per chat (no DB/file)
user_session = {}
user_state = {}


def build_main_menu():
    kb = InlineKeyboardMarkup(row_width=2)

    buttons = [
        ("Change Bio", "change_bio"),
        ("Change Name", "change_name"),
        ("Change Avatar", "change_avatar"),
        ("Add Post", "add_post"),
        ("Check Session", "check_session"),
        ("Kill Session", "kill_session"),

        ("Service 7", "srv7"),
        ("Service 8", "srv8"),
        ("Service 9", "srv9"),
        ("Service 10", "srv10"),
        ("Service 11", "srv11"),
        ("Service 12", "srv12"),
        ("Service 13", "srv13"),
        ("Service 14", "srv14"),
        ("Service 15", "srv15"),
    ]

    # 2 per row
    for i in range(0, len(buttons), 2):
        row = []
        for text, data in buttons[i:i+2]:
            row.append(InlineKeyboardButton(text, callback_data=data))
        kb.row(*row)

    return kb


def get_client(sessionid: str) -> Client:
    cl = Client()
    # Login using sessionid (no username/password)
    cl.login_by_sessionid(sessionid)
    return cl


@bot.message_handler(commands=["start"])
def start_cmd(message):
    chat_id = message.chat.id
    user_session.pop(chat_id, None)
    user_state.pop(chat_id, None)

    bot.send_message(
        chat_id,
        "<b>Welcome to Instagram Service Bot.</b>\n\n"
        "<b>Send your Instagram sessionid first (we do NOT store it).</b>",
    )


@bot.message_handler(func=lambda m: True)
def handle_text(message):
    chat_id = message.chat.id
    text = message.text.strip()

    # If user has no sessionid yet, treat the first text as sessionid
    if chat_id not in user_session:
        user_session[chat_id] = text
        bot.send_message(
            chat_id,
            "<b>Session ID saved in memory for this chat only.</b>\n"
            "<b>Choose a service from the menu.</b>",
            reply_markup=build_main_menu()
        )
        return

    state = user_state.get(chat_id)

    if state == "await_new_bio":
        sessionid = user_session.get(chat_id)
        if not sessionid:
            bot.send_message(chat_id, "<b>No active session. Send /start again.</b>")
            return
        try:
            cl = get_client(sessionid)
            # Example: change biography only
            info = cl.account_info()
            cl.account_edit(
                email=info.email,
                phone_number=info.phone_number,
                username=info.username,
                full_name=info.full_name,
                biography=text,
                external_url=info.external_url,
            )
            bot.send_message(chat_id, "<b>Bio changed successfully.</b>")
        except Exception as e:
            bot.send_message(chat_id, f"<b>Failed to change bio:</b> {e}")
        user_state.pop(chat_id, None)

    elif state == "await_new_name":
        sessionid = user_session.get(chat_id)
        if not sessionid:
            bot.send_message(chat_id, "<b>No active session. Send /start again.</b>")
            return
        try:
            cl = get_client(sessionid)
            info = cl.account_info()
            cl.account_edit(
                email=info.email,
                phone_number=info.phone_number,
                username=info.username,
                full_name=text,  # new full name
                biography=info.biography,
                external_url=info.external_url,
            )
            bot.send_message(chat_id, "<b>Name changed successfully.</b>")
        except Exception as e:
            bot.send_message(chat_id, f"<b>Failed to change name:</b> {e}")
        user_state.pop(chat_id, None)

    else:
        bot.send_message(
            chat_id,
            "<b>Use the inline buttons to choose a service.</b>",
            reply_markup=build_main_menu()
        )


@bot.callback_query_handler(func=lambda c: True)
def handle_callback(call):
    chat_id = call.message.chat.id
    data = call.data
    sessionid = user_session.get(chat_id)

    if not sessionid and data not in ("",):
        bot.answer_callback_query(call.id, "No session found.")
        bot.send_message(chat_id, "<b>No active session. Send /start and sessionid again.</b>")
        return

    if data == "change_bio":
        user_state[chat_id] = "await_new_bio"
        bot.answer_callback_query(call.id, "Waiting for new bio.")
        bot.send_message(chat_id, "<b>Send the new bio text.</b>")

    elif data == "change_name":
        user_state[chat_id] = "await_new_name"
        bot.answer_callback_query(call.id, "Waiting for new name.")
        bot.send_message(chat_id, "<b>Send the new full name.</b>")

    elif data == "change_avatar":
        bot.answer_callback_query(call.id, "Send new avatar photo.")
        bot.send_message(chat_id, "<b>Send the new profile photo (as photo).</b>")
        user_state[chat_id] = "await_new_avatar"

    elif data == "add_post":
        bot.answer_callback_query(call.id, "Send photo and caption.")
        bot.send_message(chat_id, "<b>Send a photo for the post, then caption.</b>")
        user_state[chat_id] = "await_new_post_photo"

    elif data == "check_session":
        try:
            cl = get_client(sessionid)
            cl.account_info()
            bot.answer_callback_query(call.id, "Session OK.")
            bot.edit_message_text(
                "<b>Session is working ✅</b>",
                chat_id,
                call.message.message_id,
                reply_markup=build_main_menu()
            )
        except Exception as e:
            bot.answer_callback_query(call.id, "Session failed.")
            bot.edit_message_text(
                f"<b>Session is NOT valid ❌</b>\n<b>Error:</b> {e}",
                chat_id,
                call.message.message_id,
                reply_markup=build_main_menu()
            )

    elif data == "kill_session":
        try:
            cl = get_client(sessionid)
            cl.logout()
            user_session.pop(chat_id, None)
            user_state.pop(chat_id, None)
            bot.answer_callback_query(call.id, "Session killed.")
            bot.edit_message_text(
                "<b>Session has been killed. Login again with new sessionid.</b>",
                chat_id,
                call.message.message_id
            )
        except Exception as e:
            bot.answer_callback_query(call.id, "Failed to kill session.")
            bot.edit_message_text(
                f"<b>Failed to kill session:</b> {e}",
                chat_id,
                call.message.message_id,
                reply_markup=build_main_menu()
            )

    else:
        bot.answer_callback_query(call.id, f"Selected: {data}")


if __name__ == "__main__":
    bot.infinity_polling()
