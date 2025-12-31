import streamlit as st
import pandas as pd
import analiz
import veri_tabani_ekleme
import asyncio
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sqlite3
from rapidfuzz import fuzz, process

st.set_page_config(page_title="Amazon Ürün Analizi", layout="wide")

st.title("Amazon Laptop Analiz Dashboard")
st.markdown("Amazon'daki laptop ürünlerinin detaylı analizi ve fiyat takibi")

# Veritabanından veri çekme
def veritabanindan_veri_cek():
    conn = sqlite3.connect("urunler.db")
    df = pd.read_sql_query("SELECT * FROM laptoplar", conn)
    conn.close()

    # Veri temizleme
    df['Fiyat'] = pd.to_numeric(df['Fiyat'], errors='coerce')
    df['Puan'] = pd.to_numeric(df['Puan'], errors='coerce')
    df['RAM'] = pd.to_numeric(df['RAM'], errors='coerce')
    df['SSD'] = pd.to_numeric(df['SSD'], errors='coerce')
    df['Tarih'] = pd.to_datetime(df['Tarih'])

    return df

# CPU gruplandırma fonksiyonu (geliştirilmiş)
def cpu_grupla(cpu_adi):
    if pd.isna(cpu_adi) or cpu_adi == "N/A":
        return "Diğer/Bilinmiyor"

    cpu_adi = str(cpu_adi).lower()

    if 'i3' in cpu_adi:
        return 'Intel Core i3'
    elif 'i5' in cpu_adi:
        return 'Intel Core i5'
    elif 'i7' in cpu_adi:
        return 'Intel Core i7'
    elif 'i9' in cpu_adi:
        return 'Intel Core i9'
    elif 'ryzen 3' in cpu_adi or 'r3' in cpu_adi:
        return 'AMD Ryzen 3'
    elif 'ryzen 5' in cpu_adi or 'r5' in cpu_adi:
        return 'AMD Ryzen 5'
    elif 'ryzen 7' in cpu_adi or 'r7' in cpu_adi:
        return 'AMD Ryzen 7'
    elif 'ryzen 9' in cpu_adi or 'r9' in cpu_adi:
        return 'AMD Ryzen 9'
    elif 'm1' in cpu_adi:
        return 'Apple M1'
    elif 'm2' in cpu_adi:
        return 'Apple M2'
    elif 'm3' in cpu_adi:
        return 'Apple M3'
    elif 'm4' in cpu_adi:
        return 'Apple M4'
    else:
        return "Diğer/Bilinmiyor"

# RAM gruplandırma
def ram_grupla(ram):
    if pd.isna(ram) or ram == 0:
        return "Bilinmiyor"
    ram = int(ram)
    if ram <= 4:
        return "4 GB"
    elif ram <= 8:
        return "8 GB"
    elif ram <= 16:
        return "16 GB"
    elif ram <= 32:
        return "32 GB"
    else:
        return "32+ GB"

# SSD gruplandırma
def ssd_grupla(ssd):
    if pd.isna(ssd) or ssd == 0:
        return "Bilinmiyor"
    ssd = int(ssd)
    if ssd <= 256:
        return "256 GB"
    elif ssd <= 512:
        return "512 GB"
    elif ssd <= 1024:
        return "1 TB"
    elif ssd <= 2048:
        return "2 TB"
    else:
        return "2+ TB"

# Veri temizleme fonksiyonu
def verileri_temizle(df):
    df_clean = df.copy()
    df_clean = df_clean[df_clean['Fiyat'] > 0]  # Fiyatı 0'dan büyük olanlar
    df_clean = df_clean[df_clean['Fiyat'] < 150000]  # Gerçekçi fiyat aralığı
    df_clean['Puan'] = df_clean['Puan'].clip(0, 5)  # Puanı 0-5 arasına sıkıştır
    return df_clean


def benzer_urunleri_bul(df, threshold=85):
    urunler = df['Baslik'].tolist()
    gruplar = {}
    islenenler = set()

    for i, urun1 in enumerate(urunler):
        if i in islenenler:
            continue
        benzer_indeksler = [i]
        for j, urun2 in enumerate(urunler):
            if i != j and j not in islenenler:
                # İki ürün ismi arasındaki benzerlik oranını hesapla
                benzerlik = fuzz.token_sort_ratio(urun1, urun2)
                if benzerlik >= threshold:
                    benzer_indeksler.append(j)
                    islenenler.add(j)

        if len(benzer_indeksler) > 1:
            gruplar[urun1] = benzer_indeksler
            islenenler.add(i)

    return gruplar


