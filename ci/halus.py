import pathlib, re
base = pathlib.Path('navil/android/app/src/main/java/com/bandnav/android')
def edit(name, pairs):
    p = base / name
    s = p.read_text()
    for a, b in pairs:
        assert a in s, (name, a)
        s = s.replace(a, b)
    p.write_text(s)

# Simulasi: gerak tiap 100 ms, rute demo juga digeser sedikit-sedikit.
edit('service/NavigationRepository.kt', [
    ('SIMULATION_TICK_MS = 1_200L', 'SIMULATION_TICK_MS = 100L'),
    ('if (isDemo) {', 'if (false) {'),
    ('                _isSimulating.value = false\n            }\n        }\n    }',
     '''                if (isDemo && isActive) startSimulation(scope) else _isSimulating.value = false
            }
        }
    }'''),
])
# Rute demo sebelumnya masih tersimpan saat diulang, jadi tandai lewat nama kelas.
p = base / 'service/NavigationRepository.kt'
s = p.read_text()
s = s.replace('val isDemo = existingRoute == null', 'val isDemo = existingRoute == null || existingRoute === demoRoute')
s = s.replace('buildDemoRoute(_state.value.location ?: GeoCoord(-6.9175, 107.6191))',
              'buildDemoRoute(_state.value.location ?: GeoCoord(-6.9175, 107.6191)).also { demoRoute = it }')
s = s.replace('    fun startSimulation(', '    private var demoRoute: RouteData? = null\n\n    fun startSimulation(', 1)
p.write_text(s)

# Peta HP: penanda dan kamera meluncur, garis rute tidak dibuat ulang tiap gerak.
f = base / 'ui/NavigationFragment.kt'
s = f.read_text()
a = s.index('        state.location?.let { loc ->\n            if (!centeredOnce')
b = s.index('        val routeDest = ', a)
s = s[:a] + s[b:]
s = s.replace('        updateRouteOverlay(state)\n    }', '        glide(state)\n    }', 1)
s = s.replace('    private fun updateRouteOverlay(state: NavUiState) {', '''    private var glider: android.animation.ValueAnimator? = null
    private var shown: GeoCoord? = null
    private var shownHeading = 0f
    private var lastMoveMs = 0L
    private var drawnRoute: Any? = null

    private fun glide(state: NavUiState) {
        glider?.cancel()
        val to = state.location ?: return updateRouteOverlay(state)
        val from = shown ?: to
        val fromHeading = shownHeading
        val turn = ((state.headingDegrees - fromHeading + 540f) % 360f) - 180f
        val now = android.os.SystemClock.elapsedRealtime()
        val ms = (now - lastMoveMs).coerceIn(80L, 1000L)
        lastMoveMs = now
        glider = android.animation.ValueAnimator.ofFloat(0f, 1f).apply {
            duration = ms
            interpolator = android.view.animation.LinearInterpolator()
            addUpdateListener {
                val t = it.animatedValue as Float
                val here = GeoCoord(
                    from.latitude + (to.latitude - from.latitude) * t,
                    from.longitude + (to.longitude - from.longitude) * t
                )
                shown = here
                shownHeading = fromHeading + turn * t
                val b = _binding ?: return@addUpdateListener
                if (!centeredOnce || state.isNavigating) {
                    b.mapView.controller.setCenter(GeoPoint(here.latitude, here.longitude))
                    centeredOnce = true
                }
                updateRouteOverlay(state.copy(location = here, headingDegrees = shownHeading))
            }
            start()
        }
    }

    private fun updateRouteOverlay(state: NavUiState) {''', 1)
s = s.replace('listOfNotNull(routeOverlay, markersOverlay).forEach { overlays.remove(it) }', '''markersOverlay?.let { overlays.remove(it) }
        val newRoute = drawnRoute !== state.activeRoute || (routeOverlay != null && routeOverlay !in overlays)
        if (newRoute) routeOverlay?.let { overlays.remove(it) }''', 1)
