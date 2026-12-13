"""Draws the fictional sample documents used in the demo. Each is marked SPECIMEN."""
import pathlib

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = pathlib.Path(__file__).resolve().parents[1] / "sample_docs"
OUT.mkdir(exist_ok=True)


def font(n, bold=False):
    for f in (("arialbd.ttf" if bold else "arial.ttf"), "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default(n)


def page(name, title, lines, blur=0):
    im = Image.new("RGB", (1240, 1000), "white")
    d = ImageDraw.Draw(im)
    d.rectangle((30, 30, 1210, 970), outline="#444", width=3)
    d.text((70, 60), "SPECIMEN - FICTIONAL - FOR DEMO ONLY", font=font(26, True), fill="#b00020")
    d.text((70, 125), title, font=font(42, True), fill="black")
    for n, l in enumerate(lines):
        d.text((70, 220 + n * 62), l, font=font(32), fill="black")
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    im.save(OUT / name)


page("1_photo_id_sunita.png", "Photo Identity Card", ["Name: Sunita Verma", "Address: 14 Gandhi Nagar, Indore, Madhya Pradesh", "ID number: XXXX XXXX 0000", "Valid until: 31-12-2035"])
page("2_turnover_statement_90_lakh.png", "Turnover Statement", ["Name: Sunita Verma", "Business: Sunita Home Pickles", "Financial year 2025-26", "Annual turnover: Rs 90,00,000", "Prepared from the sales register"])
page("3_turnover_statement_2_2_crore.png", "Turnover Statement", ["Name: Sunita Verma", "Business: Sunita Home Pickles", "Financial year 2026-27 (projected)", "Annual turnover: Rs 2,20,00,000", "Prepared from confirmed orders"])
page("4_rent_agreement.png", "Rent Agreement", ["Landlord: Mahesh Rao", "Tenant: Sunita Verma", "Premises: Shed 7, Sanwer Road, Indore, Madhya Pradesh", "Valid until: 31-03-2029"])
page("5_blurred_photo_id.png", "Photo Identity Card", ["Name: Sunita Verma", "Address: 14 Gandhi Nagar, Indore", "Valid until: 31-12-2035"], blur=9)
page("6_expired_photo_id.png", "Photo Identity Card", ["Name: Sunita Verma", "Address: 14 Gandhi Nagar, Indore", "Valid until: 31-12-2022"])
page("7_photo_id_other_person.png", "Photo Identity Card", ["Name: Ramesh Gupta", "Address: 3 Station Road, Bhopal", "Valid until: 31-12-2035"])
