import os
import logging
import sqlite3
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import ffmpeg

# تفعيل تسجيل الأخطاء لرؤية ما يحدث
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# ⚠️ إعدادات البوت الأساسية
TOKEN = "8674518395:AAHML9g3dwAvTOchHy3uZjPmjA5yAKsRsjo" 
ADMIN_ID = 6470617776  # ⚠️ استبدل هذا الرقم بالـ ID الخاص بحسابك الشخصي لتصلك الإشعارات

# --- إعداد قاعدة البيانات ---
DB_NAME = "bot_users.db"

def init_db():
    """إنشاء جدول المستخدمين إذا لم يكن موجوداً من قبل"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT
        )
    ''')
    conn.commit()
    conn.close()

def save_user(user_id, username, first_name):
    """حفظ مستخدم جديد في قاعدة البيانات، وتعيد True إذا كان المستخدم جديداً كلياً"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # التحقق أولاً إذا كان المستخدم مسجلاً مسبقاً
    cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
    user_exists = cursor.fetchone()
    
    is_new = False
    if not user_exists:
        cursor.execute("INSERT INTO users (user_id, username, first_name) VALUES (?, ?, ?)", 
                       (user_id, username, first_name))
        conn.commit()
        is_new = True
        
    conn.close()
    return is_new

# تهيئة قاعدة البيانات عند بدء تشغيل السكربت
init_db()

# --- دوال البوت وتليجرام ---

# دالة الترحيب والأزرار عند الضغط على /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    username = f"@{user.username}" if user.username else "لا يوجد معرف"
    first_name = user.first_name
    
    # حفظ المستخدم في قاعدة البيانات والتحقق إن كان جديداً
    is_new_user = save_user(user_id, username, first_name)
    
    # إذا كان مستخدماً جديداً، يتم إرسال إشعار فوري للمطور
    if is_new_user:
        try:
            notification_text = (
                "🚨 **مستخدم جديد دخل البوت الآن!**\n\n"
                f"👤 الاسم: {first_name}\n"
                f"🆔 الآيدي: `{user_id}`\n"
                f"🔗 اليوزر: {username}"
            )
            await context.bot.send_message(chat_id=ADMIN_ID, text=notification_text, parse_mode="Markdown")
        except Exception as e:
            print(f"فشل إرسال إشعار للمطور: {e}")

    keyboard = [
        ['🚀 ابدأ معالجة فيديو', 'ℹ️ حول البوت'],
        ['📞 الدعم الفني']
    ]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    
    await update.message.reply_text(
        "أهلاً بك في بوت معالجة الفيديوهات الذكي! 🎬\n\n"
        "فقط أرسل لي أي فيديو الآن (كمقطع فيديو Video) وسأقوم بتعديله خفياً لتخطي الخوارزميات والانتشار بدون تقييد. 👇",
        reply_markup=reply_markup
    )

# دالة التعامل مع الرسائل النصية
async def handle_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🚀 ابدأ معالجة فيديو":
        await update.message.reply_text("أنا جاهز تماماً! أرسل لي مقطع الفيديو الآن وسأبدأ العمل فوراً. ⚡")
    elif text == "ℹ️ حول البوت":
        await update.message.reply_text("هذا البوت يقوم بتعديل بصمة الفيديو (Hash) عبر تلاعب خفي بالبكسلات، تعديل الإضاءة بنسبة 2%، وتسريع الصوت والصورة بنسبة 1.01x لتخطي حظر المحتوى المكرر وقص أطراف العلامات المائية.")
    elif text == "📞 الدعم الفني":
        # تحديث الدعم الفني بمعرف حسابك الخاص
        await update.message.reply_text("للمساعدة أو الاستفسار، يمكنك التواصل مع الدعم الفني مباشرة عبر الحساب التالي:\n\n💬 @Bemo_X12")

# دالة معالجة الفيديو المحدثة والآمنة لجميع نسخ FFmpeg
def process_video(input_path, output_path):
    try:
        probe = ffmpeg.probe(input_path)
        video_stream = next((stream for stream in probe['streams'] if stream['codec_type'] == 'video'), None)
        width = int(video_stream['width'])
        height = int(video_stream['height'])
        
        crop_w = int(width * 0.94)
        crop_h = int(height * 0.94)
        
        stream = ffmpeg.input(input_path)
        
        # 1. تطبيق فلتر القص (Crop) لإزالة علامات الزوايا
        video = stream.video.filter('crop', out_w=crop_w, out_h=crop_h, x=(width-crop_w)//2, y=(height-crop_h)//2)
        
        # 2. إضافة "الكسرة الرقمية المضمونة" (Noise Filter)
        video = video.filter('noise', alls=2, allf='t')
        
        # 3. تعديل الإضاءة والتباين والتشبع خفياً
        video = video.filter('eq', brightness=0.02, contrast=1.01, saturation=1.02)
        
        # 4. تسريع الصورة بنسبة ضئيلة جداً 1.01x لتغيير التوقيت الزمني
        video = video.filter('setpts', '0.9900990099009901*PTS')
        
        # 5. تسريع الصوت ليتوافق مع الصورة 1.01x
        audio = stream.audio.filter('atempo', 1.01)
        
        # إخراج الفيديو ومسح الميتاداتا
        output = ffmpeg.output(video, audio, output_path, vcodec='libx264', acodec='aac', map_metadata=-1)
        
        ffmpeg.run(output, overwrite_output=True)
        return True
    except Exception as e:
        print(f"خطأ أثناء معالجة الفيديو: {e}")
        return False

# دالة استقبال الفيديو من المستخدم
async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    status_message = await update.message.reply_text("⏳ جاري تحميل الفيديو من سيرفرات تليجرام...")
    
    video_file = await update.message.video.get_file()
    input_filename = f"input_{update.message.message_id}.mp4"
    output_filename = f"cleared_{update.message.message_id}.mp4"
    
    await video_file.download_to_drive(input_filename)
    await status_message.edit_text("⚙️ جاري تصفية الفيديو وتعديل البصمة وإضافة الكسرة الخفية...")
    
    success = process_video(input_filename, output_filename)
    
    if success:
        await status_message.edit_text("🚀 تم التعديل بنجاح! جاري إعادة إرسال الفيديو المصفى...")
        with open(output_filename, 'rb') as video_to_send:
            await update.message.reply_video(video=video_to_send, caption="✨ ها هو فيديو الجديد! تم مسح البصمة وقص علامات الزوايا وجاهز للنشر الآن دون قيود. 🚀")
    else:
        await status_message.edit_text("❌ عذراً، حدث خطأ أثناء معالجة الفيديو. تأكد من تثبيت FFmpeg بشكل صحيح.")
    
    if os.path.exists(input_filename):
        os.remove(input_filename)
    if os.path.exists(output_filename):
        os.remove(output_filename)

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_messages))
    app.add_handler(MessageHandler(filters.VIDEO, handle_video))

    print("🤖 البوت يعمل الآن بقاعدة البيانات ونظام الإشعارات المطور...")
    app.run_polling()

if __name__ == '__main__':
    main()