s = s.replace('routeOverlay = geometry.takeIf { it.size > 1 }?.let { points ->', 'if (newRoute) routeOverlay = geometry.takeIf { it.size > 1 }?.let { points ->', 1)
s = s.replace('markersOverlay = RouteMarkersOverlay(', 'drawnRoute = state.activeRoute\n        markersOverlay = RouteMarkersOverlay(', 1)
s = s.replace('"Stop Sim" else "Simulate"', '"Hentikan" else "Simulasi"').replace('"Rerouting... · ', '"Cari rute ulang... · ')
# Peta baru dibuat saat layar dibuka: paksa gambar ulang garis rute.
s = s.replace('        _binding = null', '        glider?.cancel()\n        drawnRoute = null\n        routeOverlay = null\n        markersOverlay = null\n        _binding = null', 1)
f.write_text(s)

# Kirim ke band lebih sering, jeda buatan diperkecil (SPP sudah punya kendali alir).
edit('BandConstants.kt', [('STREAM_INTERVAL_MS = 1_500L', 'STREAM_INTERVAL_MS = 500L'),
    ('VIBRATE_LONG_METERS = 30.0', 'VIBRATE_LONG_METERS = 25.0'),
    ('MAP_REFRESH_METERS = 25f', 'MAP_REFRESH_METERS = 10f'),
    ('MAP_REFRESH_HEADING_DEGREES = 15f', 'MAP_REFRESH_HEADING_DEGREES = 8f')])
edit('service/MiBandNavStreamer.kt', [('Thread.sleep(140)', 'Thread.sleep(40)'),
    ('Thread.sleep(110)', 'Thread.sleep(25)'), ('Thread.sleep(220)', 'Thread.sleep(80)')])

# Teks antarmuka.
for k in base.rglob('ui/*.kt'):
    t = k.read_text()
    for a, b in {'"Install / Update RPK"': '"Pasang aplikasi band"', '"Installing RPK..."': '"Memasang..."', '192x490': '212x520'}.items():
        t = t.replace(a, b)
    k.write_text(t)
for k in pathlib.Path('navil/android/app/src/main/res').rglob('*.xml'):
    k.write_text(k.read_text().replace('192x490', '212x520'))

# ===== Fase 2-4 =====
import base64
assets = pathlib.Path('navil/android/app/src/main/assets')
res = pathlib.Path('navil/android/app/src/main/res')

def editf(p, pairs):
    s = p.read_text()
    for a, b in pairs:
        assert a in s, (str(p), a)
        s = s.replace(a, b)
    p.write_text(s)

# Data tambahan untuk band: sisa jarak, jam tiba, mode tampilan.
(base / 'service/BandExtras.kt').write_text('''package com.bandnav.android.service

object BandExtras {
    @Volatile var remain: String = ""
    @Volatile var eta: String = ""
    @Volatile var view: String = "map"
}
''')
edit('service/MiBandNavStreamer.kt', [('.put("orientation", orientation)', '''.put("orientation", orientation)
                .put("remain", BandExtras.remain)
                .put("eta", BandExtras.eta)
                .put("view", BandExtras.view)''')])
edit('service/BandPreferences.kt', [('    var googleMapsBridge: Boolean', '''    var mapOnBand: Boolean
        get() = prefs.getBoolean("map_on_band", true)
        set(value) = prefs.edit().putBoolean("map_on_band", value).apply()

    var googleMapsBridge: Boolean''')])

