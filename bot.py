import sys
import json
import os
import asyncio
from datetime import datetime
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
import easyocr
import cv2
import pandas as pd
import numpy as np

# Create dataset directory for future fine-tuning
DATASET_DIR = "dataset"
os.makedirs(DATASET_DIR, exist_ok=True)

print("Loading OCR models (this may take a moment)...")
reader = easyocr.Reader(['ru', 'en'])
print("Models loaded successfully.")

def extract_structured_data(image_path):
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError("Could not read the image.")

    # We resize the image to improve OCR accuracy
    img = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)

    results = reader.readtext(img)

    data = []
    for (bbox, text, prob) in results:
        x_min = min(p[0] for p in bbox)
        y_min = min(p[1] for p in bbox)
        x_max = max(p[0] for p in bbox)
        y_max = max(p[1] for p in bbox)
        center_x = (x_min + x_max) / 2
        center_y = (y_min + y_max) / 2
        data.append({
            'text': text.strip(),
            'center_x': center_x,
            'center_y': center_y,
            'left': x_min,
            'right': x_max,
            'prob': prob
        })

    df = pd.DataFrame(data)
    if len(df) == 0:
        return []

    df = df[df['prob'] > 0.1]

    # Group into rows based on y-coordinate
    df = df.sort_values(['center_y', 'center_x'])
    rows = []
    current_row = []
    current_y = -1
    y_threshold = 25 # Threshold for row grouping

    for _, row in df.iterrows():
        y = row['center_y']
        if current_y == -1 or abs(y - current_y) <= y_threshold:
            current_row.append(row)
            if current_y == -1: current_y = y
        else:
            rows.append(current_row)
            current_row = [row]
            current_y = y
    if current_row:
        rows.append(current_row)

    structured_data = []

    # General table reconstruction based on gaps between words
    for row in rows:
        row = sorted(row, key=lambda x: x['left'])

        row_cols = []
        last_right = 0
        current_col_text = ""

        for word in row:
            left = word['left']

            # If there's a significant gap between the last word and this one, treat it as a new column
            if last_right > 0 and left - last_right > 40:
                if current_col_text:
                    row_cols.append(current_col_text.strip())
                current_col_text = word['text']
            else:
                if current_col_text:
                    current_col_text += " " + word['text']
                else:
                    current_col_text = word['text']

            last_right = word['right']

        if current_col_text:
            row_cols.append(current_col_text.strip())

        if row_cols:
            structured_data.append(row_cols)

    return structured_data

def format_data_for_telegram(data):
    if not data:
        return "Не удалось распознать таблицу"

    lines = []
    for row in data:
        lines.append(" | ".join(row))

    return "```\n" + "\n".join(lines) + "\n```"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Отправь мне скриншот таблицы, и я распознаю его и сохраню структуру.\n"
        "Скриншоты также сохраняются локально для последующего дообучения бота до идеальной точности."
    )

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    photo_file = await update.message.photo[-1].get_file()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_id = update.message.message_id

    # Save the original image in the dataset folder for future training
    original_img_path = os.path.join(DATASET_DIR, f"image_{timestamp}_{file_id}.jpg")
    await photo_file.download_to_drive(original_img_path)

    await update.message.reply_text("Обрабатываю скриншот...")

    try:
        # Extract data offloaded to thread pool so it doesn't block event loop
        data = await asyncio.to_thread(extract_structured_data, original_img_path)

        # Save JSON output to dataset for future fine-tuning comparisons
        json_path = os.path.join(DATASET_DIR, f"data_{timestamp}_{file_id}.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # Reply to user
        formatted_text = format_data_for_telegram(data)

        if formatted_text == "Не удалось распознать таблицу":
            await update.message.reply_text(formatted_text)
            return

        # Telegram has a 4096 character limit per message
        if len(formatted_text) > 4000:
             await update.message.reply_text("Результат слишком большой, отправляю только файл.")
        else:
             await update.message.reply_text(formatted_text, parse_mode='MarkdownV2')

        await update.message.reply_document(document=open(json_path, 'rb'), filename=f"table_{timestamp}.json")

    except Exception as e:
        await update.message.reply_text(f"Произошла ошибка при распознавании: {e}")

if __name__ == '__main__':
    TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN environment variable not set.")
        print("Please set it with: export TELEGRAM_BOT_TOKEN='your-token'")
        sys.exit(1)

    application = ApplicationBuilder().token(TOKEN).build()

    application.add_handler(CommandHandler('start', start))
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))

    print("Bot started! Waiting for images...")
    application.run_polling()
