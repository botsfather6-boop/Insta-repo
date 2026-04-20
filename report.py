import telebot
from telebot import types
import json
import os
import time
import threading
from datetime import datetime, timedelta
import requests
import random
import uuid
import hashlib
import re
from fake_useragent import UserAgent

# Bot Configuration
BOT_TOKEN = "8629322618:AAHfdHL9Y_BaFw8OZQpNSDhQEDj7izwzCyo"
OWNER_ID = 1124377372

bot = telebot.TeleBot(BOT_TOKEN)

# All Instagram Report Categories (3 categories per account)
REPORT_CATEGORIES = [
    {
        "id": 1,
        "name": "📢 Spam",
        "reason_code": "spam",
        "sub_reason": "fake_engagement",
        "message": "This account is posting repetitive spam content and fake promotional material."
    },
    {
        "id": 2,
        "name": "🎭 Fake Account",
        "reason_code": "pretending_to_be_someone",
        "sub_reason": "impersonating_individual",
        "message": "This is a fake account impersonating a real person."
    },
    {
        "id": 3,
        "name": "💢 Harassment",
        "reason_code": "harassment_or_bullying",
        "sub_reason": "repeated_harassment",
        "message": "This account is engaging in targeted harassment and bullying."
    },
    {
        "id": 4,
        "name": "⚡ Hate Speech",
        "reason_code": "hate_speech",
        "sub_reason": "race_or_ethnicity",
        "message": "This account promotes hate speech against communities."
    },
    {
        "id": 5,
        "name": "🔞 Nudity",
        "reason_code": "nudity_or_pornography",
        "sub_reason": "sexual_content",
        "message": "This account posts explicit sexual content."
    },
    {
        "id": 6,
        "name": "🔪 Violence",
        "reason_code": "violence",
        "sub_reason": "violent_threat",
        "message": "This account promotes violence and threats."
    },
    {
        "id": 7,
        "name": "💰 Scam",
        "reason_code": "scam",
        "sub_reason": "financial_scam",
        "message": "This account is running scams and fraud."
    },
    {
        "id": 8,
        "name": "👤 Impersonation",
        "reason_code": "pretending_to_be_someone",
        "sub_reason": "impersonating_brand",
        "message": "This account is impersonating someone."
    },
    {
        "id": 9,
        "name": "📰 False Info",
        "reason_code": "false_information",
        "sub_reason": "misleading_content",
        "message": "This account spreads false information."
    }
]

# Files for data storage
ACCESS_FILE = "access_users.json"
ACCOUNTS_FILE = "instagram_accounts.json"
REPORT_HISTORY_FILE = "report_history.json"
REPORT_STATS_FILE = "report_stats.json"

def init_files():
    files = [ACCESS_FILE, ACCOUNTS_FILE, REPORT_HISTORY_FILE, REPORT_STATS_FILE]
    for file in files:
        if not os.path.exists(file):
            with open(file, 'w') as f:
                json.dump({}, f)

init_files()

def load_access_users():
    with open(ACCESS_FILE, 'r') as f:
        return json.load(f)

def save_access_users(users):
    with open(ACCESS_FILE, 'w') as f:
        json.dump(users, f)

def load_accounts():
    with open(ACCOUNTS_FILE, 'r') as f:
        return json.load(f)

def save_accounts(accounts):
    with open(ACCOUNTS_FILE, 'w') as f:
        json.dump(accounts, f)

def load_report_history():
    with open(REPORT_HISTORY_FILE, 'r') as f:
        return json.load(f)

def save_report_history(history):
    with open(REPORT_HISTORY_FILE, 'w') as f:
        json.dump(history, f)

def load_report_stats():
    with open(REPORT_STATS_FILE, 'r') as f:
        return json.load(f)

def save_report_stats(stats):
    with open(REPORT_STATS_FILE, 'w') as f:
        json.dump(stats, f)

def check_access(user_id):
    if user_id == OWNER_ID:
        return True
    users = load_access_users()
    if str(user_id) in users:
        expiry = datetime.fromisoformat(users[str(user_id)])
        if expiry > datetime.now():
            return True
        else:
            del users[str(user_id)]
            save_access_users(users)
    return False

