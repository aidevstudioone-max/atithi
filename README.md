<p align="center"><img src="assets/logo/Pahaani-logo.svg" alt="Pahaani" width="420"></p>

<h3 align="center">No surprise bills. Only surprise views.</h3>

**Pahaani** (*Pahaad ho ya paani, bill pe no hairaani.*) is a mobile-first web app for small stays (homestays, camps, cottages, beach huts and cafés) in the hills and by the sea. Guests book directly, then order food and services by scanning the property's QR code. Every order lands on **one live, itemised bill** that the guest and the owner both see. There is no app to install, because everything runs in the phone's browser.

> **Status: demo.** All ten listings are **fictional sample properties**. Data is saved in the browser (or in the Claude artifact store when opened inside Claude). See *Going live* below.

## Features

**For guests**
- Explore stays by destination: Manali, Tosh, Waichin Valley, Kodaikanal and Goa
- Property pages with a photo and video gallery, GPS and directions, house info, ratings, menu and booking
- Scan the property QR, then either start a room tab (name, room number, WhatsApp; no booking needed) or a café tab (name, table)
- Order food and services, with live status (Awaiting → Accepted → Preparing → Ready → Delivered)
- One bill shared with the host: room charges, every order with its time and room, extras, payments, balance and a full activity log
- Transparent payments: a price breakdown before booking (advance %, pay-at-property amount, ₹0 platform fee); advance and balance paid by UPI straight to the host (deep link, QR and UTR reference); the host marks it received; only verified payments count on the bill
- WhatsApp day summary, My trips, and verified reviews after checkout

**For owners**
- Register a property: destination, setting, GPS (paste a Google Maps link), rooms, PIN
- Orders desk, bookings (online, phone and walk-in), open QR and café tabs
- Menu editor, prices, availability, and photo and video uploads
- Payments: set the advance as a % (0–100) or a fixed amount, plus UPI ID; change the advance for any one booking (e.g. ₹1,000 now, rest later); ask a staying guest for a part payment; verify or reject guest UPI payments; send a PDF receipt for every payment received (WhatsApp, share or download)
- PDF bill: a detailed itemised bill (rooms, every order with quantity, rate and amount by day, extras, discount, payments, balance) to download or share to WhatsApp; the daily WhatsApp summary links to it
- Bills: payments, charges, discounts, finalise, and copy as a WhatsApp message
- End-of-day WhatsApp summaries, a printable QR card, house info, and the Google rating link

**Tara, the assistant (guest and owner)**
- Built-in answers that work offline: 70+ topics for guests and owners, including check-in, rooms and prices, advance and payments, cancellation and refunds, food and any dish on the menu (with price), diet notes, Wi-Fi, power, hot water, pets, parking, directions, house rules, nearby places, weather, the guest's live bill and order status, disputes, receipts, extending a stay, and owner tasks (bookings, orders, bills, payments, menu, rooms, staff, photos, QR, PIN, reviews, legal)
- Understands Hinglish ("garam pani milega", "advance kitna") and common typos; answers two questions at once; says honestly when something isn't in the listing instead of guessing
- Knows the context: the property being viewed, the guest's own bill, and the owner's numbers for today
- When opened inside Claude, also uses Claude for free-form questions (Hindi, Hinglish or English)

## Project layout

```
index.html               the whole app (HTML + CSS + JS, single file)
assets/logo/             logo: static, animated, app icon, previews
tools/make_logo.py       generates the static logo SVGs (fontTools)
tools/make_animated_logo.py  generates the animated (day/night, seasons) logo
tools/full_test.py       full A-to-Z test (280 checks; any width; normal page or sandboxed iframe)
tools/e2e_test.py        quick end-to-end test (54 checks)
tools/tara_qa_test.py    Tara question bank (227 questions incl. Hinglish & typos)
```

## Run locally

Open `index.html` in any modern browser. To serve it:

```bash
python3 -m http.server 8080   # then open http://localhost:8080
```

Demo owner PIN for all sample properties: **1234**.

## Test

```bash
pip install playwright pillow
playwright install chromium
python tools/full_test.py 390          # phone, as a normal web page
python tools/full_test.py 1366         # laptop
python tools/full_test.py 390 frame    # inside a sandboxed iframe
python tools/tara_qa_test.py           # Tara's question bank
```

The full test (needs `pdftotext` from poppler for the PDF checks) has 280 checks: every screen at the chosen width (clean text, labelled inputs, named buttons, tap sizes, no sideways scrolling), all 10 sample properties, search and filters, booking with % and fixed advances, the host changing one booking's advance, part-payment requests, UPI payments with UTR, receipts and the PDF bill (opened and read back), orders, cancellations, room and café tabs, group check by phone digits, phone bookings, end-of-day WhatsApp, discounts, finalising and reopening, reviews, the menu editor, house info, Google rating, PIN change, photos, registration, data surviving a reload, the contact form, and Tara. It was run at 360, 390, 768, 1024, 1366 and 1920 px and in the sandboxed iframe.

The quick test covers 54 checks: booking, advance payment (simulated and UPI with UTR, owner verification), owner confirmation, scan and order, order status flow, room and café tabs, room clash, end-of-day WhatsApp, charges, payments, finalising, reviews, Tara (guest and owner), property registration with GPS, photo upload, house info, the menu editor, the QR card, and no sideways scrolling on 13 screens.

## Contact form

The Contact us page (`#contact`, linked from the home page, the owner page, Register and Profile) sends enquiries to support@thikaana.co through FormSubmit (formsubmit.co), with no server of our own. The first message sent from the live site makes FormSubmit email support@thikaana.co an "Activate Form" link: click it once, then every later message arrives straight away. If sending fails, the visitor gets a "Send by email" button with the message already filled in.

## Visitor analytics

The app is ready for Google Analytics 4. Create a free property at analytics.google.com, add a Web data stream for `https://pahaani.thikaana.co`, and its Measurement ID is set in `const GA_ID` in `index.html` (G-STKM55C3P5). It only runs on the live site. It records page views (booking, bill and receipt links are reduced to their page type, without IDs) and these events: `booking_request`, `order_placed`, `qr_tab_opened`, `property_registered`, `pdf_bill`, `pdf_receipt`, `tara_question`. It sends no names, phone numbers or booking IDs. Mention analytics in the privacy policy before launch.

## Going live (to do)

1. **Hosting and database.** Host `index.html` on a domain and move storage (properties, bookings, orders, reviews) to a backend such as Firebase, Supabase or Google Sheets with Apps Script.
2. **Real owner logins** to replace the demo PIN, and keep guest phone numbers visible only to the property that holds the booking.
3. **Payment gateway (optional).** UPI with host verification works today; Razorpay or Cashfree can add automatic confirmation and refunds (needs a backend and KYC).
4. **WhatsApp Business API** (for example Interakt, Gupshup or Twilio) for automatic end-of-day summaries.
5. **AI service for Tara** outside Claude, for free-form answers. The built-in answers already work offline.
6. **Google Places API** to sync Google ratings automatically. For now owners enter their rating by hand.

---
© Pahaani. All rights reserved. Proprietary; not open source.
