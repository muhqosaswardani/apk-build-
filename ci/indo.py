import pathlib,re
D={"1. Pairing Key (Mi Fitness)":"1. Kunci Band (Mi Fitness)","2. BLE Connection":"2. Sambungan Bluetooth","Apps":"Aplikasi","Auth SPP":"Verifikasi Band","Band orientation":"Arah layar band","Battery":"Baterai","Connect":"Sambungkan","Connected":"Tersambung","Dark Mode":"Mode Gelap","Disconnect":"Putuskan","Disconnected":"Terputus","Display":"Layar","Google Maps Mode":"Mode Google Maps","HUD without route":"Tampilan tanpa rute","How to connect":"Cara menyambungkan","Install / Update RPK":"Pasang aplikasi di band","Install RPK":"Pasang aplikasi di band","Install Watchface":"Pasang tampilan jam","Landscape":"Mendatar","Portrait":"Tegak","No activity yet.":"Belum ada aktivitas.","No device configured":"Belum ada band","Paste 32-hex authKey or Mi Fitness log":"Tempel authKey atau log Mi Fitness","Read distance &amp; turns from GMaps notifications":"Baca jarak dan belokan dari notifikasi Google Maps","Recent activity":"Aktivitas terakhir","Scan Mi Band 9":"Cari Mi Band","Send HUD":"Kirim tampilan","Send Map":"Kirim peta","Settings":"Pengaturan","Simulate":"Simulasi","Speed &amp; heading without active route":"Kecepatan dan arah tanpa rute","Status: Disconnected":"Status: Terputus","Use dark theme across the app":"Pakai tema gelap","Validate":"Periksa kunci","Xiaomi Smart Band 9":"Xiaomi Smart Band 10","· Mi Band 9":"· Mi Band 10","· Rute &amp; Band":"· Rute &amp; Band","Route &amp; Band":"Rute &amp; Band","Navigate":"Navigasi","Bike":"Sepeda","Car":"Mobil","Walk":"Jalan kaki","Current location":"Lokasi saat ini","Destination...":"Tujuan...","Band Preview":"Pratinjau band","Stop":"Berhenti","Refresh Frame":"Segarkan","Send Test":"Kirim tes"}
n=0
for f in pathlib.Path('navil/android/app/src/main/res').rglob('*.xml'):
    s=f.read_text()
    def r(m):
        global n
        if m[2] in D: n+=1; return m[1]+D[m[2]]+m[3]
        return m[0]
    t=re.sub(r'((?:android:(?:text|hint|title)|app:title)=")([^"]*)(")',r,s)
    t=re.sub(r'(<string name="[^"]+">)([^<]*)(</string>)',r,t)
    f.write_text(t)
print("diterjemahkan:",n)