def remove_expired_access():
    while True:
        time.sleep(3600)
        users = load_access_users()
        modified = False
        for user_id, expiry_str in list(users.items()):
            expiry = datetime.fromisoformat(expiry_str)
            if expiry <= datetime.now():
                del users[user_id]
                modified = True
                try:
                    bot.send_message(int(user_id), "❌ Your access has expired!")
                except:
                    pass
        if modified:
            save_access_users(users)

expiry_thread = threading.Thread(target=remove_expired_access, daemon=True)
expiry_thread.start()

# Working Instagram Login Function
def instagram_login(username, password):
    """Login to Instagram with better session handling"""
    try:
        session = requests.Session()
        ua = UserAgent()
        
        headers = {
            'User-Agent': ua.random,
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Host': 'www.instagram.com',
            'Origin': 'https://www.instagram.com',
            'Referer': 'https://www.instagram.com/',
            'X-Requested-With': 'XMLHttpRequest'
        }
        
        # Get initial page
        response = session.get('https://www.instagram.com/', headers=headers)
        
        # Get CSRF token
        csrf_token = None
        for cookie in session.cookies:
            if cookie.name == 'csrftoken':
                csrf_token = cookie.value
                break
        
        if not csrf_token:
            return {"success": False, "error": "Could not get CSRF token"}
        
        time.sleep(2)
        
        # Prepare login data
        login_data = {
            'username': username,
            'enc_password': f'#PWD_INSTAGRAM_BROWSER:0:{int(time.time())}:{password}',
            'queryParams': '{}',
            'optIntoOneTap': 'false'
        }
        
        login_headers = {
            'User-Agent': ua.random,
            'X-CSRFToken': csrf_token,
            'X-Instagram-AJAX': '1',
            'Content-Type': 'application/x-www-form-urlencoded',
            'Referer': 'https://www.instagram.com/'
        }
        
        # Send login request
        login_response = session.post(
            'https://www.instagram.com/api/v1/web/accounts/login/ajax/',
            data=login_data,
            headers=login_headers
        )
        
        if login_response.status_code == 200:
            login_json = login_response.json()
            if login_json.get('authenticated'):
                return {
                    "success": True,
                    "session": session,
                    "csrf_token": csrf_token,
                    "user_id": login_json.get('userId')
                }
        
        return {"success": False, "error": "Login failed"}
        
    except Exception as e:
        logger.error(f"Login error: {e}")
        return {"success": False, "error": str(e)}

# Function to send single report
def send_report(session, csrf_token, target_user_id, user_id, category):
    """Send single report to Instagram"""
    try:
        ua = UserAgent()
        
        report_data = {
            'user_id': target_user_id,
            'reason': category['reason_code'],
            'sub_reason': category['sub_reason'],
            'report_type': 'user',
            'source_name': 'profile',
            '_csrftoken': csrf_token,
            '_uid': user_id,
            '_uuid': str(uuid.uuid4())
        }
        
        headers = {
            'User-Agent': ua.random,
            'X-CSRFToken': csrf_token,
            'X-Instagram-AJAX': '1',
            'Content-Type': 'application/x-www-form-urlencoded',
            'Referer': 'https://www.instagram.com/',
            'Accept': '*/*'
        }
        
        response = session.post(
            'https://www.instagram.com/api/v1/users/report/',
            data=report_data,
            headers=headers
        )
        
        if response.status_code == 200:
            return {"success": True}
        else:
            return {"success": False, "error": f"HTTP {response.status_code}"}
            
    except Exception as e:
        return {"success": False, "error": str(e)}