edit('BandNavApplication.kt', [
    ('                if (useGoogleMaps) {\n', '''                BandExtras.view = if (preferences.mapOnBand) "map" else "arrow"
                if (!preferences.mapOnBand) darkMapPolicy.reset()
                val route = state.activeRoute
                if (!useGoogleMaps && route != null && step != null) {
                    val i = route.steps.indexOfFirst { it.endCoord == step.endCoord }.coerceAtLeast(0)
                    val left = step.distanceMeters + route.steps.drop(i).sumOf { it.distanceMeters }
                    val part = if (route.totalDistanceMeters > 0) (left / route.totalDistanceMeters).coerceIn(0.0, 1.0) else 0.0
                    val arrive = System.currentTimeMillis() + (route.totalDurationSeconds * part * 1000).toLong()
                    BandExtras.remain = com.bandnav.android.model.formatDistanceMeters(left)
                    BandExtras.eta = java.text.SimpleDateFormat("HH:mm", java.util.Locale.US).format(java.util.Date(arrive))
                } else {
                    BandExtras.remain = ""
                    BandExtras.eta = ""
                }

                if (useGoogleMaps) {
'''),
    ('if (vibMode != "long") mapSent = sendMap()', 'if (vibMode != "long" && preferences.mapOnBand) mapSent = sendMap()'),
    # Mode Google Maps: tampilkan juga peta posisi (tanpa garis rute).
    ('''                        if (serviceRunning) {
                            NavilForegroundService.updateText(this@BandNavApplication, "GMaps''', '''                        if (vibMode != "long" && preferences.mapOnBand) {
                            mapSent = sendDarkMapIfNeeded(state.location, state.headingDegrees, null, ext.maneuver.name, preferences.bandOrientation)
                        }
                        if (serviceRunning) {
                            NavilForegroundService.updateText(this@BandNavApplication, "GMaps'''),
    ('        startAppScopedBandStream()\n    }', '''        MapFrameRenderer.tileDir = java.io.File(cacheDir, "peta")
        startAppScopedBandStream()
    }'''),
])
p = base / 'BandNavApplication.kt'
s = p.read_text()
if 'import com.bandnav.android.service.BandExtras' not in s:
    p.write_text(s.replace('\nimport ', '\nimport com.bandnav.android.service.BandExtras\nimport ', 1))

# Peta band: OpenStreetMap saja, cache di HP, lebar 212.
p = base / 'service/MapFrameRenderer.kt'
s = p.read_text()
a = s.index('                val googleDark = fetchGoogleDarkTile(')
b = s.index('        canvas.restore()', a)
s = s[:a] + '''                val osmTile = fetchTile(zoom, wrappedX, ty) ?: continue
                canvas.drawBitmap(osmTile, left, top, fallbackDarkPaint)
            }
        }
''' + s[b:]
a = s.index('    private fun fetchGoogleDarkTile(')
b = s.index('    /** Serves from cache even when offline', a)
s = s[:a] + '''    @Volatile var tileDir: java.io.File? = null

    private fun fetchTile(z: Int, x: Int, y: Int): Bitmap? =
        cachedTile("$z/$x/$y", "https://tile.openstreetmap.org/$z/$x/$y.png", timeoutMs = 5_000)

''' + s[b:]
for a, b in [
    ('private const val BAND_WIDTH = 192', 'private const val BAND_WIDTH = 212'),
    ('val anchorY = if (landscape) 132f else 236f', 'val anchorY = if (landscape) 132f else 220f'),
    ('        tileCache[key]?.let { return it }\n', '''        tileCache[key]?.let { return it }
        val file = tileDir?.let { java.io.File(it, key.replace('/', '_') + ".png") }
        if (file != null && file.exists() && System.currentTimeMillis() - file.lastModified() < 7L * 86_400_000L) {
            BitmapFactory.decodeFile(file.path)?.let { tileCache[key] = it; return it }
        }
'''),
    ('"Mozilla/5.0 Navil/0.9.30"', '"NavMiBand/1.0 (+https://github.com/muhqosaswardani/apk-build-)"'),
    ('            tileCache[key] = bmp\n        }\n        return bmp', '''            tileCache[key] = bmp
            if (file != null) runCatching {
                file.parentFile?.mkdirs()
                file.outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }
            }
        }
        return bmp'''),
]:
    assert a in s, a
    s = s.replace(a, b)
p.write_text(s)

