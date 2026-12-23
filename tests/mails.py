"""Made-up mails in the senders' wording: (sender, subject, text). No real person or subscription."""
MAILS = {
    "apple_raise": ("no_reply@email.apple.com", "Your Subscription Price Increase",
        "Subscription Price Increase Minta Music Individual (1 month) New 2 190 HUF — Old 1 990 HUF Starting 19 January 2027 Dear Mária, Thank you"),
    "apple_after": ("no_reply@email.apple.com", "Your invoice from Apple.",
        "Invoice 2027. January 19. Order ID: X Apple Account: minta@example.com Minta Music Individual (Monthly) Renews 2027. February 19. Mária's iPhone 2 190,00 HUF Inclusive of VAT at 27%465,00 HUF"),
    "apple_end": ("no_reply@email.apple.com", "Your Subscription is Expiring",
        "Subscription Expiring Minta360 Minta360+ Minta360 Premium 200GB Annual (1 year) 13 990 HUF/year Dear Mária, The following subscription will expire soon: "
        "Minta360 Premium 200GB Annual (1 year) – 13 990 HUF/year expires on 25 January . To renew or learn more"),
    "apple_app": ("no_reply@email.apple.com", "Your invoice from Apple.", "Invoice BILLED TO App Store Minta Játék In-App Purchase HUF1,490.00 TOTAL HUF1,490.00"),
    "google": ("googleplay-noreply@google.com", "A(z) Minta Tárhely-előfizetésed a következő napon megújul: 2027. febr. 4.",
        "Ez egy emlékeztető arról, hogy a(z) Minta Tárhely (100 GB) szolgáltatáshoz tartozó előfizetésed a Google Playen automatikusan megújul a következő napon: 2027. febr. 4.. "
        "Összegzés Következő kifizetés 6 900 Ft/év Fizetés dátuma 2027. febr. 4. Őrizd meg"),
    "stripe": ("invoice+statements@stripe.com", "Your receipt from Minta AI Ireland, Limited #1111",
        "Minta AI Ireland, Limited Receipt from Minta AI Ireland, Limited €22.86 Paid on January 14, 2027 with - 0000 Receipt #1111 Jan 14–Feb 14, 2027 Minta Pro Qty 1 €18.00 "
        "Subtotal €18.00 Total excluding tax €18.00 VAT - Hungary (27%) €4.86 Total €22.86 Amount paid €22.86"),
    "stripe_promo": ("invoice+statements@stripe.com", "Your receipt from Minta Labs Inc. #2222",
        "Receipt from Minta Labs Inc. $1.27 Paid on January 6, 2027 with - 0000 Receipt #2222 Jan 6, 2027–Feb 6, 2027 Starter (per subscription) Qty 1 $6.00 Subtotal $6.00 "
        "Starter First Month Promo ($5.00 off) -$5.00 Total excluding tax $1.00 VAT - Hungary (27%) $0.27 (€0.25) Total $1.27"),
    "stripe_once": ("invoice+statements@stripe.com", "Your receipt from Minta AI #3333", "Receipt from Minta AI $6.35 Paid on January 7, 2027 Receipt #3333 Prepaid extra usage Qty 1 $5.00 Subtotal $5.00 Total $6.35"),
    "chatgpt": ("noreply@tm.openai.com", "ChatGPT – az új csomagod",
        "Sikeresen előfizettél a ChatGPT Plusra. Az előfizetésed automatikusan megújul ekkor: monthly. Csomag Összeg ChatGPT Plus Subscription $20.00 Adó: $5.40 Összes: $25.40 Fizetési mód"),
    "telekom": ("noreply@telekom.hu", "Telekom számlaértesítő", "Új elektronikus számlád érkezett Otthoni számla Beérkezési határidő 2027.01.29. Számlázott összeg 8 759 Ft Tovább"),
    "telekom_more": ("noreply@telekom.hu", "Telekom számlaértesítő", "Új elektronikus számlád érkezett Otthoni számla Beérkezési határidő 2027.02.26. Számlázott összeg 9 999 Ft Tovább"),
    "alza": ("segito@alza.hu", "Közeleg az AlzaPlus+ tagságod meghosszabbításának időpontja", "7 nap múlva, 2027.01.22. dátummal AlzaPlus+ tagságod automatikusan megújul 1 évvel 5990 Ft-ért."),
    "prime_end": ("prime@amazon.de", "Confirmation of Prime membership change", "Your Prime benefits will end on 12 February 2027 Hello"),
    "tractive": ("noreply@tractive.com", "Your Tractive subscription is now active",
        "Just so you know, your subscription will automatically renew on January 14, 2029. Your payment of Ft 39,600.00 covers the following: Tractive 2-year Premium subscription: Ft 39,600.00 Total: Ft 39,600.00"),
    "zwift": ("membership@zwift.com", "Your Zwift Membership is Confirmed", "Your new membership to Zwift is confirmed. Duration: MONTHLY Cost: Price: 19,99 € Tax Amount: 4,25 € Total: 19,99 € We hope"),
    "zwift_end": ("membership@zwift.com", "Oh no! Your Zwift membership has been canceled", "After multiple failed attempts"),
    "paddle_end": ("help@paddle.com", "Your subscription for MintaJáték has been canceled", "Amount every month HUF 1,899.00"),
    "generic_hu": ("info@mintatv.hu", "Előfizetésed hamarosan megújul", "Az előfizetésed automatikusan megújul 2027. február 1-jén. A havi díj 3 990 Ft."),
    "failed": ("membership@zwift.com", "We couldn't process your Zwift membership", "Your membership will renew monthly for 19,99 €"),
    "newsletter": ("news@example.com", "Confirm Your Subscription", "Yes, I want to subscribe"),
    "shop": ("bolt@example.com", "Számla a rendelésedről", "Összesen 12 990 Ft, 2027.01.20."),
}
