# ProofVault 🏠📦

**Never Lose an Insurance Claim Again**

ProofVault is a home inventory management app designed to help you document everything you own before disaster strikes. Video walkthroughs, photos, receipts, and serial numbers — all in one secure place.

## The Problem

When your house floods, burns, or gets burglarized, insurance companies want proof of everything:
- What did you own?
- How much was it worth?
- When did you buy it?
- Do you have receipts?

Most people can't answer these questions, leading to frustrating claims battles and significantly reduced payouts.

## The Solution

ProofVault lets you:
- 📹 **Record video walkthroughs** of each room
- 📸 **Take photos** of individual items (serial numbers, condition, etc.)
- 🧾 **Upload receipts** and invoices as proof of purchase
- 💰 **Track total value** across your entire home
- 🚨 **Get alerts** when your inventory exceeds your coverage
- 📄 **Export reports** for insurance claims

## Features

- **Room-by-room organization** - Living room, bedroom, garage, etc.
- **Item inventory** with brand, model, serial number tracking
- **Photo capture** - Take live photos or upload from gallery
- **Receipt storage** - PDF or photo of purchase receipts
- **Video walkthroughs** - Document entire rooms in context
- **Value tracking** - Running totals by room and category
- **Coverage gap alerts** - Know when to increase insurance
- **One-click export** - Print-ready reports for claims

## Quick Start

### 1. Install Dependencies

```bash
cd ProofVault
pip install -r requirements.txt
```

### 2. Run the App

```bash
python app.py
```

### 3. Open in Browser

Visit [http://localhost:5050](http://localhost:5050)

### 4. Create Account & Start Documenting

1. Create your account
2. Add rooms (Living Room, Bedroom, etc.)
3. Add items to each room with photos
4. Upload receipts for purchases
5. Record video walkthroughs
6. Track your total inventory value

## Tech Stack

- **Backend**: Python/Flask
- **Database**: SQLite (SQLAlchemy ORM)
- **Frontend**: HTML/CSS/JavaScript
- **Auth**: Flask-Login
- **Storage**: Local file system (easily adaptable to S3/Cloud)

## Project Structure

```
ProofVault/
├── app.py              # Main Flask application
├── config.py           # Configuration settings
├── models.py           # Database models
├── requirements.txt    # Python dependencies
├── static/
│   └── uploads/        # User uploads (photos, receipts, videos)
│       ├── photos/
│       ├── receipts/
│       └── videos/
└── templates/          # HTML templates
    ├── base.html
    ├── landing.html
    ├── dashboard.html
    ├── rooms.html
    ├── items.html
    ├── videos.html
    └── ...
```

## Environment Variables (Optional)

Create a `.env` file:

```
SECRET_KEY=your-super-secret-key
DATABASE_URL=sqlite:///proofvault.db
```

## Deployment

For production deployment:

1. Set a strong `SECRET_KEY`
2. Use PostgreSQL instead of SQLite
3. Configure cloud storage (AWS S3) for uploads
4. Use gunicorn: `gunicorn app:app`

## Business Model Ideas

1. **B2C Freemium** - Free basic, paid premium with cloud backup
2. **B2B Licensing** - License to insurance companies for their customers
3. **Acquisition** - Sell to major insurance company for exclusive use

## The Story

> *"When our house flooded, we lost almost everything. But the real nightmare came with the insurance claim. They wanted proof of everything — receipts for furniture we bought 10 years ago, serial numbers for electronics, photos of items that no longer existed. We spent months fighting for a fraction of what we lost. I built ProofVault so no one has to go through that again."*

---

Built with 💚 for peace of mind.