# Mode sepeda (Valhalla bicycle).
edit('model/TravelMode.kt', [('MOTOR, CAR, WALK', 'MOTOR, CAR, WALK, BIKE')])
edit('data/RoutingService.kt', [
    ('if (mode == TravelMode.MOTOR) {', 'if (mode == TravelMode.MOTOR || mode == TravelMode.BIKE) {'),
    ('ValhallaRoute.url(origin, destination)', 'ValhallaRoute.url(origin, destination, if (mode == TravelMode.BIKE) "bicycle" else "motor_scooter")'),
    ('"No route available."', '"Rute tidak tersedia."'), ('"Route not found."', '"Rute tidak ditemukan."'),
])
edit('data/ValhallaRoute.kt', [
    ('fun url(origin: GeoCoord, destination: GeoCoord): String {', 'fun url(origin: GeoCoord, destination: GeoCoord, costing: String = "motor_scooter"): String {'),
    ('\\"costing\\":\\"motor_scooter\\"', '\\"costing\\":\\"$costing\\"'),
])
p = res / 'layout/fragment_navigation.xml'
s = p.read_text()
i = s.index('android:id="@+id/modeWalkPill"')
j = s.index('</LinearLayout>', i) + len('</LinearLayout>')
s = s[:j] + '''

        <LinearLayout
            android:id="@+id/modeBikePill"
            style="@style/Widget.Navil.ModeButton"
            android:layout_marginStart="6dp">

            <ImageView style="@style/Widget.Navil.ModeIcon" android:src="@drawable/ic_mode_bike" />

            <TextView style="@style/Widget.Navil.ModeLabel" android:text="Sepeda" />
        </LinearLayout>''' + s[j:]
p.write_text(s)
def vector(body, size=24):
    return ('<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="%ddp" android:height="%ddp" '
            'android:viewportWidth="%d" android:viewportHeight="%d">%s</vector>\n') % (size, size, size, size, body)
line = '<path android:strokeColor="#FF14B8A6" android:strokeWidth="2" android:strokeLineCap="round" android:strokeLineJoin="round" android:fillColor="#00000000" android:pathData="%s"/>'
(res / 'drawable/ic_mode_bike.xml').write_text(vector(line % 'M5.5,14a3.5,3.5 0,1 0,0.1 0 M18.5,14a3.5,3.5 0,1 0,0.1 0 M5.5,17.5L9,10L15,10L18.5,17.5 M9,10L12,17L15,10L14,7L17,7'))

# Ikon aplikasi: panah navigasi.
(res / 'drawable/ic_nav_fg.xml').write_text(vector('<path android:fillColor="#FF14B8A6" android:pathData="M54,26L76,80L54,68L32,80Z"/>', 108))
for n in ('ic_launcher', 'ic_launcher_round'):
    editf(res / ('mipmap-anydpi-v26/%s.xml' % n), [('@drawable/ic_launcher_foreground', '@drawable/ic_nav_fg')])

# Layar navigasi: pil sepeda, peta OSM + atribusi, tombol mode tampilan band.
edit('ui/NavigationFragment.kt', [
    ('TravelMode.WALK to binding.modeWalkPill', 'TravelMode.WALK to binding.modeWalkPill,\n        TravelMode.BIKE to binding.modeBikePill'),
    ('if (app.preferences.darkMode) GoogleTileSources.NIGHT else GoogleTileSources.DAY', 'org.osmdroid.tileprovider.tilesource.TileSourceFactory.MAPNIK'),
    ('binding.mapView.overlayManager.tilesOverlay.setColorFilter(null)', '''binding.mapView.overlayManager.tilesOverlay.setColorFilter(
            if (app.preferences.darkMode) org.osmdroid.views.overlay.TilesOverlay.INVERT_COLORS else null
        )
        binding.mapView.overlays.add(org.osmdroid.views.overlay.CopyrightOverlay(requireContext()))'''),
    ('        setupListeners()\n        observeState()', '        setupListeners()\n        addViewButton()\n        observeState()'),
    ('    private fun modeButtons() = listOf(', '''    private fun addViewButton() {
        val row = binding.previewButton.parent as View
        val column = row.parent as ViewGroup
        val button = android.widget.Button(requireContext())
        fun label() {
            button.text = if (app.preferences.mapOnBand) "Tampilan band: Peta + panah" else "Tampilan band: Panah saja"
        }
        label()
        button.isAllCaps = false
        button.setOnClickListener {
            app.preferences.mapOnBand = !app.preferences.mapOnBand
            label()
        }
        column.addView(button, column.indexOfChild(row) + 1)
    }

    private fun modeButtons() = listOf('''),
])

