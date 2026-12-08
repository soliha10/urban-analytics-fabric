import asyncio
import os

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from datasets import DATASETS
from validate import run_validation

BUTTONS = [("Check Bronze", "bronze"), ("Check Silver", "silver"), ("Check Air Quality", "air"), ("Check All", "all")]
MAX_FAILURES_SHOWN = 8


def keyboard():
    rows = [[InlineKeyboardButton(label, callback_data=dataset)] for label, dataset in BUTTONS]
    return InlineKeyboardMarkup(rows)


def selected_datasets(choice):
    return list(DATASETS) if choice == "all" else [choice]


def summary_text(summary):
    status = "✅ PASSED" if summary["success"] else "❌ FAILED"
    lines = [f"<b>{summary['dataset'].upper()}</b>: {status}", f"{summary['passed']}/{summary['total']} checks passed"]
    failures = [check for check in summary["checks"] if not check["success"]]
    lines += [f"• <code>{c['expectation']}</code> on <i>{c['column']}</i>: {c['observed']}" for c in failures[:MAX_FAILURES_SHOWN]]
    return "\n".join(lines)


async def reply_with_report(message, choice):
    if choice not in DATASETS and choice != "all":
        await message.reply_text(f"Unknown dataset. Use one of: {', '.join([*DATASETS, 'all'])}")
        return
    for dataset in selected_datasets(choice):
        await message.reply_text(f"⏳ Running data quality checks on {dataset}…")
        summary, report_path = await asyncio.to_thread(run_validation, dataset)
        await message.reply_text(summary_text(summary), parse_mode="HTML")
        with open(report_path, "rb") as report:
            await message.reply_document(report, filename=report_path.name)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Urban Analytics data quality bot. Choose a dataset to check:", reply_markup=keyboard())


async def check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await reply_with_report(update.message, context.args[0].lower() if context.args else "all")


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await reply_with_report(query.message, query.data)


def main():
    load_dotenv()
    application = Application.builder().token(os.environ["TELEGRAM_BOT_TOKEN"]).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("check", check))
    application.add_handler(CallbackQueryHandler(on_button))
    application.run_polling()


if __name__ == "__main__":
    main()