# Geliştirilmiş ürün seçerek fiyat değişim analizi - Zaman serisi grafiği
def urun_secerek_fiyat_degisim_analizi(df):
    """Kullanıcının seçtiği ürünün tüm tarihlerdeki fiyat değişimini göster"""
    st.subheader("Ürün Fiyat Değişim Analizi - Zaman Serisi")


    link_baslik_eslesmesi = df.groupby('Link')['Baslik'].last().reset_index()

    if len(link_baslik_eslesmesi) == 0:
        st.warning("Analiz için yeterli veri bulunamadı.")
        return None, None, None

    # Ürün seçimi için dropdown
    urun_secenekleri = [f"{row['Baslik'][:80]}... ({row['Link'][:30]}...)"
                        for _, row in link_baslik_eslesmesi.iterrows()]

    secilen_urun_index = st.selectbox(
        "Fiyat değişimini görmek istediğiniz ürünü seçin:",
        range(len(urun_secenekleri)),
        format_func=lambda x: urun_secenekleri[x]
    )

    if secilen_urun_index is not None:
        secilen_link = link_baslik_eslesmesi.iloc[secilen_urun_index]['Link']
        secilen_baslik = link_baslik_eslesmesi.iloc[secilen_urun_index]['Baslik']

        # Seçilen linke ait tüm verileri al (tarihe göre sıralı)
        urun_verisi = df[df['Link'] == secilen_link].sort_values('Tarih')

        if len(urun_verisi) < 2:
            st.warning("Bu ürün için yeterli günlük veri yok. En az iki gün verisi gereklidir.")
            return None, None, None

        # Fiyat değişim grafiği
        st.markdown(f"**Ürün:** {secilen_baslik}")

        # Metrikler
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            ilk_fiyat = urun_verisi['Fiyat'].iloc[0]
            st.metric("İlk Fiyat", f"{ilk_fiyat:,.0f} TL")

        with col2:
            son_fiyat = urun_verisi['Fiyat'].iloc[-1]
            st.metric("Son Fiyat", f"{son_fiyat:,.0f} TL")
        with col3:
            fiyat_fark = son_fiyat - ilk_fiyat
            st.metric("Toplam Değişim", f"{fiyat_fark:,.0f} TL",
                      delta=f"{fiyat_fark:,.0f} TL")

        with col4:
            fiyat_degisim_yuzde = ((son_fiyat - ilk_fiyat) / ilk_fiyat) * 100
            st.metric("Yüzde Değişim", f"%{fiyat_degisim_yuzde:.1f}")

        # Geliştirilmiş Zaman serisi grafiği
        fig = make_subplots(specs=[[{"secondary_y": False}]])


        fig.add_trace(go.Scatter(
            x=urun_verisi['Tarih'],
            y=urun_verisi['Fiyat'],
            mode='lines+markers+text',
            name='Fiyat',
            line=dict(color='#1f77b4', width=4),
            marker=dict(size=10, color='#1f77b4'),
            text=[f"{x:,.0f}" for x in urun_verisi['Fiyat']],
            textposition="top center",
            textfont=dict(size=10, color='#1f77b4'),
            hovertemplate='<b>%{x|%d.%m.%Y}</b><br>Fiyat: <b>%{y:,.0f} TL</b><extra></extra>'
        ))

        # Minimum ve maksimum fiyatları vurgula
        min_fiyat_idx = urun_verisi['Fiyat'].idxmin()
        max_fiyat_idx = urun_verisi['Fiyat'].idxmax()

        # Minimum fiyat noktası
        fig.add_trace(go.Scatter(
            x=[urun_verisi.loc[min_fiyat_idx, 'Tarih']],
            y=[urun_verisi.loc[min_fiyat_idx, 'Fiyat']],
            mode='markers+text',
            name='En Düşük',
            marker=dict(size=15, color='green', symbol='star'),
            text=[f"Min: {urun_verisi.loc[min_fiyat_idx, 'Fiyat']:,.0f} TL"],
            textposition="bottom center",
            textfont=dict(size=12, color='green'),
            hovertemplate='<b>EN DÜŞÜK</b><br>%{x|%d.%m.%Y}<br>Fiyat: <b>%{y:,.0f} TL</b><extra></extra>'
        ))

        # Maksimum fiyat noktası
        fig.add_trace(go.Scatter(
            x=[urun_verisi.loc[max_fiyat_idx, 'Tarih']],
            y=[urun_verisi.loc[max_fiyat_idx, 'Fiyat']],
            mode='markers+text',
            name='En Yüksek',
            marker=dict(size=15, color='red', symbol='star'),
            text=[f"Max: {urun_verisi.loc[max_fiyat_idx, 'Fiyat']:,.0f} TL"],
            textposition="top center",
            textfont=dict(size=12, color='red'),
            hovertemplate='<b>EN YÜKSEK</b><br>%{x|%d.%m.%Y}<br>Fiyat: <b>%{y:,.0f} TL</b><extra></extra>'
        ))

        # Ortalama fiyat çizgisi
        ortalama_fiyat = urun_verisi['Fiyat'].mean()
        fig.add_hline(
            y=ortalama_fiyat,
            line_dash="dash",
            line_color="orange",
            annotation_text=f"Ortalama: {ortalama_fiyat:,.0f} TL",
            annotation_position="bottom right"
        )

        fig.update_layout(
            title=dict(
                text=f"Fiyat Değişim Grafiği<br><sub>{secilen_baslik[:80]}...</sub>",
                x=0.5,
                xanchor='center'
            ),
            xaxis_title="Tarih",
            yaxis_title="Fiyat (TL)",
            height=600,
            hovermode='x unified',
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            ),
            plot_bgcolor='rgba(240,240,240,0.1)'
        )

        fig.update_xaxes(
            tickformat="%d.%m.%Y",
            tickangle=45,
            gridcolor='lightgray'
        )

        fig.update_yaxes(
            tickformat=",.0f",
            gridcolor='lightgray',
            # Y eksenini fiyat aralığına göre optimize et
            range=[urun_verisi['Fiyat'].min() * 0.95, urun_verisi['Fiyat'].max() * 1.05]
        )

        st.plotly_chart(fig, use_container_width=True)

        # Günlük değişim grafiği
        st.subheader("Günlük Fiyat Değişimleri")

        degisim_verisi = urun_verisi.copy()
        degisim_verisi['Gunluk_Degisim'] = degisim_verisi['Fiyat'].diff()
        degisim_verisi['Gunluk_Degisim_Yuzde'] = (degisim_verisi['Gunluk_Degisim'] / degisim_verisi['Fiyat'].shift(
            1)) * 100

        # İlk gün için NaN değerleri temizle
        degisim_verisi = degisim_verisi.dropna(subset=['Gunluk_Degisim'])

        if len(degisim_verisi) > 0:
            # Günlük değişim grafiği
            fig2 = go.Figure()

            # Çubuk grafik - yeşil artış, kırmızı düşüş
            colors = ['green' if x >= 0 else 'red' for x in degisim_verisi['Gunluk_Degisim']]

            fig2.add_trace(go.Bar(
                x=degisim_verisi['Tarih'],
                y=degisim_verisi['Gunluk_Degisim'],
                name='Günlük Değişim',
                marker_color=colors,
                text=[f"{x:+.0f} TL<br>({y:+.1f}%)" for x, y in zip(
                    degisim_verisi['Gunluk_Degisim'],
                    degisim_verisi['Gunluk_Degisim_Yuzde']
                )],
                textposition='auto',
                hovertemplate='<b>%{x|%d.%m.%Y}</b><br>Değişim: %{y:+,.0f} TL<br>Yüzde: %{customdata:.1f}%<extra></extra>',
                customdata=degisim_verisi['Gunluk_Degisim_Yuzde']
            ))

            fig2.update_layout(
                title="Günlük Fiyat Değişimleri (TL)",
                xaxis_title="Tarih",
                yaxis_title="Fiyat Değişimi (TL)",
                height=400,
                showlegend=False
            )

            fig2.update_xaxes(tickformat="%d.%m.%Y", tickangle=45)
            st.plotly_chart(fig2, use_container_width=True)

            # İstatistikler
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                max_artis = degisim_verisi['Gunluk_Degisim'].max()
                max_artis_tarih = degisim_verisi.loc[degisim_verisi['Gunluk_Degisim'].idxmax(), 'Tarih']
                st.metric("En Fazla Artış",
                          f"{max_artis:+,.0f} TL",
                          delta=f"{pd.Timestamp(max_artis_tarih).strftime('%d.%m.%Y')}")

            with col2:
                max_dusus = degisim_verisi['Gunluk_Degisim'].min()
                max_dusus_tarih = degisim_verisi.loc[degisim_verisi['Gunluk_Degisim'].idxmin(), 'Tarih']
                st.metric("En Fazla Düşüş",
                          f"{max_dusus:+,.0f} TL",
                          delta=f"{pd.Timestamp(max_dusus_tarih).strftime('%d.%m.%Y')}")

            with col3:
                ortalama_degisim = degisim_verisi['Gunluk_Degisim'].mean()
                st.metric("Ortalama Günlük Değişim", f"{ortalama_degisim:+,.0f} TL")

            with col4:
                degisim_sayisi = len(degisim_verisi)
                artis_sayisi = len(degisim_verisi[degisim_verisi['Gunluk_Degisim'] > 0])
                st.metric("Artış/Gün Oranı", f"%{(artis_sayisi / degisim_sayisi) * 100:.1f}")

        # Detaylı tablo
        with st.expander("Detaylı Fiyat Geçmişi", expanded=False):
            # Tabloyu formatla
            tablo_verisi = urun_verisi[['Tarih', 'Fiyat', 'RAM', 'SSD', 'CPU', 'Puan']].copy()
            tablo_verisi['Tarih'] = tablo_verisi['Tarih'].dt.strftime('%d.%m.%Y')
            tablo_verisi['Fiyat'] = tablo_verisi['Fiyat'].apply(lambda x: f"{x:,.0f} TL")
            tablo_verisi['RAM'] = tablo_verisi['RAM'].apply(lambda x: f"{x} GB" if pd.notna(x) else "N/A")
            tablo_verisi['SSD'] = tablo_verisi['SSD'].apply(lambda x: f"{x} GB" if pd.notna(x) else "N/A")

            st.dataframe(
                tablo_verisi,
                use_container_width=True,
                hide_index=True
            )

        return urun_verisi, secilen_baslik, secilen_link

    return None, None, None

    # Ürün seçimi için dropdown
    urun_listesi = birlesik_veri['Baslik_son'].tolist()

    if urun_listesi:
        secilen_urun = st.selectbox(
            "Fiyat değişimini görmek istediğiniz ürünü seçin:",
            urun_listesi
        )

        # Seçilen ürünün verilerini al
        secilen_veri = birlesik_veri[birlesik_veri['Baslik_son'] == secilen_urun].iloc[0]

        # Fiyat değişimini hesapla
        fiyat_fark = secilen_veri['Fiyat_son'] - secilen_veri['Fiyat_onceki']
        fiyat_degisim_yuzde = (fiyat_fark / secilen_veri['Fiyat_onceki']) * 100

        # Sonuçları göster
        st.markdown(f"**Seçilen Ürün:** {secilen_urun}")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(
                f"{pd.Timestamp(baslangic_tarihi).strftime('%d.%m.%Y')} Fiyatı",
                f"{secilen_veri['Fiyat_onceki']:,.0f} TL"
            )
        with col2:
            st.metric(
                f"{pd.Timestamp(bitis_tarihi).strftime('%d.%m.%Y')} Fiyatı",
                f"{secilen_veri['Fiyat_son']:,.0f} TL"
            )
        with col3:
            st.metric(
                "Değişim",
                f"%{fiyat_degisim_yuzde:.1f}",
                delta=f"{fiyat_fark:,.0f} TL"
            )

        # Ürün detayları
        st.markdown("**Ürün Detayları:**")
        detay_col1, detay_col2, detay_col3, detay_col4 = st.columns(4)
        with detay_col1:
            st.write(f"**RAM:** {secilen_veri['RAM_son']} GB")
        with detay_col2:
            st.write(f"**SSD:** {secilen_veri['SSD_son']} GB")
        with detay_col3:
            st.write(f"**İşlemci:** {secilen_veri['CPU_son']}")
        with detay_col4:
            st.write(f"**Puan:** {secilen_veri['Puan_son']}")

        # Linki göster
        st.markdown(f"**Ürün Linki:** [Amazon Sayfası]({secilen_veri['Link']})")

    return birlesik_veri, baslangic_tarihi, bitis_tarihi