# Pesan error berbahasa Indonesia.
edit('service/NavigationRepository.kt', [
    ('"GPS location not available yet. Check that location permission is granted."', '"Lokasi GPS belum ada. Aktifkan GPS dan izin lokasi."'),
    ('"Route calculation failed: ${err.message}"', '"Gagal menghitung rute (cek internet): ${err.message}"'),
    ('"Search failed: ${err.message}"', '"Pencarian gagal (cek internet): ${err.message}"'),
    ('"GPS error: ${err.message}"', '"GPS bermasalah: ${err.message}"'),
])

# Aplikasi band 212x520 (hasil build aiot).
(assets / 'navil.rpk').write_bytes(base64.b64decode(
    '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'
    'dGVzL2NfOC5wbmdQSwECFAAKAAAACAAKXJpdXu3FpVUBAABQAQAAFgAAAAAAAAAAAAAAAAC2hQAAY29tbW9uL3Nwcml0ZXMvY185LnBuZ1BLAQIUAAoAAAAI'
    'AApcml2TcolTxwAAAN4AAAAaAAAAAAAAAAAAAAAAAD+HAABjb21tb24vc3ByaXRlcy9jX2NvbG9uLnBuZ1BLAQIUAAoAAAAIAApcml1mhLf61wAAANkAAAAZ'
    'AAAAAAAAAAAAAAAAAD6IAABjb21tb24vc3ByaXRlcy9jX2Rhc2gucG5nUEsBAhQACgAAAAgAClyaXaRvKLCAAQAApAEAABYAAAAAAAAAAAAAAAAATIkAAGNv'
    'bW1vbi9zcHJpdGVzL2RfMC5wbmdQSwECFAAKAAAACAAKXJpdFO3TNRQBAABAAQAAFgAAAAAAAAAAAAAAAAAAiwAAY29tbW9uL3Nwcml0ZXMvZF8xLnBuZ1BL'
    'AQIUAAoAAAAIAApcml3mgQxwfwEAAKUBAAAWAAAAAAAAAAAAAAAAAEiMAABjb21tb24vc3ByaXRlcy9kXzIucG5nUEsBAhQACgAAAAgAClyaXUUg3UqkAQAA'
    'yAEAABYAAAAAAAAAAAAAAAAA+40AAGNvbW1vbi9zcHJpdGVzL2RfMy5wbmdQSwECFAAKAAAACAAKXJpdPHpUIFEBAAB6AQAAFgAAAAAAAAAAAAAAAADTjwAA'
    'Y29tbW9uL3Nwcml0ZXMvZF80LnBuZ1BLAQIUAAoAAAAIAApcml0LOGY5fgEAAKQBAAAWAAAAAAAAAAAAAAAAAFiRAABjb21tb24vc3ByaXRlcy9kXzUucG5n'
    'UEsBAhQACgAAAAgAClyaXVOa4x+4AQAA2gEAABYAAAAAAAAAAAAAAAAACpMAAGNvbW1vbi9zcHJpdGVzL2RfNi5wbmdQSwECFAAKAAAACAAKXJpdOHpVB1IB'
    'AAB7AQAAFgAAAAAAAAAAAAAAAAD2lAAAY29tbW9uL3Nwcml0ZXMvZF83LnBuZ1BLAQIUAAoAAAAIAApcml1S5DKgsgEAANUBAAAWAAAAAAAAAAAAAAAAAHyW'
    'AABjb21tb24vc3ByaXRlcy9kXzgucG5nUEsBAhQACgAAAAgAClyaXfcDG8iwAQAA1AEAABYAAAAAAAAAAAAAAAAAYpgAAGNvbW1vbi9zcHJpdGVzL2RfOS5w'
    'bmdQSwECFAAKAAAACAAKXJpdNXw0e5gAAADVAAAAGgAAAAAAAAAAAAAAAABGmgAAY29tbW9uL3Nwcml0ZXMvZF9jb2xvbi5wbmdQSwECFAAKAAAACAAKXJpd'
    '5q8Da5UAAADKAAAAGQAAAAAAAAAAAAAAAAAWmwAAY29tbW9uL3Nwcml0ZXMvZF9kYXNoLnBuZ1BLAQIUAAoAAAAIAApcml1aEZxklwAAAM4AAAAYAAAAAAAA'
    'AAAAAAAAAOKbAABjb21tb24vc3ByaXRlcy9kX2RvdC5wbmdQSwECFAAKAAAACAAKXJpdL6hDyVIBAAB7AQAAFgAAAAAAAAAAAAAAAACvnAAAY29tbW9uL3Nw'
    'cml0ZXMvZF9rLnBuZ1BLAQIUAAoAAAAIAApcml2zbxMGbgEAAJQBAAAWAAAAAAAAAAAAAAAAADWeAABjb21tb24vc3ByaXRlcy9kX20ucG5nUEsBAhQACgAA'
    'AAgAClyaXT1zKeekAQAAnwEAABYAAAAAAAAAAAAAAAAA158AAGNvbW1vbi9zcHJpdGVzL3NfMC5wbmdQSwECFAAKAAAACAAKXJpdX174klQBAABPAQAAFgAA'
    'AAAAAAAAAAAAAACvoQAAY29tbW9uL3Nwcml0ZXMvc18xLnBuZ1BLAQIUAAoAAAAIAApcml0fu1+tmAEAAJMBAAAWAAAAAAAAAAAAAAAAADejAABjb21tb24v'
    'c3ByaXRlcy9zXzIucG5nUEsBAhQACgAAAAgAClyaXcmL8E6hAQAAnAEAABYAAAAAAAAAAAAAAAAAA6UAAGNvbW1vbi9zcHJpdGVzL3NfMy5wbmdQSwECFAAK'
    'AAAACAAKXJpdlU9X2G0BAABtAQAAFgAAAAAAAAAAAAAAAADYpgAAY29tbW9uL3Nwcml0ZXMvc180LnBuZ1BLAQIUAAoAAAAIAApcml0bEvoqjgEAAIkBAAAW'
    'AAAAAAAAAAAAAAAAAHmoAABjb21tb24vc3ByaXRlcy9zXzUucG5nUEsBAhQACgAAAAgAClyaXXkj6JmcAQAAlwEAABYAAAAAAAAAAAAAAAAAO6oAAGNvbW1v'
    'bi9zcHJpdGVzL3NfNi5wbmdQSwECFAAKAAAACAAKXJpdOpyFQFsBAABYAQAAFgAAAAAAAAAAAAAAAAALrAAAY29tbW9uL3Nwcml0ZXMvc183LnBuZ1BLAQIU'
    'AAoAAAAIAApcml1/ePvwuQEAALQBAAAWAAAAAAAAAAAAAAAAAJqtAABjb21tb24vc3ByaXRlcy9zXzgucG5nUEsBAhQACgAAAAgAClyaXXF6y7uKAQAAhQEA'
    'ABYAAAAAAAAAAAAAAAAAh68AAGNvbW1vbi9zcHJpdGVzL3NfOS5wbmdQSwECFAAKAAAACAAKXJpdZQ39ncMAAADHAAAAGQAAAAAAAAAAAAAAAABFsQAAY29t'
    'bW9uL3Nwcml0ZXMvc19kYXNoLnBuZ1BLAQIUAAoAAAAIAApcml1fBkhhHgIAABkCAAAYAAAAAAAAAAAAAAAAAD+yAABjb21tb24vc3ByaXRlcy9zX2ttaC5w'
    'bmdQSwECFAAKAAAACAAKXJpdVoI57GsAAAB6AAAAEgAAAAAAAAAAAAAAAACTtAAATUVUQS1JTkYvYnVpbGQudHh0UEsFBgAAAABDAEMAuBEAAJDJAAB9AHsi'
    'dG9vbGtpdCI6IjIuMC41IiwidGltZVN0YW1wIjoiMjAyNi0xMi0yNlQxMTozMjoyMS4zNTdaIiwibm9kZSI6InYyMi4yNC4wIiwicGxhdGZvcm0iOiJsaW51'
    'eCIsImFyY2giOiJ4NjQiLCJjb21wb25lbnQiOnRydWV9'
))

