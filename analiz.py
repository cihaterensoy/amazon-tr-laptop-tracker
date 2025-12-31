import asyncio
from playwright.async_api import async_playwright
import re
import pandas as pd
import time
import random
from datetime import datetime


async def urunleri_listele():
    data_list = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        base_url = "https://www.amazon.com.tr/s?i=computers&rh=n%3A12601898031&s=popularity-rank&fs=true&page={}"

        for page_no in range(1, 20):
            url = base_url.format(page_no)
            print(f" Sayfa çekiliyor: {page_no}")

            await page.goto(url, timeout=60000)

            # AMAZON ÜRÜN KUTULARI
            product_containers = await page.query_selector_all("div[data-component-type='s-search-result']")

            for product in product_containers:
                urun_verisi = {}

                # ---------------------------------------------------------
                # BAŞLIK VE LINK
                # ---------------------------------------------------------
                a_tag = await product.query_selector("a.a-link-normal.s-line-clamp-4.s-link-style")
                if a_tag:
                    href = await a_tag.get_attribute("href")
                    urun_verisi['Link'] = "https://www.amazon.com.tr" + href if href else "N/A"

                    title_span = await a_tag.query_selector("span")
                    title_text = await title_span.inner_text() if title_span else "N/A"
                    title_lower = title_text.lower()

                    urun_verisi['Baslik'] = title_text

                    # RAM - Sayısal değer olarak kaydet
                    ram_match = re.search(r'(\d+)\s*gb\s*(ram|ddr\d)?', title_lower)
                    if ram_match:
                        urun_verisi['RAM'] = int(ram_match.group(1))
                    else:
                        urun_verisi['RAM'] = 0  # NaN yerine 0

                    # SSD - Sayısal değer olarak kaydet
                    ssd_match = re.search(r'(\d+)\s*(GB|TB)?\s*SSD', title_text, re.IGNORECASE)
                    if ssd_match:
                        ssd_sayi = int(ssd_match.group(1))
                        if ssd_match.group(2) and ssd_match.group(2).upper() == 'TB':
                            ssd_sayi *= 1024  # TB → GB
                        urun_verisi['SSD'] = ssd_sayi
                    else:
                        urun_verisi['SSD'] = 0  # NaN yerine 0

                    # CPU - Geliştirilmiş regex
                    cpu_patterns = [
                        r'intel core i[3579]',
                        r'i[3579]-\d+',
                        r'amd ryzen [3579]',
                        r'ryzen [3579]',
                        r'apple m[1234]',
                        r'm[1234]'
                    ]

                    cpu_value = "N/A"
                    for pattern in cpu_patterns:
                        cpu_match = re.search(pattern, title_lower)
                        if cpu_match:
                            cpu_value = cpu_match.group(0)
                            break

                    urun_verisi['CPU'] = cpu_value

                else:
                    urun_verisi['Baslik'] = "N/A"
                    urun_verisi['Link'] = "N/A"
                    urun_verisi['RAM'] = 0
                    urun_verisi['SSD'] = 0
                    urun_verisi['CPU'] = "N/A"

                # FİYAT
                price_span = await product.query_selector("span.a-price > span.a-offscreen")
                if price_span:
                    price_text = await price_span.inner_text()
                    # TL ve boşlukları kaldır, nokta/virgül düzenle
                    price_text = price_text.replace('TL', '').replace('.', '').replace(',', '.').strip()
                    try:
                        urun_verisi['Fiyat'] = float(price_text)
                    except ValueError:
                        urun_verisi['Fiyat'] = 0  # NaN yerine 0
                else:
                    urun_verisi['Fiyat'] = 0  # NaN yerine 0

                # PUAN - GELİŞTİRİLMİŞ YÖNTEM
                urun_verisi['Puan'] = 0  # Varsayılan değer

                # 1. Yöntem: Rating span'ını bul
                rating_span = await product.query_selector("span.a-icon-alt")
                if rating_span:
                    rating_text = await rating_span.inner_text()
                    print(f" Rating metni: {rating_text}")  # Debug için

                    # "5 yıldız üzerinden 4,9" -> 4.9
                    puan_match = re.search(r'[\d,]+', rating_text)
                    if puan_match:
                        puan_str = puan_match.group().replace(',', '.')
                        try:
                            # Eğer metinde "5 yıldız" geçiyorsa, bu ikinci sayıyı al
                            if '5' in rating_text and len(re.findall(r'[\d,]+', rating_text)) > 1:
                                all_numbers = re.findall(r'[\d,]+', rating_text)
                                puan_str = all_numbers[1].replace(',', '.')
                                urun_verisi['Puan'] = float(puan_str)
                            else:
                                urun_verisi['Puan'] = float(puan_str)
                        except ValueError:
                            urun_verisi['Puan'] = 0

                # 2. Yöntem: Eğer hala puan 0 ise, farklı selector dene
                if urun_verisi['Puan'] == 0:
                    rating_span2 = await product.query_selector("span.a-size-base")
                    if rating_span2:
                        rating_text2 = await rating_span2.inner_text()
                        puan_match2 = re.search(r'^\d[\d,]*$', rating_text2.strip())
                        if puan_match2:
                            puan_str2 = puan_match2.group().replace(',', '.')
                            try:
                                puan_float = float(puan_str2)
                                if 0 <= puan_float <= 5:
                                    urun_verisi['Puan'] = puan_float
                            except ValueError:
                                pass

                # 3. Yöntem: Aria-label içinden puan ara
                if urun_verisi['Puan'] == 0:
                    rating_elements = await product.query_selector_all("[aria-label*='yıldız']")
                    for elem in rating_elements:
                        aria_label = await elem.get_attribute("aria-label")
                        if aria_label:
                            puan_match3 = re.search(r'[\d,]+', aria_label)
                            if puan_match3:
                                puan_str3 = puan_match3.group().replace(',', '.')
                                try:
                                    puan_float = float(puan_str3)
                                    if 0 <= puan_float <= 5:
                                        urun_verisi['Puan'] = puan_float
                                        break
                                except ValueError:
                                    pass

                # 4. Yöntem: Puan yoksa veya 0 ise, farklı bir selector daha dene
                if urun_verisi['Puan'] == 0:
                    # Puanın olduğu diğer olası elementler
                    possible_selectors = [
                        "i.a-icon-star",
                        "span[data-rating]",
                        ".a-star-small",
                        ".a-icon-star-small"
                    ]

                    for selector in possible_selectors:
                        rating_elem = await product.query_selector(selector)
                        if rating_elem:
                            # Elementin class'ına veya diğer attribute'lerine bak
                            class_attr = await rating_elem.get_attribute("class")
                            if class_attr and "a-star-" in class_attr:
                                # Class'tan puanı çıkarmaya çalış
                                star_match = re.search(r'a-star-(\d+)', class_attr)
                                if star_match:
                                    star_value = int(star_match.group(1))
                                    urun_verisi['Puan'] = star_value / 10.0  # 45 -> 4.5
                                    break

                # Sadece geçerli verileri ekle
                if urun_verisi['Baslik'] != "N/A" and urun_verisi['Fiyat'] > 0:
                    data_list.append(urun_verisi)

                    # Debug için puanları yazdır
                    if urun_verisi['Puan'] > 0:
                        print(f" Ürün puanı: {urun_verisi['Puan']} - {urun_verisi['Baslik'][:50]}...")

            await asyncio.sleep(random.uniform(2, 5))  # Amazon'a spam gitmesin

        await browser.close()

    # DataFrame oluştur
    if data_list:
        df = pd.DataFrame(data_list, columns=['Link', 'Baslik', 'Fiyat', 'Puan', 'RAM', 'SSD', 'CPU'])

        # Puan dağılımını kontrol et
        puan_dagilimi = df['Puan'].value_counts().sort_index()
        print(f" Puan Dağılımı: {dict(puan_dagilimi)}")

        # Bugünkü tarihi dosya adına ekle
        bugun = datetime.now().strftime("%d%m%Y")
        dosya_adi = f"amazon_laptoplar_{bugun}.csv"
        df.to_csv(dosya_adi, index=False)

        print(f"✔ Veri çekme tamamlandı. Kaydedilen dosya: {dosya_adi}")
        print(f"✔ Toplam {len(df)} ürün bulundu.")
        print(f"✔ Puan ortalaması: {df['Puan'].mean():.2f}")
        return df
    else:
        print(" Hiç veri bulunamadı.")
        return pd.DataFrame(columns=['Link', 'Baslik', 'Fiyat', 'Puan', 'RAM', 'SSD', 'CPU'])