# Renk paleti
renk_skalasi = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']

# Ana içerik
col1, col2 = st.columns([3, 1])
with col1:
    if st.button("Analizi Güncelle", type="primary"):
        with st.spinner("Amazon'dan güncel veriler çekiliyor..."):
            try:
                analiz_sonucu = asyncio.run(analiz.urunleri_listele())
                st.success("Analiz tamamlandı!")

                # Veritabanı işlemleri
                veri_tabani_ekleme.tablo_olustur_once()
                veri_tabani_ekleme.veri_ekle(analiz_sonucu)
                st.rerun()

            except Exception as e:
                st.error(f"Hata oluştu: {e}")

# Dashboard bölümü
st.markdown("---")

# Veritabanından verileri çek
df = veritabanindan_veri_cek()

if len(df) == 0:
    st.info("Henüz veri yok. Lütfen 'Analizi Güncelle' butonuna tıklayın.")
else:
    # Veri işleme
    df = verileri_temizle(df)
    df['CPU_Grup'] = df['CPU'].apply(cpu_grupla)
    df['RAM_Grup'] = df['RAM'].apply(ram_grupla)
    df['SSD_Grup'] = df['SSD'].apply(ssd_grupla)

    # Son günün verileri
    son_tarih = df['Tarih'].max()
    son_veriler = df[df['Tarih'] == son_tarih]

    st.header(f"Genel Bakış - {pd.Timestamp(son_tarih).strftime('%d.%m.%Y')}")

    # Metrikler
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        ortalama_fiyat = son_veriler['Fiyat'].mean()
        st.metric("Ortalama Fiyat", f"{ortalama_fiyat:,.0f} TL")

    with col2:
        medyan_fiyat = son_veriler['Fiyat'].median()
        st.metric("Medyan Fiyat", f"{medyan_fiyat:,.0f} TL")

    with col3:
        toplam_urun = len(son_veriler)
        st.metric("Toplam Ürün", toplam_urun)

    with col4:
        st.metric("En Yüksek Fiyat", f"{son_veriler['Fiyat'].max():,.0f} TL")

    # Ana Grafikler - 1. Satır
    st.markdown("---")
    st.subheader("Donanım Özelliklerine Göre Fiyat Analizleri")

    col1, col2 = st.columns(2)

    with col1:
        # CPU Gruplarına Göre Fiyat Dağılımı
        st.markdown("**İşlemci Gruplarına Göre Fiyat Karşılaştırması**")

        if len(son_veriler) > 0:
            cpu_fiyat = son_veriler.groupby('CPU_Grup').agg({
                'Fiyat': ['mean', 'count']
            }).round(0)
            cpu_fiyat.columns = ['Ortalama_Fiyat', 'Urun_Sayisi']
            cpu_fiyat = cpu_fiyat.reset_index()
            cpu_fiyat = cpu_fiyat[cpu_fiyat['Urun_Sayisi'] > 0]

            fig = px.bar(
                cpu_fiyat,
                x='CPU_Grup',
                y='Ortalama_Fiyat',
                color='Urun_Sayisi',
                text='Ortalama_Fiyat',
                title="İşlemci Gruplarına Göre Ortalama Fiyatlar",
                color_continuous_scale="Viridis",
                hover_data=['Urun_Sayisi']
            )
            fig.update_layout(
                xaxis_title="İşlemci Grubu",
                yaxis_title="Ortalama Fiyat (TL)",
                height=400
            )
            fig.update_traces(texttemplate='%{text:.0f} TL', textposition='outside')
            fig.update_xaxes(tickangle=45)
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        # RAM Gruplarına Göre Fiyat Dağılımı
        st.markdown("**RAM Kapasitesine Göre Fiyat Karşılaştırması**")

        if len(son_veriler) > 0:
            ram_fiyat = son_veriler.groupby('RAM_Grup').agg({
                'Fiyat': ['mean', 'count']
            }).round(0)
            ram_fiyat.columns = ['Ortalama_Fiyat', 'Urun_Sayisi']
            ram_fiyat = ram_fiyat.reset_index()
            ram_fiyat = ram_fiyat[ram_fiyat['Urun_Sayisi'] > 0]

            fig = px.bar(
                ram_fiyat,
                x='RAM_Grup',
                y='Ortalama_Fiyat',
                color='Urun_Sayisi',
                text='Ortalama_Fiyat',
                title="RAM Gruplarına Göre Ortalama Fiyatlar",
                color_continuous_scale="Blues",
                hover_data=['Urun_Sayisi']
            )
            fig.update_layout(
                xaxis_title="RAM Grubu",
                yaxis_title="Ortalama Fiyat (TL)",
                height=400
            )
            fig.update_traces(texttemplate='%{text:.0f} TL', textposition='outside')
            st.plotly_chart(fig, use_container_width=True)

    # 2. Satır Grafikler
    col1, col2 = st.columns(2)

    with col1:
        # SSD Gruplarına Göre Fiyat Dağılımı
        st.markdown("**SSD Kapasitesine Göre Fiyat Karşılaştırması**")

        if len(son_veriler) > 0:
            ssd_fiyat = son_veriler.groupby('SSD_Grup').agg({
                'Fiyat': ['mean', 'count']
            }).round(0)
            ssd_fiyat.columns = ['Ortalama_Fiyat', 'Urun_Sayisi']
            ssd_fiyat = ssd_fiyat.reset_index()
            ssd_fiyat = ssd_fiyat[ssd_fiyat['Urun_Sayisi'] > 0]

            fig = px.bar(
                ssd_fiyat,
                x='SSD_Grup',
                y='Ortalama_Fiyat',
                color='Urun_Sayisi',
                text='Ortalama_Fiyat',
                title="SSD Gruplarına Göre Ortalama Fiyatlar",
                color_continuous_scale="Greens",
                hover_data=['Urun_Sayisi']
            )
            fig.update_layout(
                xaxis_title="SSD Grubu",
                yaxis_title="Ortalama Fiyat (TL)",
                height=400
            )
            fig.update_traces(texttemplate='%{text:.0f} TL', textposition='outside')
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        # CPU ve RAM Kombinasyonlarına Göre Isı Haritası
        st.markdown("**İşlemci ve RAM Kombinasyonları - Fiyat İlişkisi**")

        heatmap_data = son_veriler.groupby(['CPU_Grup', 'RAM_Grup'])['Fiyat'].mean().unstack(fill_value=0)

        if not heatmap_data.empty and len(heatmap_data) > 1:
            fig = px.imshow(
                heatmap_data,
                title="İşlemci ve RAM'e Göre Ortalama Fiyat Isı Haritası",
                color_continuous_scale="Viridis",
                aspect="auto"
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Isı haritası için yeterli veri bulunamadı.")

    # Geliştirilmiş Ürün Seçerek Fiyat Değişim Analizi
    st.markdown("---")
    birlesik_veri, baslangic_tarihi, bitis_tarihi = urun_secerek_fiyat_degisim_analizi(df)

    # Benzer Ürün Karşılaştırması
    st.markdown("---")
    st.subheader("Benzer Ürün Karşılaştırması")

    # Benzerlik eşiği slider'ı
    benzerlik_esigi = st.slider(
        "Benzerlik Eşiği (%)",
        min_value=70,
        max_value=95,
        value=85,
        help="İki ürünün benzer kabul edilmesi için gereken minimum benzerlik yüzdesi"
    )

    if st.button("Benzer Ürünleri Tespit Et"):
        with st.spinner("Benzer ürünler analiz ediliyor..."):
            benzer_gruplar = benzer_urunleri_bul(son_veriler, benzerlik_esigi)

            if benzer_gruplar:
                st.success(f"{len(benzer_gruplar)} benzer ürün grubu bulundu!")

                for ana_urun, benzer_indeksler in list(benzer_gruplar.items())[:10]:  # İlk 10 grubu göster
                    with st.expander(f"Benzer Ürün Grubu: {ana_urun[:80]}...", expanded=False):
                        benzer_urunler = son_veriler.iloc[benzer_indeksler]

                        # Fiyat karşılaştırması - Linkleri de ekleyelim
                        st.markdown(f"**Fiyat Karşılaştırması ({len(benzer_urunler)} ürün)**")

                        for idx, urun in benzer_urunler.iterrows():
                            col1, col2, col3, col4, col5 = st.columns([3, 1, 1, 1, 2])
                            with col1:
                                st.write(f"{urun['Baslik'][:100]}...")
                            with col2:
                                st.write(f"{urun['Fiyat']:,.0f} TL")
                            with col3:
                                st.write(f"{urun['RAM']} GB RAM")
                            with col4:
                                st.write(f"Puan: {urun['Puan']}")
                            with col5:
                                # Linki kısaltıp gösterelim ve tıklanabilir yapalım
                                st.markdown(f"[Ürün Linki]({urun['Link']})", help=urun['Link'])

                        # Fiyat istatistikleri
                        min_fiyat = benzer_urunler['Fiyat'].min()
                        max_fiyat = benzer_urunler['Fiyat'].max()
                        ortalama_fiyat = benzer_urunler['Fiyat'].mean()
                        farkli_link_sayisi = benzer_urunler['Link'].nunique()

                        st.markdown(
                            f"**Fiyat İstatistikleri:** En düşük: {min_fiyat:,.0f} TL | En yüksek: {max_fiyat:,.0f} TL | Ortalama: {ortalama_fiyat:,.0f} TL")
                        st.markdown(f"**Fiyat Farkı:** {max_fiyat - min_fiyat:,.0f} TL")
                        st.markdown(f"**Farklı Satıcı/Link Sayısı:** {farkli_link_sayisi}")

                        st.markdown("---")
            else:
                st.warning("Belirtilen benzerlik eşiğinde benzer ürün grubu bulunamadı.")

    # Donanım Dağılımı
    st.markdown("---")
    st.subheader("Donanım Özellikleri Dağılımı")

    col1, col2 = st.columns(2)

    with col1:
        # CPU Dağılımı
        st.markdown("**İşlemci Dağılımı**")
        cpu_dagilim = son_veriler['CPU_Grup'].value_counts()
        fig = px.pie(
            values=cpu_dagilim.values,
            names=cpu_dagilim.index,
            title="İşlemci Grupları Dağılımı",
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # RAM Dağılımı
        st.markdown("**RAM Dağılımı**")
        ram_dagilim = son_veriler['RAM_Grup'].value_counts()
        fig = px.pie(
            values=ram_dagilim.values,
            names=ram_dagilim.index,
            title="RAM Grupları Dağılımı",
            color_discrete_sequence=px.colors.sequential.Blues
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    # Detaylı Veri Tablosu
    st.markdown("---")
    st.subheader("Detaylı Ürün Listesi")

    # Filtreleme seçenekleri
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        min_fiyat, max_fiyat = st.slider(
            "Fiyat Aralığı (TL)",
            min_value=int(son_veriler['Fiyat'].min()),
            max_value=int(son_veriler['Fiyat'].max()),
            value=(int(son_veriler['Fiyat'].min()), int(son_veriler['Fiyat'].max()))
        )

    with col2:
        min_ram = st.slider("Minimum RAM (GB)", 0, 64, 0, 4)

    with col3:
        min_ssd = st.slider("Minimum SSD (GB)", 0, 4000, 0, 128)

    with col4:
        cpu_secim = st.multiselect(
            "İşlemci Seçenekleri",
            options=sorted(son_veriler['CPU_Grup'].unique()),
            default=sorted(son_veriler['CPU_Grup'].unique())
        )

    # Filtreleme uygula
    filtreli_veri = son_veriler[
        (son_veriler['Fiyat'] >= min_fiyat) &
        (son_veriler['Fiyat'] <= max_fiyat) &
        (son_veriler['RAM'] >= min_ram) &
        (son_veriler['SSD'] >= min_ssd) &
        (son_veriler['CPU_Grup'].isin(cpu_secim))
        ]

    # Görüntülenecek sütunlar - Link'i de ekleyelim
    gosterilecek_sutunlar = ['Baslik', 'Fiyat', 'RAM', 'SSD', 'CPU_Grup', 'Puan', 'Link']

    # DataFrame'i link sütunu ile birlikte göster
    st.dataframe(
        filtreli_veri[gosterilecek_sutunlar],
        use_container_width=True,
        height=400
    )

    # İndirme butonu
    csv = filtreli_veri[gosterilecek_sutunlar].to_csv(index=False)
    st.download_button(
        label="CSV Olarak İndir",
        data=csv,
        file_name=f"amazon_laptop_analiz_{pd.Timestamp(son_tarih).strftime('%d%m%Y')}.csv",
        mime="text/csv",
        type="primary"
    )