# ===== v16: kamera HP halus, heading-up =====
f = base / 'ui/NavigationFragment.kt'
s = f.read_text()
a = s.index('    private var glider: android.animation.ValueAnimator? = null')
b = s.index('    private fun updateRouteOverlay(state: NavUiState) {', a)
s = s[:a] + '''    private var latest: NavUiState? = null
    private var shown: GeoCoord? = null
    private var cam: GeoCoord? = null
    private var shownHeading = 0f
    private var camRotation = 0f
    private var lastFrameNs = 0L
    private var ticking = false
    private var touchedMs = -100_000L
    private var drawnRoute: Any? = null

    private fun turnTo(from: Float, to: Float, k: Float) =
        (from + (((to - from) % 360f + 540f) % 360f - 180f) * k + 360f) % 360f

    private fun moveTo(from: GeoCoord, to: GeoCoord, k: Float) = GeoCoord(
        from.latitude + (to.latitude - from.latitude) * k,
        from.longitude + (to.longitude - from.longitude) * k)

    // Dipanggil tiap frame layar: posisi, arah, dan kamera mendekati target sedikit demi sedikit.
    private val ticker = object : android.view.Choreographer.FrameCallback {
        override fun doFrame(ns: Long) {
            val bind = _binding
            val state = latest
            val to = state?.location
            if (bind == null || state == null || to == null) { ticking = false; return }
            val dt = if (lastFrameNs == 0L) 0.016f else ((ns - lastFrameNs) / 1e9f).coerceIn(0f, 0.1f)
            lastFrameNs = ns
            fun k(tau: Float) = 1f - kotlin.math.exp(-dt / tau)
            val old = shown ?: to
            val here = moveTo(old, to, k(0.35f))
            shown = here
            val oldHeading = shownHeading
            shownHeading = turnTo(shownHeading, state.headingDegrees, k(0.3f))
            val map = bind.mapView
            if (android.os.SystemClock.elapsedRealtime() - touchedMs < 8_000L) {
                // Pengguna sedang menggeser peta: jangan ditarik.
                cam = GeoCoord(map.mapCenter.latitude, map.mapCenter.longitude)
            } else {
                camRotation = turnTo(camRotation, if (state.isNavigating) (360f - shownHeading) % 360f else 0f, k(0.45f))
                map.mapOrientation = camRotation
                if (!centeredOnce || state.isNavigating) {
                    val c = moveTo(cam ?: here, here, k(0.25f))
                    cam = c
                    map.controller.setCenter(GeoPoint(c.latitude, c.longitude))
                    centeredOnce = true
                }
            }
            val moved = kotlin.math.abs(here.latitude - old.latitude) + kotlin.math.abs(here.longitude - old.longitude) > 1e-7
            if (moved || kotlin.math.abs(shownHeading - oldHeading) > 0.2f || drawnRoute !== state.activeRoute) {
                updateRouteOverlay(state.copy(location = here, headingDegrees = shownHeading))
                map.invalidate()
            }
            android.view.Choreographer.getInstance().postFrameCallback(this)
        }
    }

    private fun glide(state: NavUiState) {
        latest = state
        if (state.location == null) return updateRouteOverlay(state)
        updateRouteOverlay(state.copy(location = shown ?: state.location, headingDegrees = shownHeading))
        if (!ticking) {
            ticking = true
            lastFrameNs = 0L
            _binding?.mapView?.setOnTouchListener { _, _ ->
                touchedMs = android.os.SystemClock.elapsedRealtime()
                false
            }
            android.view.Choreographer.getInstance().postFrameCallback(ticker)
        }
    }

''' + s[b:]
assert '        glider?.cancel()\n' in s
s = s.replace('        glider?.cancel()\n', '        android.view.Choreographer.getInstance().removeFrameCallback(ticker)\n        ticking = false\n        cam = null\n')
f.write_text(s)
# Arah GPS diabaikan saat hampir diam supaya peta tidak berputar sendiri.
edit('service/NavigationRepository.kt', [('if (location.hasBearing()) location.bearing', 'if (location.hasBearing() && location.speed > 0.8f) location.bearing')])
