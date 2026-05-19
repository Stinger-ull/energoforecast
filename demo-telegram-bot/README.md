# 🤖 Business Telegram Bot — Portfolio Demo

A professional, production-ready Telegram bot for businesses. Features product catalog, appointment booking, admin panel, and notification system.

## Features

- **Product Catalog** — Browse products by category, search, view details
- **Appointment Booking** — Clients book time slots, business confirms
- **Admin Panel** — Manage products, view bookings, send broadcasts (no coding needed)
- **User Management** — Track users, view statistics
- **Notifications** — Auto-reminders for bookings, broadcast messages
- **Persistent Storage** — SQLite database (easy to migrate to PostgreSQL)

## Quick Start

1. Create a bot via [@BotFather](https://t.me/BotFather) and get your token
2. Set up the project:

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env and paste your BOT_TOKEN
python bot.py
```

## Commands

### User Commands
| Command | Description |
|---------|-------------|
| `/start` | Welcome message & main menu |
| `/catalog` | Browse product catalog |
| `/book` | Book an appointment |
| `/my_bookings` | View your bookings |
| `/help` | Help & info |

### Admin Commands
| Command | Description |
|---------|-------------|
| `/admin` | Open admin panel |
| `/add_product` | Add new product |
| `/add_category` | Add new category |
| `/bookings` | View all bookings |
| `/broadcast` | Send message to all users |
| `/stats` | View bot statistics |

## Project Structure

```
├── bot.py              # Main entry point
├── config.py           # Configuration & environment variables
├── database.py         # Database models & operations
├── handlers/
│   ├── start.py        # Start & help handlers
│   ├── catalog.py      # Product catalog handlers
│   ├── booking.py      # Appointment booking handlers
│   └── admin.py        # Admin panel handlers
├── keyboards/
│   └── keyboards.py    # Inline & reply keyboards
├── .env.example        # Environment variables template
├── requirements.txt    # Dependencies
└── data/               # Database storage
```

## Customization

This bot is designed as a template — easily customizable for any business:
- **Salon/Barbershop** — booking + service catalog
- **Restaurant** — menu + table reservations
- **Online Store** — product catalog + orders
- **Service Business** — services + appointments

## Tech Stack

- Python 3.10+
- aiogram 3.x (async Telegram framework)
- SQLAlchemy + aiosqlite (async database)
- python-dotenv (configuration)

## Author

**NurDev** — Python Developer | Telegram Bots & Automation Expert