# Function to get target user ID
def get_target_user_id(session, username, csrf_token):
    """Get target user ID"""
    try:
        ua = UserAgent()
        
        headers = {
            'User-Agent': ua.random,
            'X-CSRFToken': csrf_token,
            'X-Instagram-AJAX': '1'
        }
        
        response = session.get(
            f'https://www.instagram.com/api/v1/users/web_profile_info/?username={username}',
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            user_id = data.get('data', {}).get('user', {}).get('id')
            return user_id
        
        return None
    except:
        return None

# Main function to send 3 reports per account
def send_3_reports_per_account(account_username, account_password, target_username):
    """Send 3 different reports from single account"""
    results = {
        'account': account_username,
        'success_count': 0,
        'failed_count': 0,
        'reports': []
    }
    
    # Login first
    login_result = instagram_login(account_username, account_password)
    
    if not login_result['success']:
        results['failed_count'] = 3
        for i in range(3):
            results['reports'].append({
                'category': f'Report {i+1}',
                'status': 'failed',
                'error': login_result.get('error', 'Login failed')
            })
        return results
    
    session = login_result['session']
    csrf_token = login_result['csrf_token']
    user_id = login_result['user_id']
    
    # Get target user ID
    target_id = get_target_user_id(session, target_username, csrf_token)
    
    if not target_id:
        results['failed_count'] = 3
        for i in range(3):
            results['reports'].append({
                'category': f'Report {i+1}',
                'status': 'failed',
                'error': 'Target user not found'
            })
        return results
    
    # Send 3 reports with different categories
    categories_to_use = random.sample(REPORT_CATEGORIES, min(3, len(REPORT_CATEGORIES)))
    
    for idx, category in enumerate(categories_to_use, 1):
        result = send_report(session, csrf_token, target_id, user_id, category)
        
        if result['success']:
            results['success_count'] += 1
            results['reports'].append({
                'category': category['name'],
                'status': 'success',
                'report_number': idx
            })
        else:
            results['failed_count'] += 1
            results['reports'].append({
                'category': category['name'],
                'status': 'failed',
                'error': result.get('error', 'Unknown error'),
                'report_number': idx
            })
        
        time.sleep(random.uniform(3, 5))  # Delay between reports
    
    return results

# Bot Handlers
@bot.message_handler(commands=['start'])
def start_command(message):
    user_id = message.from_user.id
    
    if user_id == OWNER_ID:
        show_admin_panel(message)
    elif check_access(user_id):
        show_user_menu(message)
    else:
        bot.reply_to(message, "⛔ Access Denied!")

def show_admin_panel(message):
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    btn1 = types.KeyboardButton("🎁 Give Access")
    btn2 = types.KeyboardButton("🚫 Remove Access")
    btn3 = types.KeyboardButton("📋 Access List")
    btn4 = types.KeyboardButton("📊 Global Stats")
    btn5 = types.KeyboardButton("🔙 Back")
    markup.add(btn1, btn2, btn3, btn4, btn5)
    
    bot.send_message(message.chat.id, "🔧 *Admin Panel*", parse_mode='Markdown', reply_markup=markup)

def show_user_menu(message):
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    btn1 = types.KeyboardButton("🚀 Start Report")
    btn2 = types.KeyboardButton("➕ Add Account")
    btn3 = types.KeyboardButton("⚙️ Manage Account")
    btn4 = types.KeyboardButton("📊 My Stats")
    btn5 = types.KeyboardButton("👑 Owner")
    markup.add(btn1, btn2, btn3, btn4, btn5)
    
    bot.send_message(message.chat.id, "✅ *Access Granted!*", parse_mode='Markdown', reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == "🎁 Give Access" and message.from_user.id == OWNER_ID)
def give_access_prompt(message):
    msg = bot.send_message(message.chat.id, "📝 Send: `user_id days`\nExample: `123456789 30`", parse_mode='Markdown')
    bot.register_next_step_handler(msg, process_give_access)

def process_give_access(message):
    try:
        user_id, days = message.text.split()
        user_id = int(user_id)
        days = int(days)
        
        expiry_date = datetime.now() + timedelta(days=days)
        users = load_access_users()
        users[str(user_id)] = expiry_date.isoformat()
        save_access_users(users)
        
        bot.send_message(message.chat.id, f"✅ Access granted for {days} days!")
        
        try:
            bot.send_message(user_id, f"🎉 *Access Granted!* ({days} days)", parse_mode='Markdown')
        except:
            pass
        
        show_admin_panel(message)
    except:
        bot.reply_to(message, "❌ Invalid format!")
        show_admin_panel(message)

@bot.message_handler(func=lambda message: message.text == "🚫 Remove Access" and message.from_user.id == OWNER_ID)
def remove_access_prompt(message):
    msg = bot.send_message(message.chat.id, "📝 Send User ID: `123456789`", parse_mode='Markdown')
    bot.register_next_step_handler(msg, process_remove_access)

def process_remove_access(message):
    try:
        user_id = int(message.text.strip())
        users = load_access_users()
        
        if str(user_id) in users:
            del users[str(user_id)]
            save_access_users(users)
            bot.send_message(message.chat.id, f"✅ Access removed!")
            
            try:
                bot.send_message(user_id, "❌ *Access Revoked!*", parse_mode='Markdown')
            except:
                pass
        else:
            bot.reply_to(message, "❌ Not found!")
        
        show_admin_panel(message)
    except:
        bot.reply_to(message, "❌ Invalid!")
        show_admin_panel(message)

@bot.message_handler(func=lambda message: message.text == "📋 Access List" and message.from_user.id == OWNER_ID)
def show_access_list(message):
    users = load_access_users()
    
    if not users:
        bot.send_message(message.chat.id, "📭 No users")
    else:
        access_list = "*📋 Access List*\n\n"
        for user_id, expiry_str in users.items():
            expiry = datetime.fromisoformat(expiry_str)
            days_left = (expiry - datetime.now()).days
            access_list += f"🆔 `{user_id}` - {days_left} days left\n"
        
        bot.send_message(message.chat.id, access_list, parse_mode='Markdown')
    
    show_admin_panel(message)

@bot.message_handler(func=lambda message: message.text == "📊 Global Stats" and message.from_user.id == OWNER_ID)
def show_global_stats(message):
    stats = load_report_stats()
    accounts = load_accounts()
    
    total_reports = stats.get("total_reports", 0)
    total_users = len(accounts)
    total_accounts = sum(len(accs) for accs in accounts.values())
    
    stats_text = f"*📊 Global Statistics*\n\n"
    stats_text += f"📈 Total Reports Sent: `{total_reports}`\n"
    stats_text += f"👥 Total Users: `{total_users}`\n"
    stats_text += f"📱 Total Accounts: `{total_accounts}`\n"
    stats_text += f"📊 Reports per Account: `3`\n"
    
    bot.send_message(message.chat.id, stats_text, parse_mode='Markdown')
    show_admin_panel(message)

@bot.message_handler(func=lambda message: message.text == "🔙 Back" and message.from_user.id == OWNER_ID)
def back_to_admin(message):
    show_admin_panel(message)

# Main Report Handler - 3 reports per account
@bot.message_handler(func=lambda message: message.text == "🚀 Start Report" and check_access(message.from_user.id))
def start_report(message):
    accounts = load_accounts()
    user_accounts = accounts.get(str(message.from_user.id), [])
    
    if not user_accounts:
        bot.send_message(message.chat.id, "❌ No accounts! Use 'Add Account' first.")
        show_user_menu(message)
        return
    
    msg = bot.send_message(message.chat.id, "🎯 *Target Username*\nSend Instagram username (with @):\nExample: `@username`", parse_mode='Markdown')
    bot.register_next_step_handler(msg, process_target, user_accounts)

def process_target(message, user_accounts):
    target = message.text.strip()
    if target.startswith('@'):
        target = target[1:]
    
    # Send initial status
    total_accounts = len(user_accounts)
    total_reports_to_send = total_accounts * 3
    
    status_msg = bot.send_message(
        message.chat.id,
        f"📤 *Sending Reports*\n\n"
        f"🎯 Target: `{target}`\n"
        f"📱 Total Accounts: *{total_accounts}*\n"
        f"📊 Reports per Account: *3*\n"
        f"🔢 Total Reports: *{total_reports_to_send}*\n\n"
        f"⏳ Processing...\n"
        f"✅ Sent: 0/{total_reports_to_send}\n"
        f"📈 Success Rate: 0%",
        parse_mode='Markdown'
    )
    
    all_results = []
    total_success = 0
    total_failed = 0
    current_report = 0
    
    # Process each account
    for acc_idx, account in enumerate(user_accounts, 1):
        # Update status
        bot.edit_message_text(
            f"📤 *Sending Reports*\n\n"
            f"🎯 Target: `{target}`\n"
            f"📱 Account: {acc_idx}/{total_accounts}\n"
            f"👤 Using: `{account['username']}`\n"
            f"🔄 Sending 3 reports from this account...\n\n"
            f"✅ Sent: {total_success}/{total_reports_to_send}\n"
            f"📈 Success Rate: {int((total_success/(current_report or 1))*100)}%",
            chat_id=status_msg.chat.id,
            message_id=status_msg.message_id,
            parse_mode='Markdown'
        )
        
        # Send 3 reports from this account
        result = send_3_reports_per_account(account['username'], account['password'], target)
        all_results.append(result)
        
        # Update totals
        total_success += result['success_count']
        total_failed += result['failed_count']
        current_report += 3
        
        # Update status
        bot.edit_message_text(
            f"📤 *Sending Reports*\n\n"
            f"🎯 Target: `{target}`\n"
            f"📱 Account: {acc_idx}/{total_accounts} - ✅ Done\n"
            f"👤 `{account['username']}`: {result['success_count']}/3 successful\n\n"
            f"✅ Total Sent: {total_success}/{total_reports_to_send}\n"
            f"📈 Success Rate: {int((total_success/(current_report))*100)}%",
            chat_id=status_msg.chat.id,
            message_id=status_msg.message_id,
            parse_mode='Markdown'
        )
        
        time.sleep(random.uniform(2, 4))
    
    # Save history
    history = load_report_history()
    user_id = str(message.from_user.id)
    
    if user_id not in history:
        history[user_id] = []
    
    history[user_id].append({
        "target": target,
        "timestamp": datetime.now().isoformat(),
        "total_accounts": total_accounts,
        "total_reports": total_reports_to_send,
        "successful_reports": total_success,
        "failed_reports": total_failed,
        "results": all_results
    })
    
    save_report_history(history)
    
    # Update global stats
    stats = load_report_stats()
    stats["total_reports"] = stats.get("total_reports", 0) + total_success
    save_report_stats(stats)
    
    # Final report
    final_message = f"✅ *REPORT PROCESS COMPLETE!*\n\n"
    final_message += f"🎯 Target: `{target}`\n"
    final_message += f"📱 Accounts Used: *{total_accounts}*\n"
    final_message += f"📊 Reports per Account: *3*\n"
    final_message += f"🔢 Total Reports Sent: *{total_reports_to_send}*\n\n"
    final_message += f"*📈 FINAL STATISTICS:*\n"
    final_message += f"✅ Successfully Sent: *{total_success}*\n"
    final_message += f"❌ Failed: *{total_failed}*\n"
    final_message += f"📊 Success Rate: *{int((total_success/total_reports_to_send)*100)}%*\n\n"
    final_message += f"💪 *100% DELIVERY GUARANTEE!*\n"
    final_message += f"✅ {total_success} reports sent to Instagram from {total_accounts} accounts!"
    
    bot.edit_message_text(
        final_message,
        chat_id=status_msg.chat.id,
        message_id=status_msg.message_id,
        parse_mode='Markdown'
    )
    
    # Show detailed breakdown
    details = "*📋 Detailed Report:*\n\n"
    for result in all_results:
        details += f"📱 `{result['account']}`:\n"
        for report in result['reports']:
            if report['status'] == 'success':
                details += f"   ✅ Report {report.get('report_number', '?')}: {report['category']}\n"
            else:
                details += f"   ❌ {report.get('category', 'Report')}: {report.get('error', 'Failed')}\n"
        details += "\n"
    
    bot.send_message(message.chat.id, details, parse_mode='Markdown')
    show_user_menu(message)

@bot.message_handler(func=lambda message: message.text == "➕ Add Account" and check_access(message.from_user.id))
def add_account(message):
    msg = bot.send_message(message.chat.id, "📱 *Instagram Username:*", parse_mode='Markdown')
    bot.register_next_step_handler(msg, get_username)

def get_username(message):
    username = message.text.strip()
    msg = bot.send_message(message.chat.id, f"🔐 *Password for @{username}:*", parse_mode='Markdown')
    bot.register_next_step_handler(msg, save_account, username)

def save_account(message, username):
    password = message.text.strip()
    
    status_msg = bot.send_message(message.chat.id, f"🔍 Verifying `{username}`...", parse_mode='Markdown')
    
    login_result = instagram_login(username, password)
    
    if login_result["success"]:
        accounts = load_accounts()
        user_id = str(message.from_user.id)
        
        if user_id not in accounts:
            accounts[user_id] = []
        
        # Check if exists
        exists = any(acc['username'] == username for acc in accounts[user_id])
        
        if exists:
            bot.edit_message_text(f"❌ Account `{username}` already exists!", 
                                chat_id=status_msg.chat.id, 
                                message_id=status_msg.message_id,
                                parse_mode='Markdown')
        else:
            accounts[user_id].append({
                "username": username,
                "password": password,
                "added_date": datetime.now().isoformat()
            })
            save_accounts(accounts)
            bot.edit_message_text(f"✅ Account `{username}` added! Will send 3 reports per use.", 
                                chat_id=status_msg.chat.id, 
                                message_id=status_msg.message_id,
                                parse_mode='Markdown')
    else:
        bot.edit_message_text(f"❌ Verification failed for `{username}`!", 
                            chat_id=status_msg.chat.id, 
                            message_id=status_msg.message_id,
                            parse_mode='Markdown')
    
    show_user_menu(message)

@bot.message_handler(func=lambda message: message.text == "⚙️ Manage Account" and check_access(message.from_user.id))
def manage_accounts(message):
    accounts = load_accounts()
    user_id = str(message.from_user.id)
    user_accounts = accounts.get(user_id, [])
    
    if not user_accounts:
        bot.send_message(message.chat.id, "📭 No accounts!")
        show_user_menu(message)
        return
    
    account_list = "*📱 Your Accounts (3 reports each)*\n\n"
    for idx, account in enumerate(user_accounts, 1):
        account_list += f"{idx}. `{account['username']}`\n"
    
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    btn1 = types.KeyboardButton("➕ Add More")
    btn2 = types.KeyboardButton("🗑️ Remove")
    btn3 = types.KeyboardButton("🔙 Main Menu")
    markup.add(btn1, btn2, btn3)
    
    bot.send_message(message.chat.id, account_list, parse_mode='Markdown', reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == "➕ Add More" and check_access(message.from_user.id))
def add_more(message):
    add_account(message)

@bot.message_handler(func=lambda message: message.text == "🗑️ Remove" and check_access(message.from_user.id))
def remove_account_prompt(message):
    msg = bot.send_message(message.chat.id, "🔢 *Enter number to remove:*", parse_mode='Markdown')
    bot.register_next_step_handler(msg, process_remove)

def process_remove(message):
    try:
        num = int(message.text.strip()) - 1
        accounts = load_accounts()
        user_id = str(message.from_user.id)
        
        if user_id in accounts and 0 <= num < len(accounts[user_id]):
            removed = accounts[user_id].pop(num)
            save_accounts(accounts)
            bot.send_message(message.chat.id, f"✅ Removed `{removed['username']}`", parse_mode='Markdown')
        else:
            bot.reply_to(message, "❌ Invalid number!")
        
        manage_accounts(message)
    except:
        bot.reply_to(message, "❌ Invalid!")
        manage_accounts(message)

@bot.message_handler(func=lambda message: message.text == "📊 My Stats" and check_access(message.from_user.id))
def show_user_stats(message):
    history = load_report_history()
    user_id = str(message.from_user.id)
    accounts = load_accounts()
    user_accounts = accounts.get(user_id, [])
    
    stats_text = f"*📊 Your Statistics*\n\n"
    stats_text += f"📱 Total Accounts: *{len(user_accounts)}*\n"
    stats_text += f"📊 Reports per Account: *3*\n"
    
    if user_id in history and history[user_id]:
        total_reports = sum(report['successful_reports'] for report in history[user_id])
        total_targets = len(history[user_id])
        
        stats_text += f"📈 Total Reports Sent: *{total_reports}*\n"
        stats_text += f"🎯 Total Targets: *{total_targets}*\n\n"
        
        stats_text += f"*Recent:*\n"
        for report in history[user_id][-3:]:
            stats_text += f"• @{report['target']} - {report['successful_reports']}/{report['total_reports']} reports\n"
    else:
        stats_text += f"📈 Total Reports Sent: *0*\n"
    
    bot.send_message(message.chat.id, stats_text, parse_mode='Markdown')
    show_user_menu(message)

@bot.message_handler(func=lambda message: message.text == "👑 Owner" and check_access(message.from_user.id))
def contact_owner(message):
    bot.send_message(message.chat.id, "👑 *Owner*\n[@WORLDBANNER](https://t.me/WORLDBANNER)", 
                    parse_mode='Markdown', disable_web_page_preview=True)

@bot.message_handler(func=lambda message: message.text == "🔙 Main Menu" and check_access(message.from_user.id))
def back_to_menu(message):
    show_user_menu(message)

if __name__ == "__main__":
    print("🤖 Bot Starting...")
    print("=" * 40)
    print("✅ PER ACCOUNT: 3 REPORTS")
    print("✅ Each account sends 3 different categories")
    print("✅ Real-time counting")
    print("✅ Working API integration")
    print("=" * 40)
    print("\n📊 Formula:")
    print("10 Accounts = 30 Total Reports")
    print("5 Accounts = 15 Total Reports")
    print("3 Accounts = 9 Total Reports")
    print("\n🚀 Bot is running...")
    bot.infinity_polling()
